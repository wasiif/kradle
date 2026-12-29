from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
import respx
from bs4 import BeautifulSoup
from fastapi.testclient import TestClient

from app.config import MAX_URL_CHARS
from app.errors import EngineError
from app.main import create_app
from app.schemas import ProcessedDocument
from app.services import fetcher
from app.services.html_text import html_to_text
from app.services.scraper import url_scraper
from app.services.scraper.url_scraper import process_url

FIXTURE_HTML = Path(__file__).parent / "fixtures" / "article.html"
TEST_KEY = "test-engine-key"
AUTH_HEADERS = {"Authorization": f"Bearer {TEST_KEY}"}


class FakeDNS:
    def __init__(self) -> None:
        self.calls: list[tuple[str, int]] = []
        self.mapping: dict[str, list[str]] = {}

    def __call__(self, hostname: str, port: int) -> list[str]:
        self.calls.append((hostname, port))
        if hostname in self.mapping:
            return list(self.mapping[hostname])
        try:
            import ipaddress

            ipaddress.ip_address(hostname)
        except ValueError:
            return ["93.184.216.34"]
        return [hostname]


@pytest.fixture
def public_dns(monkeypatch):
    fake = FakeDNS()
    monkeypatch.setattr(fetcher, "resolve_host", fake)
    return fake


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("ENGINE_API_KEY", TEST_KEY)
    return TestClient(create_app())


def _all_html(document: ProcessedDocument) -> str:
    return "".join(item.html for item in document.slices)


def _all_text(document: ProcessedDocument) -> str:
    return " ".join(html_to_text(item.html) for item in document.slices)


def _assert_engine_error(exc_info, code: str, status: int) -> None:
    error = exc_info.value
    assert error.code == code
    assert error.status_code == status
    assert error.message.strip()


def _assert_error(response, status: int, code: str) -> dict:
    assert response.status_code == status
    body = response.json()
    assert set(body) == {"error"}
    assert body["error"]["code"] == code
    assert isinstance(body["error"]["message"], str)
    assert body["error"]["message"].strip()
    return body


async def test_fixture_article_extracts_main_content_and_resolves_urls(public_dns):
    fixture_bytes = FIXTURE_HTML.read_bytes()
    with respx.mock(assert_all_called=False) as mock:
        route = mock.get("https://example.com/guides/focus").mock(
            return_value=httpx.Response(
                200,
                headers={"Content-Type": "text/html; charset=utf-8"},
                content=fixture_bytes,
            )
        )
        document = await process_url("https://example.com/guides/focus")

    assert route.called
    assert isinstance(document, ProcessedDocument)
    assert document.title == "How Kradle Helps Readers Focus"
    assert document.author == "Ayesha Khan"
    assert document.site_name == "Kradle Journal"
    assert document.source_type == "url"
    assert document.source_url == "https://example.com/guides/focus"
    assert document.language == "en"
    assert document.direction == "ltr"
    assert document.slices
    assert document.word_count > 0
    assert document.word_count == sum(item.word_count for item in document.slices)
    assert document.est_minutes == sum(item.est_minutes for item in document.slices)

    combined = _all_html(document)
    visible = _all_text(document)
    assert "Kradle breaks a document into calm" in visible
    assert "Subscribe" not in visible
    assert "Copyright" not in visible
    assert "window.analytics" not in combined
    assert "<script" not in combined.lower()
    assert "onclick" not in combined.lower()
    assert "javascript:" not in combined.lower()

    soup = BeautifulSoup(combined, "html.parser")
    link = soup.find("a", href=True)
    assert link is not None
    assert link["href"] == "https://example.com/guides/focus"
    assert link["target"] == "_blank"
    link_rel = link["rel"]
    if isinstance(link_rel, list):
        link_rel = " ".join(link_rel)
    assert link_rel == "noopener noreferrer nofollow"

    image_sources = {image["src"] for image in soup.find_all("img")}
    assert "https://example.com/images/reading-desk.jpg" in image_sources
    assert "https://example.com/assets/clock.png" in image_sources
    assert all(
        source.startswith(("http://", "https://"))
        for source in image_sources
    )


