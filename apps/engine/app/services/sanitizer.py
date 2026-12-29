from urllib.parse import urlsplit

import nh3
from bs4 import BeautifulSoup

ALLOWED_TAGS = {
    "p",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "ul",
    "ol",
    "li",
    "blockquote",
    "pre",
    "code",
    "em",
    "strong",
    "b",
    "i",
    "a",
    "img",
    "hr",
    "br",
    "figure",
    "figcaption",
    "table",
    "thead",
    "tbody",
    "tr",
    "th",
    "td",
    "sup",
    "sub",
}

ALLOWED_ATTRIBUTES = {
    "a": {"href", "title"},
    "img": {"src", "alt", "title"},
}

ALLOWED_URL_SCHEMES = {"http", "https", "mailto"}

CLEAN_CONTENT_TAGS = {"script", "style", "iframe", "svg", "form", "noscript"}


def _has_allowed_scheme(url: str | None, allowed_schemes: set[str]) -> bool:
    if not url:
        return False
    parsed = urlsplit(url.strip())
    scheme = parsed.scheme.lower()
    if scheme not in allowed_schemes:
        return False
    if scheme in {"http", "https"} and not parsed.netloc:
        return False
    return True


def sanitize_html(html: str, *, drop_images: bool = False) -> str:
    cleaned = nh3.clean(
        html,
        tags=ALLOWED_TAGS,
        clean_content_tags=CLEAN_CONTENT_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        url_schemes=ALLOWED_URL_SCHEMES,
        link_rel="noopener noreferrer nofollow",
        strip_comments=True,
    )

    soup = BeautifulSoup(cleaned, "html.parser")

    for wrapper in soup.find_all(["html", "body"]):
        wrapper.unwrap()

    for link in soup.find_all("a"):
        href = link.get("href")
        if not _has_allowed_scheme(href, {"http", "https", "mailto"}):
            link.unwrap()
            continue
        for attribute in list(link.attrs):
            if attribute not in {"href", "title"}:
                del link[attribute]
        link["target"] = "_blank"
        link["rel"] = "noopener noreferrer nofollow"

    for image in soup.find_all("img"):
        src = image.get("src")
        if drop_images or not _has_allowed_scheme(src, {"http", "https"}):
            image.decompose()
            continue
        for attribute in list(image.attrs):
            if attribute not in {"src", "alt", "title"}:
                del image[attribute]

    return str(soup)
