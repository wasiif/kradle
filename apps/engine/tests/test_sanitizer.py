from bs4 import BeautifulSoup

from app.services.html_text import count_words, html_to_text
from app.services.sanitizer import sanitize_html


def _soup(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "html.parser")


def test_html_to_text_decodes_entities_and_collapses_whitespace():
    html = "<p>Hello&nbsp;world &amp; friends</p>"

    assert html_to_text(html) == "Hello world & friends"


def test_count_words_handles_entities_and_empty_text():
    assert count_words("Hello&nbsp;world&nbsp;friends") == 3
    assert count_words("Hello&nbsp;world &amp; friends") == 4
    assert count_words(html_to_text("<p>Hello&nbsp;world &amp; friends</p>")) == 4
    assert count_words("   \n\t  ") == 0


def test_sanitize_html_removes_dangerous_elements_and_attributes():
    html = (
        "<style>.x{color:red}</style>"
        "<script>alert('xss')</script>"
        "<iframe src='https://example.com/embed'>frame text</iframe>"
        "<svg><circle r='5'></circle></svg>"
        "<form action='/steal'><input name='x'>form text</form>"
        "<noscript>noscript text</noscript>"
        "<p onclick='evil()' class='danger' id='x'>Safe text</p>"
        "<img src='https://example.com/a.png' onerror='alert(1)' alt='ok'>"
    )

    result = sanitize_html(html)

    assert "script" not in result.lower()
    assert "alert('xss')" not in result
    assert "iframe" not in result
    assert "frame text" not in result
    assert "<svg" not in result
    assert "<circle" not in result
    assert "<form" not in result
    assert "form text" not in result
    assert "noscript" not in result
    assert "onclick" not in result
    assert "onerror" not in result
    assert "class=" not in result
    assert "id=" not in result
    assert "Safe text" in result
    assert "<img" in result
    assert 'src="https://example.com/a.png"' in result


def test_sanitize_html_drops_javascript_data_and_vbscript_urls():
    html = """
    <p>
      <a href="javascript:alert(1)">js</a>
      <a href="data:text/html;base64,PHNjcmlwdD4=">data link</a>
      <a href="vbscript:msgbox(1)">vb</a>
      <img src="data:image/png;base64,abc" alt="data image">
      <img src="javascript:alert(2)" alt="js image">
    </p>
    """

    result = sanitize_html(html)

    assert "javascript:" not in result
    assert "data:" not in result
    assert "vbscript:" not in result
    assert "<img" not in result
    assert "<a" not in result
    assert "js" in result
    assert "data link" in result
    assert "vb" in result


def test_sanitize_html_drops_protocol_relative_and_relative_links_and_images():
    html = (
        "<p><a href='//evil.example/path'>protocol relative</a>"
        "<a href='/relative/path'>relative</a>"
        "<img src='//evil.example/image.png' alt='bad'></p>"
    )

    result = sanitize_html(html)

    assert "evil.example" not in result
    assert "href=" not in result
    assert "<img" not in result
    assert "<a" not in result
    assert "protocol relative" in result
    assert "relative" in result


def test_sanitize_html_strips_html_and_body_wrappers():
    result = sanitize_html("<html><body><p>Inside</p></body></html>")

    assert result == "<p>Inside</p>"


def test_sanitize_html_preserves_allowed_tags():
    html = (
        "<h1>H1</h1><h2>H2</h2><h3>H3</h3><h4>H4</h4><h5>H5</h5><h6>H6</h6>"
        "<p>Paragraph <strong>strong</strong> <em>em</em> <b>b</b> <i>i</i> "
        "<code>code</code><sup>sup</sup><sub>sub</sub></p>"
        "<blockquote>Quote</blockquote>"
        "<pre>pre text</pre>"
        "<ul><li>one</li></ul><ol><li>two</li></ol>"
        "<hr><br>"
        "<figure><img src='https://example.com/a.png' alt='alt' title='title'>"
        "<figcaption>Caption</figcaption></figure>"
        "<table><thead><tr><th>Head</th></tr></thead>"
        "<tbody><tr><td>Cell</td></tr></tbody></table>"
    )

    result = sanitize_html(html)
    soup = _soup(result)

    for tag in (
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "p",
        "strong",
        "em",
        "b",
        "i",
        "code",
        "sup",
        "sub",
        "blockquote",
        "pre",
        "ul",
        "ol",
        "li",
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
    ):
        assert soup.find(tag) is not None, f"missing allowed tag: {tag}"


def test_sanitize_html_keeps_safe_links_and_forces_attributes():
    html = (
        "<p>"
        "<a href='https://example.com/a' title='Example' target='_self' rel='opener'>"
        "https link</a>"
        "<a href='http://example.com/b'>http link</a>"
        "<a href='mailto:reader@example.com'>mail link</a>"
        "</p>"
    )

    result = sanitize_html(html)
    soup = _soup(result)
    links = soup.find_all("a")

    assert len(links) == 3
    assert links[0]["href"] == "https://example.com/a"
    assert links[0]["title"] == "Example"
    assert links[1]["href"] == "http://example.com/b"
    assert links[2]["href"] == "mailto:reader@example.com"
    for link in links:
        assert link["target"] == "_blank"
        assert link["rel"] == ["noopener", "noreferrer", "nofollow"]


def test_sanitize_html_keeps_http_images_with_allowed_attributes():
    html = (
        "<p><img src='http://example.com/a.png' alt='Alt text' title='Title text' "
        "width='100' class='hero'></p>"
        "<p><img src='https://example.com/b.png' alt='Second'></p>"
    )

    result = sanitize_html(html)
    soup = _soup(result)
    images = soup.find_all("img")

    assert len(images) == 2
    assert images[0]["src"] == "http://example.com/a.png"
    assert images[0]["alt"] == "Alt text"
    assert images[0]["title"] == "Title text"
    assert images[0].get("width") is None
    assert images[0].get("class") is None
    assert images[1]["src"] == "https://example.com/b.png"


def test_sanitize_html_drops_all_images_when_requested():
    html = (
        "<p>Before</p>"
        "<figure><img src='https://example.com/a.png' alt='Alt'><figcaption>Cap</figcaption></figure>"
        "<p>After</p>"
    )

    result = sanitize_html(html, drop_images=True)

    assert "<img" not in result
    assert "Before" in result
    assert "After" in result
    assert "Cap" in result


def test_sanitize_html_handles_malformed_html_without_raising():
    html = (
        "<p onclick='evil()'>Hello <strong>world"
        "<script>alert('xss')</script>"
        "<img src=x onerror=alert(1)>"
        "<a href='javascript:alert(2)'>bad</a>"
    )

    result = sanitize_html(html)

    assert "onclick" not in result
    assert "onerror" not in result
    assert "javascript:" not in result
    assert "alert('xss')" not in result
    assert "<script" not in result.lower()
    assert "Hello" in result
    assert "world" in result


def test_sanitize_html_escapes_mangled_script_markup_instead_of_executing_it():
    html = "<p>Hello <strong>world<scr<script>ipt>alert('xss')</script>"

    result = sanitize_html(html)
    soup = _soup(result)

    assert soup.find("script") is None
    assert "<script" not in result.lower()
    assert "onerror" not in result.lower()
    assert "Hello" in result
    assert "world" in result