async def test_redirect_updates_source_url_and_resolves_against_final_url(public_dns):
    final_html = """<!doctype html>
    <html>
      <head><title>Final Page</title></head>
      <body>
        <article>
          <h1>Final Page</h1>
          <p>
            This is a substantial first paragraph of the final article.
            It includes a <a href="next-page">next page link</a> that should
            resolve relative to the final URL rather than the original one.
          </p>
          <p>
            A second paragraph gives the extractor plenty of readable prose
            so the main article body is selected cleanly.
          </p>
        </article>
      </body>
    </html>"""
    with respx.mock(assert_all_called=False) as mock:
        start = mock.get("https://example.com/start").mock(
            return_value=httpx.Response(302, headers={"Location": "/articles/final"})
        )
        final = mock.get("https://example.com/articles/final").mock(
            return_value=httpx.Response(
                200,
                headers={"Content-Type": "text/html; charset=utf-8"},
                content=final_html.encode("utf-8"),
            )
        )
        document = await process_url("https://example.com/start")

    assert start.called and final.called
    assert document.source_url == "https://example.com/articles/final"
    assert document.title == "Final Page"
    soup = BeautifulSoup(_all_html(document), "html.parser")
    link = soup.find("a", href=True)
    assert link is not None
    assert link["href"] == "https://example.com/articles/next-page"


async def test_trafilatura_failure_uses_clean_fallback(
    monkeypatch, public_dns
):
    html = """<!doctype html>
    <html>
      <head><title>Fallback Page Title</title></head>
      <body>
        <nav>Navigation Link</nav>
        <header>Header stuff</header>
        <main>
          <article>
            <h1>Fallback Heading</h1>
            <script>window.evil = true;</script>
            <style>.hidden { display: none; }</style>
            <p>
              First paragraph with <a href="/relative" onclick="evil()">relative link</a>
              and <a href="">empty link</a>.
            </p>
            <p>
              <img src="https://example.com/ok.png" alt="ok">
              <img src="javascript:alert(1)" alt="bad scheme">
              <img src="data:image/png;base64,abc" alt="data scheme">
              <img src="//cdn.example.com/pic.png" alt="cdn">
            </p>
            <figure>
              <img src="/fig.png" alt="fig">
              <figcaption>Kept caption</figcaption>
            </figure>
            <figure><img src="/lonely.png" alt="lonely"></figure>
            <figure><figcaption>No image caption</figcaption></figure>
            <iframe src="https://evil.example/"></iframe>
            <form><input value="form value"></form>
            <svg><text>svg text</text></svg>
            <noscript>noscript text</noscript>
            <p>Second paragraph.</p>
          </article>
        </main>
        <footer>Footer text</footer>
      </body>
    </html>"""
    monkeypatch.setattr(url_scraper.trafilatura, "extract", lambda *a, **k: None)
    monkeypatch.setattr(
        url_scraper.trafilatura, "extract_metadata", lambda *a, **k: None
    )

    with respx.mock(assert_all_called=False) as mock:
        mock.get("https://example.com/posts/fallback").mock(
            return_value=httpx.Response(
                200,
                headers={"Content-Type": "text/html; charset=utf-8"},
                content=html.encode("utf-8"),
            )
        )
        document = await process_url("https://example.com/posts/fallback")

    assert document.title == "Fallback Page Title"
    assert document.author is None
    assert document.site_name is None
    combined = _all_html(document)
    visible = _all_text(document)
    assert "Fallback Heading" in visible
    assert "First paragraph" in visible
    assert "Second paragraph." in visible
    assert "Kept caption" in visible
    assert "https://example.com/fig.png" in combined
    assert "https://example.com/relative" in combined
    assert "https://example.com/ok.png" in combined
    assert "https://cdn.example.com/pic.png" in combined
    assert 'href=""' not in combined
    assert "onclick" not in combined.lower()
    assert "javascript:" not in combined.lower()
    assert "data:image" not in combined.lower()
    assert "https://example.com/lonely.png" not in combined
    assert "No image caption" not in visible
    assert "Navigation Link" not in visible
    assert "Header stuff" not in visible
    assert "Footer text" not in visible
    assert "window.evil" not in combined
    assert "hidden" not in combined.lower()
    assert "evil.example" not in combined
    assert "form value" not in combined
    assert "svg text" not in visible
    assert "noscript text" not in visible


