from __future__ import annotations

import html as html_lib
import re
from urllib.parse import urljoin, urlsplit

import trafilatura
from bs4 import BeautifulSoup, Comment

from app.config import (
    FETCH_TIMEOUT_SECONDS,
    MAX_REDIRECTS,
    MAX_TITLE_CHARS,
    MAX_URL_BYTES,
    MAX_URL_CHARS,
)
from app.errors import EngineError
from app.schemas import ProcessedDocument
from app.services.document import ParsedContent, assemble_document
from app.services.fetcher import decode_text, safe_fetch
from app.services.html_text import html_to_text

ALLOWED_CONTENT_TYPES = {"text/html", "application/xhtml+xml", "text/plain"}
BOILERPLATE_TAGS = (
    "script",
    "style",
    "nav",
    "header",
    "footer",
    "aside",
    "form",
    "iframe",
    "noscript",
    "svg",
)


def _clean_optional(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    stripped = value.strip()
    return stripped or None


def _resolve_urls(soup: BeautifulSoup, base_url: str) -> None:
    for image in list(soup.find_all("img")):
        src = image.get("src")
        if not isinstance(src, str) or not src.strip():
            image.decompose()
            continue
        try:
            resolved = urljoin(base_url, src.strip())
            parsed = urlsplit(resolved)
        except ValueError:
            image.decompose()
            continue
        scheme = parsed.scheme.lower()
        if scheme not in {"http", "https"} or not parsed.netloc:
            image.decompose()
            continue
        image["src"] = resolved

    for link in list(soup.find_all("a")):
        href = link.get("href")
        if not isinstance(href, str) or not href.strip():
            if link.has_attr("href"):
                del link["href"]
            continue
        try:
            resolved = urljoin(base_url, href.strip())
            parsed = urlsplit(resolved)
        except ValueError:
            del link["href"]
            continue
        scheme = parsed.scheme.lower()
        if scheme in {"http", "https"} and parsed.netloc:
            link["href"] = resolved
        elif scheme == "mailto":
            link["href"] = resolved
        else:
            del link["href"]


def _fallback_html(html: str, base_url: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for comment in list(
        soup.find_all(string=lambda value: isinstance(value, Comment))
    ):
        comment.extract()
    for tag in list(soup.find_all(BOILERPLATE_TAGS)):
        tag.decompose()

    _resolve_urls(soup, base_url)

    for figure in list(soup.find_all("figure")):
        if figure.find("img") is None or figure.find("figcaption") is None:
            figure.decompose()

    container = soup.find("main") or soup.find("article") or soup.find("body")
    if container is None:
        container = soup
    return "".join(str(child) for child in container.contents)


def _extract_main_html(html: str, base_url: str) -> str:
    extracted: str | None = None
    try:
        extracted = trafilatura.extract(
            html,
            output_format="html",
            favor_precision=True,
            include_links=True,
            include_images=True,
            include_tables=True,
        )
    except Exception:
        extracted = None

    if not extracted or not html_to_text(extracted).strip():
        return _fallback_html(html, base_url)

    soup = BeautifulSoup(extracted, "html.parser")
    _resolve_urls(soup, base_url)
    return str(soup)


def _extract_metadata(
    html: str, final_url: str
) -> tuple[str | None, str | None, str | None]:
    try:
        metadata = trafilatura.extract_metadata(html, default_url=final_url)
    except Exception:
        metadata = None
    if metadata is None:
        return None, None, None
    return (
        _clean_optional(getattr(metadata, "title", None)),
        _clean_optional(getattr(metadata, "author", None)),
        _clean_optional(getattr(metadata, "sitename", None)),
    )


def _html_title(html: str) -> str | None:
    soup = BeautifulSoup(html, "html.parser")
    if soup.title is None:
        return None
    return _clean_optional(soup.title.get_text(" ", strip=True))


def _resolve_title(
    metadata_title: str | None,
    html: str | None,
    final_url: str,
) -> str:
    candidates = [metadata_title]
    if html is not None:
        candidates.append(_html_title(html))
    for candidate in candidates:
        cleaned = _clean_optional(candidate)
        if cleaned:
            return cleaned[:MAX_TITLE_CHARS].strip() or "Untitled"
    hostname = urlsplit(final_url).hostname or final_url
    return hostname[:MAX_TITLE_CHARS]


def _plain_text_html(text: str) -> str:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    paragraphs: list[str] = []
    for part in re.split(r"\n\s*\n", normalized):
        collapsed = re.sub(r"\s+", " ", part).strip()
        if collapsed:
            paragraphs.append(
                f"<p>{html_lib.escape(collapsed, quote=False)}</p>"
            )
    return "".join(paragraphs)


def _check_visible_text(html: str) -> None:
    visible = html_to_text(html)
    if not visible.strip():
        raise EngineError("UNREADABLE", "No readable text was found.", 422)
    if len(visible) > MAX_URL_CHARS:
        raise EngineError(
            "TOO_LARGE",
            "The extracted text is too long to process.",
            413,
        )


async def process_url(url: str) -> ProcessedDocument:
    result = await safe_fetch(
        url,
        allowed_content_types=ALLOWED_CONTENT_TYPES,
        max_bytes=MAX_URL_BYTES,
        timeout=FETCH_TIMEOUT_SECONDS,
        max_redirects=MAX_REDIRECTS,
    )
    text = decode_text(result)
    final_url = result.url

    if result.content_type == "text/plain":
        blocks_html = _plain_text_html(text)
        metadata_title = None
        author = None
        site_name = None
        html_for_title: str | None = None
    else:
        metadata_title, author, site_name = _extract_metadata(text, final_url)
        blocks_html = _extract_main_html(text, final_url)
        html_for_title = text

    _check_visible_text(blocks_html)
    title = _resolve_title(metadata_title, html_for_title, final_url)

    return assemble_document(
        ParsedContent(
            title=title,
            blocks_html=blocks_html,
            author=author,
            site_name=site_name,
        ),
        source_type="url",
        source_url=final_url,
    )
