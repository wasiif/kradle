import pytest
from bs4 import BeautifulSoup

from app.config import MAX_TEXT_CHARS
from app.errors import EngineError
from app.schemas import ProcessedDocument
from app.services.document import ParsedContent, assemble_document
from app.services.html_text import html_to_text
from app.services.parser.text_parser import process_text


def _all_text(document: ProcessedDocument) -> str:
    return " ".join(html_to_text(item.html) for item in document.slices)


def _all_html(document: ProcessedDocument) -> str:
    return "".join(item.html for item in document.slices)


def _assert_engine_error(exc_info, code: str, status: int) -> None:
    error = exc_info.value
    assert error.code == code
    assert error.status_code == status
    assert error.message.strip()


def test_crlf_is_normalized_and_title_is_removed_from_body():
    document = process_text(
        "My Title\r\n\r\nFirst paragraph.\r\nSecond line.\r\n\r\nLast paragraph."
    )

    assert document.title == "My Title"
    assert "My Title" not in _all_text(document)
    assert "First paragraph. Second line." in _all_text(document)
    assert "Last paragraph." in _all_text(document)
    assert document.word_count == 6


def test_blank_line_paragraphs_are_escaped():
    document = process_text(
        '<script>alert("x")</script>\n\nFish & chips > peas',
        title="Injection test",
    )

    combined_html = _all_html(document)
    soup = BeautifulSoup(combined_html, "html.parser")

    assert soup.find("script") is None
    assert "<script" not in combined_html.lower()
    assert "&lt;script&gt;" in combined_html
    assert len(soup.find_all("p")) == 2
    assert html_to_text(combined_html) == (
        '<script>alert("x")</script> Fish & chips > peas'
    )


def test_provided_title_is_used_and_not_removed_from_body():
    document = process_text(
        "My Provided Title\n\nBody paragraph.", title="My Provided Title"
    )

    assert document.title == "My Provided Title"
    assert "My Provided Title" in _all_text(document)
    assert "Body paragraph." in _all_text(document)
    assert document.word_count == 5


def test_short_first_line_becomes_title_and_is_removed_from_body():
    document = process_text(
        "\n\n  My Article Title  \n\nFirst paragraph.\n\nSecond paragraph."
    )

    assert document.title == "My Article Title"
    assert "My Article Title" not in _all_text(document)
    assert "First paragraph." in _all_text(document)
    assert "Second paragraph." in _all_text(document)
    assert document.word_count == 4


def test_long_first_line_yields_short_title_without_dropping_body():
    long_line = " ".join(["word"] * 30)
    text = f"{long_line}\n\nBody paragraph."

    document = process_text(text)

    assert document.title == long_line[:120].strip()
    assert len(document.title) <= 120
    assert "Body paragraph." in _all_text(document)
    assert document.word_count == 32


def test_single_short_line_remains_readable_body():
    document = process_text("Just one short line.")

    assert document.title == "Just one short line."
    assert "Just one short line." in _all_text(document)
    assert document.word_count == 4
    assert len(document.slices) == 1


def test_whitespace_only_text_is_unreadable():
    with pytest.raises(EngineError) as exc_info:
        process_text(" \n\t\n  ")

    _assert_engine_error(exc_info, "UNREADABLE", 422)


def test_text_over_limit_is_too_large():
    with pytest.raises(EngineError) as exc_info:
        process_text("a" * (MAX_TEXT_CHARS + 1))

    _assert_engine_error(exc_info, "TOO_LARGE", 413)


def test_appended_urdu_text_sets_urdu_rtl():
    urdu = "یہ ایک مکمل اردو پیراگراف ہے جو پڑھنے کے لیے آسان ہے۔"
    text = f"A short English introduction.\n\n{urdu}"

    document = process_text(text, title="Bilingual Note")

    assert document.title == "Bilingual Note"
    assert document.language == "ur"
    assert document.direction == "rtl"
    assert document.word_count > 0
    assert document.slices


def test_response_contract_for_pasted_text():
    document = process_text("A short pasted note.")

    assert isinstance(document, ProcessedDocument)
    assert document.source_type == "text"
    assert document.source_url is None
    assert document.author is None
    assert document.site_name is None
    assert document.language == "en"
    assert document.direction == "ltr"
    assert document.slices
    assert [item.idx for item in document.slices] == list(
        range(len(document.slices))
    )
    assert sum(item.word_count for item in document.slices) == document.word_count
    assert sum(item.est_minutes for item in document.slices) == document.est_minutes
    assert "A short pasted note." in _all_text(document)


def test_assemble_document_falls_back_and_truncates_title_and_normalizes_metadata():
    fallback = assemble_document(
        ParsedContent(title="   ", blocks_html="<p>Hello world.</p>"),
        source_type="text",
    )
    assert fallback.title == "Untitled"

    long_title = "x" * 350
    document = assemble_document(
        ParsedContent(
            title=long_title,
            blocks_html="<p>Hello.</p>",
            author="  Ada Lovelace  ",
            site_name="  Kradle Journal  ",
        ),
        source_type="url",
        source_url="https://example.com/article",
    )

    assert document.title == "x" * 300
    assert document.author == "Ada Lovelace"
    assert document.site_name == "Kradle Journal"
    assert document.source_type == "url"
    assert document.source_url == "https://example.com/article"


def test_assemble_document_rejects_content_with_no_visible_text():
    with pytest.raises(EngineError) as exc_info:
        assemble_document(
            ParsedContent(title="Title", blocks_html="<script>alert(1)</script>"),
            source_type="text",
        )

    _assert_engine_error(exc_info, "UNREADABLE", 422)


def test_assemble_document_can_drop_images():
    document = assemble_document(
        ParsedContent(
            title="Pictures",
            blocks_html=(
                "<p>Hello.</p>"
                "<figure><img src='https://example.com/a.png' alt='Alt'>"
                "<figcaption>Caption</figcaption></figure>"
            ),
        ),
        source_type="text",
        drop_images=True,
    )

    combined = _all_html(document)
    assert "<img" not in combined
    assert "Caption" in combined