async def test_metadata_title_precedence_and_truncation(monkeypatch, public_dns):
    html = (
        "<html><head><title>HTML Title</title></head>"
        "<body><article><p>Body paragraph.</p></article></body></html>"
    )
    monkeypatch.setattr(
        url_scraper.trafilatura,
        "extract",
        lambda *a, **k: "<p>Extracted body.</p>",
    )

    async def run_once(metadata, title_html=html):
        monkeypatch.setattr(
            url_scraper.trafilatura,
            "extract_metadata",
            lambda *a, **k: metadata,
        )
        with respx.mock(assert_all_called=False) as mock:
            mock.get("https://example.com/article").mock(
                return_value=httpx.Response(
                    200,
                    headers={"Content-Type": "text/html; charset=utf-8"},
                    content=title_html.encode("utf-8"),
                )
            )
            return await process_url("https://example.com/article")

    from_metadata = await run_once(
        SimpleNamespace(
            title="  Metadata Title  ",
            author="  Ada Lovelace  ",
            sitename="  Kradle Journal  ",
        )
    )
    assert from_metadata.title == "Metadata Title"
    assert from_metadata.author == "Ada Lovelace"
    assert from_metadata.site_name == "Kradle Journal"

    from_html_title = await run_once(None)
    assert from_html_title.title == "HTML Title"
    assert from_html_title.author is None
    assert from_html_title.site_name is None

    no_title_html = "<html><body><p>Body paragraph.</p></body></html>"
    from_hostname = await run_once(None, title_html=no_title_html)
    assert from_hostname.title == "example.com"
    assert from_hostname.author is None
    assert from_hostname.site_name is None

    truncated = await run_once(
        SimpleNamespace(title="t" * 350, author=None, sitename=None)
    )
    assert truncated.title == "t" * 300
    assert len(truncated.title) == 300


async def test_text_plain_becomes_escaped_paragraphs_with_hostname_title(
    public_dns,
):
    body = "<script>alert('x')</script>\r\n\r\nFish & chips > peas"
    with respx.mock(assert_all_called=False) as mock:
        mock.get("https://notes.example/plain").mock(
            return_value=httpx.Response(
                200,
                headers={"Content-Type": "text/plain; charset=utf-8"},
                content=body.encode("utf-8"),
            )
        )
        document = await process_url("https://notes.example/plain")

    assert document.title == "notes.example"
    assert document.author is None
    assert document.site_name is None
    assert document.source_type == "url"
    assert document.source_url == "https://notes.example/plain"
    combined = _all_html(document)
    soup = BeautifulSoup(combined, "html.parser")
    assert soup.find("script") is None
    assert "&lt;script&gt;" in combined
    assert len(soup.find_all("p")) == 2
    assert html_to_text(combined) == (
        "<script>alert('x')</script> Fish & chips > peas"
    )
    assert document.word_count > 0


