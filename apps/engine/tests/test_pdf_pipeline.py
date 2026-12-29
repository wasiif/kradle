from pathlib import Path

import pymupdf
import pytest
from bs4 import BeautifulSoup

from app.errors import EngineError
from app.schemas import ProcessedDocument
from app.services.html_text import html_to_text
from app.services.parser import pdf_parser
from app.services.parser.pdf_parser import process_pdf

FIXTURES = Path(__file__).parent / "fixtures"
SAMPLE_PDF = FIXTURES / "sample.pdf"
SCANNED_PDF = FIXTURES / "scanned.pdf"


def _all_html(document: ProcessedDocument) -> str:
    return "".join(item.html for item in document.slices)


def _all_text(document: ProcessedDocument) -> str:
    return " ".join(html_to_text(item.html) for item in document.slices)


def _assert_engine_error(exc_info, code: str, status: int) -> EngineError:
    error = exc_info.value
    assert error.code == code
    assert error.status_code == status
    assert error.message.strip()
    return error


def _make_text_pdf(metadata: dict | None = None) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    lines = [
        "This generated document contains enough readable English text.",
        "It has several lines so the extractor can build paragraphs cleanly.",
        "The quick brown fox jumps over the lazy dog near the river bank.",
        "Readers need comfortable text blocks that are easy to follow.",
        "Each sentence adds useful words for the language detector.",
    ]
    y = 72.0
    for line in lines:
        page.insert_text((72, y), line, fontsize=11)
        y += 16.0
    if metadata is not None:
        doc.set_metadata(metadata)
    data = doc.tobytes()
    doc.close()
    return data


def _encrypted_sample_pdf(user_pw: str, owner_pw: str) -> bytes:
    doc = pymupdf.open(stream=SAMPLE_PDF.read_bytes(), filetype="pdf")
    data = doc.tobytes(
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        owner_pw=owner_pw,
        user_pw=user_pw,
    )
    doc.close()
    return data


def test_sample_pdf_extracts_metadata_structure_and_skips_page_numbers():
    doc = pymupdf.open(stream=SAMPLE_PDF.read_bytes(), filetype="pdf")
    assert doc.page_count == 2
    doc.close()

    document = process_pdf(SAMPLE_PDF.read_bytes(), "sample.pdf")

    assert isinstance(document, ProcessedDocument)
    assert document.source_type == "pdf"
    assert document.source_url is None
    assert document.title == "PDF Fixture Title"
    assert document.author == "Fixture Author"
    assert document.site_name is None
    assert document.language == "en"
    assert document.direction == "ltr"
    assert document.slices
    assert document.word_count > 0
    assert document.word_count == sum(item.word_count for item in document.slices)
    assert document.est_minutes == sum(item.est_minutes for item in document.slices)

    combined = _all_html(document)
    soup = BeautifulSoup(combined, "html.parser")
    h1 = soup.find_all("h1")
    assert [heading.get_text(strip=True) for heading in h1] == [
        "Kradle Reading Report"
    ]
    h2_texts = [heading.get_text(strip=True) for heading in soup.find_all("h2")]
    assert "Why Slicing Matters" in h2_texts
    assert "Finishing Strong" in h2_texts
    h3_texts = [heading.get_text(strip=True) for heading in soup.find_all("h3")]
    assert "Practical Habits" in h3_texts

    list_items = [
        item.get_text(strip=True) for item in soup.find_all("li")
    ]
    assert "Keep one idea per slice." in list_items
    assert "Save progress after each block." in list_items
    assert "Remove distractions from the reading view." in list_items
    assert soup.find("ul") is not None

    paragraph_texts = [
        paragraph.get_text(" ", strip=True)
        for paragraph in soup.find_all("p")
    ]
    assert any(
        "Long documents are easier to finish" in text
        for text in paragraph_texts
    )
    assert any(
        "These small habits make long reading feel calm" in text
        for text in paragraph_texts
    )
    assert any(
        "A good reading system helps the reader return" in text
        for text in paragraph_texts
    )

    visible = _all_text(document)
    block_texts = [
        node.get_text(strip=True)
        for node in soup.find_all(["h1", "h2", "h3", "p", "li"])
    ]
    assert all(text not in {"1", "2"} for text in block_texts)
    assert "page 1" not in visible.lower()
    assert "page 2" not in visible.lower()


def test_pdf_over_byte_limit_is_too_large(monkeypatch):
    data = SAMPLE_PDF.read_bytes()
    monkeypatch.setattr(pdf_parser, "MAX_PDF_BYTES", len(data) - 1)

    with pytest.raises(EngineError) as exc_info:
        process_pdf(data, "sample.pdf")

    _assert_engine_error(exc_info, "TOO_LARGE", 413)


def test_pdf_over_page_limit_is_too_large(monkeypatch):
    monkeypatch.setattr(pdf_parser, "MAX_PDF_PAGES", 1)

    with pytest.raises(EngineError) as exc_info:
        process_pdf(SAMPLE_PDF.read_bytes(), "sample.pdf")

    _assert_engine_error(exc_info, "TOO_LARGE", 413)


def test_password_protected_pdf_is_unreadable():
    encrypted = _encrypted_sample_pdf(user_pw="secret", owner_pw="owner")

    with pytest.raises(EngineError) as exc_info:
        process_pdf(encrypted, "locked.pdf")

    _assert_engine_error(exc_info, "UNREADABLE", 422)


def test_owner_password_only_pdf_with_empty_user_password_processes():
    encrypted = _encrypted_sample_pdf(user_pw="", owner_pw="owner")

    document = process_pdf(encrypted, "owner-only.pdf")

    assert isinstance(document, ProcessedDocument)
    assert document.source_type == "pdf"
    assert document.title == "PDF Fixture Title"
    assert document.slices
    assert "Kradle Reading Report" in _all_text(document)


def test_scanned_pdf_is_unreadable_with_scan_message():
    with pytest.raises(EngineError) as exc_info:
        process_pdf(SCANNED_PDF.read_bytes(), "scanned.pdf")

    error = _assert_engine_error(exc_info, "UNREADABLE", 422)
    assert error.message == "This PDF looks like a scan. Try a text-based PDF."


def test_malformed_pdf_is_parse_failed():
    malformed = b"%PDF-1.7\nthis is not valid pdf\x00\xff"

    with pytest.raises(EngineError) as exc_info:
        process_pdf(malformed, "malformed.pdf")

    _assert_engine_error(exc_info, "PARSE_FAILED", 422)


def test_missing_metadata_title_falls_back_to_filename_stem_and_truncates():
    data = _make_text_pdf()

    document = process_pdf(data, "annual-report.pdf")
    assert document.title == "annual-report"
    assert document.author is None

    long_name = "x" * 320 + ".pdf"
    long_document = process_pdf(data, long_name)
    assert long_document.title == "x" * 300
    assert len(long_document.title) == 300

    blank_metadata = _make_text_pdf(metadata={"title": "   ", "author": "   "})
    blank_document = process_pdf(blank_metadata, "notes.pdf")
    assert blank_document.title == "notes"
    assert blank_document.author is None