async def test_urdu_html_sets_urdu_language_and_rtl_direction(public_dns):
    html = """<!doctype html>
    <html lang="ur">
      <head><title>اردو مضمون</title></head>
      <body>
        <article>
          <h1>اردو مضمون</h1>
          <p>یہ ایک مکمل اردو پیراگراف ہے جو پڑھنے کے لیے آسان ہے۔ یہ دوسرا جملہ بھی اسی پیراگراف کا حصہ ہے اور پڑھنے میں مدد دیتا ہے۔</p>
          <p>دوسرا پیراگراف بھی اردو میں لکھا گیا ہے تاکہ زبان کی شناخت درست ہو سکے اور متن کافی لمبا رہے۔</p>
        </article>
      </body>
    </html>"""
    with respx.mock(assert_all_called=False) as mock:
        mock.get("https://urdu.example/mazmoon").mock(
            return_value=httpx.Response(
                200,
                headers={"Content-Type": "text/html; charset=utf-8"},
                content=html.encode("utf-8"),
            )
        )
        document = await process_url("https://urdu.example/mazmoon")

    assert document.language == "ur"
    assert document.direction == "rtl"
    assert document.slices
    assert "پڑھنے" in _all_text(document)


async def test_url_visible_text_over_limit_is_too_large(public_dns):
    body = "a" * (MAX_URL_CHARS + 1)
    with respx.mock(assert_all_called=False) as mock:
        mock.get("https://example.com/huge").mock(
            return_value=httpx.Response(
                200,
                headers={"Content-Type": "text/plain; charset=utf-8"},
                content=body.encode("utf-8"),
            )
        )
        with pytest.raises(EngineError) as exc_info:
            await process_url("https://example.com/huge")

    _assert_engine_error(exc_info, "TOO_LARGE", 413)


async def test_empty_extraction_is_unreadable(monkeypatch, public_dns):
    html = (
        "<html><head><title>Empty</title></head>"
        "<body><script>var x = 1;</script></body></html>"
    )
    monkeypatch.setattr(url_scraper.trafilatura, "extract", lambda *a, **k: None)
    with respx.mock(assert_all_called=False) as mock:
        mock.get("https://example.com/empty").mock(
            return_value=httpx.Response(
                200,
                headers={"Content-Type": "text/html; charset=utf-8"},
                content=html.encode("utf-8"),
            )
        )
        with pytest.raises(EngineError) as exc_info:
            await process_url("https://example.com/empty")

    _assert_engine_error(exc_info, "UNREADABLE", 422)


def test_process_url_requires_bearer_token(client, public_dns):
    missing = client.post(
        "/process/url", json={"url": "https://example.com/article"}
    )
    _assert_error(missing, 401, "UNAUTHORIZED")

    wrong = client.post(
        "/process/url",
        json={"url": "https://example.com/article"},
        headers={"Authorization": "Bearer wrong-key"},
    )
    _assert_error(wrong, 401, "UNAUTHORIZED")


@pytest.mark.parametrize(
    "payload",
    [{}, {"url": ["not", "a", "string"]}, {"url": 123}],
)
def test_process_url_invalid_body_returns_payload_invalid_envelope(
    client, public_dns, payload
):
    response = client.post("/process/url", json=payload, headers=AUTH_HEADERS)

    _assert_error(response, 422, "PAYLOAD_INVALID")


def test_process_url_invalid_url_returns_invalid_url_envelope(client, public_dns):
    response = client.post(
        "/process/url",
        json={"url": "ftp://example.com/file"},
        headers=AUTH_HEADERS,
    )

    _assert_error(response, 400, "INVALID_URL")


def test_process_url_blocked_host_returns_blocked_host_without_fetch(
    client, public_dns
):
    public_dns.mapping["internal.example"] = ["127.0.0.1"]
    with respx.mock(assert_all_called=False) as mock:
        route = mock.get("http://internal.example/secret").mock(
            return_value=httpx.Response(
                200,
                headers={"Content-Type": "text/html"},
                content=b"<p>secret</p>",
            )
        )
        response = client.post(
            "/process/url",
            json={"url": "http://internal.example/secret"},
            headers=AUTH_HEADERS,
        )

    assert not route.called
    _assert_error(response, 400, "BLOCKED_HOST")
