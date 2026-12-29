import io
import zipfile
from pathlib import Path

import pytest
from bs4 import BeautifulSoup
from docx import Document

from app.errors import EngineError
from app.schemas import ProcessedDocument
from app.services.html_text import html_to_text
from app.services.parser.docx_parser import process_docx

FIXTURES = Path(__file__).parent / "fixtures"
SAMPLE_DOCX = FIXTURES / "sample.docx"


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


def _make_docx(
    *,
    headings: list[tuple[int, str]] | None = None,
    paragraphs: list[str] | None = None,
    title: str = "",
    author: str = "",
) -> bytes:
    document = Document()
    document.core_properties.title = title
    document.core_properties.author = author
    for level, text in headings or []:
        document.add_heading(text, level=level)
    for text in paragraphs or []:
        document.add_paragraph(text)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def _with_macro_enabled_content_type(data: bytes) -> bytes:
    source = zipfile.ZipFile(io.BytesIO(data))
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as target:
        for info in source.infolist():
            content = source.read(info.filename)
            if info.filename == "[Content_Types].xml":
                content = content.replace(
                    b"application/vnd.openxmlformats-officedocument."
                    b"wordprocessingml.document.main+xml",
                    b"application/vnd.ms-word.document.macroEnabled.main+xml",
                )
            target.writestr(info, content)
    source.close()
    return output.getvalue()


def test_sample_docx_extracts_structure_and_drops_images():
    document = process_docx(SAMPLE_DOCX.read_bytes(), "sample.docx")

    assert isinstance(document, ProcessedDocument)
    assert document.source_type == "docx"
    assert document.source_url is None
    assert document.title == "DOCX Fixture Title"
    assert document.author == "DOCX Author"
    assert document.site_name is None
    assert document.language == "en"
    assert document.direction == "ltr"
    assert document.slices
    assert document.word_count > 0
    assert document.word_count == sum(item.word_count for item in document.slices)
    assert document.est_minutes == sum(item.est_minutes for item in document.slices)

    combined = _all_html(document)
    soup = BeautifulSoup(combined, "html.parser")
    assert soup.find("h1") is not None
    assert soup.find("h1").get_text(strip=True) == "Kradle DOCX Guide"
    assert soup.find("h2") is not None
    assert soup.find("h2").get_text(strip=True) == "A Clear Subheading"

    assert any(
        node.get_text(strip=True) == "bold text"
        for node in soup.find_all(["strong", "b"])
    )
    assert any(
        node.get_text(strip=True) == "italic text"
        for node in soup.find_all(["em", "i"])
    )

    assert [item.get_text(strip=True) for item in soup.find_all("li")] == [
        "Bullet one: keep reading calm.",
        "Bullet two: save your progress.",
        "First numbered step.",
        "Second numbered step.",
    ]
    assert soup.find("ul") is not None
    assert soup.find("ol") is not None

    table = soup.find("table")
    assert table is not None
    cell_texts = [cell.get_text(" ", strip=True) for cell in table.find_all("td")]
    assert cell_texts == ["Column A", "Column B", "Value 1", "Value 2"]

    assert soup.find("img") is None
    assert "data:image" not in combined.lower()
    assert "A closing paragraph after the picture." in _all_text(document)


def test_missing_core_title_falls_back_to_filename_stem_and_truncates():
    data = _make_docx(paragraphs=["A readable paragraph for title fallback."])

    document = process_docx(data, "meeting-notes.docx")
    assert document.title == "meeting-notes"
    assert document.author is None

    long_document = process_docx(data, "z" * 320 + ".docx")
    assert long_document.title == "z" * 300
    assert len(long_document.title) == 300


@pytest.mark.parametrize("filename", ["macro.docm", "MACRO.DOCM"])
def test_docm_filename_is_unsupported(filename):
    with pytest.raises(EngineError) as exc_info:
        process_docx(SAMPLE_DOCX.read_bytes(), filename)

    _assert_engine_error(exc_info, "UNSUPPORTED_TYPE", 415)


def test_macro_enabled_content_type_is_unsupported():
    macro_docx = _with_macro_enabled_content_type(SAMPLE_DOCX.read_bytes())

    with pytest.raises(EngineError) as exc_info:
        process_docx(macro_docx, "macro.docx")

    _assert_engine_error(exc_info, "UNSUPPORTED_TYPE", 415)


def test_malformed_zip_is_parse_failed():
    with pytest.raises(EngineError) as exc_info:
        process_docx(b"this is not a zip archive", "broken.docx")

    _assert_engine_error(exc_info, "PARSE_FAILED", 422)


def test_zip_missing_document_entry_is_parse_failed():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", "<Types />")

    with pytest.raises(EngineError) as exc_info:
        process_docx(buffer.getvalue(), "missing-document.docx")

    _assert_engine_error(exc_info, "PARSE_FAILED", 422)


def test_empty_docx_is_unreadable():
    data = _make_docx(paragraphs=[])

    with pytest.raises(EngineError) as exc_info:
        process_docx(data, "empty.docx")

    _assert_engine_error(exc_info, "UNREADABLE", 422)


def test_heading_five_and_six_are_capped_at_h4():
    data = _make_docx(
        headings=[
            (4, "Heading Four"),
            (5, "Heading Five"),
            (6, "Heading Six"),
        ],
        paragraphs=["A readable body paragraph."],
    )

    document = process_docx(data, "headings.docx")
    soup = BeautifulSoup(_all_html(document), "html.parser")
    h4_texts = [node.get_text(strip=True) for node in soup.find_all("h4")]
    assert "Heading Four" in h4_texts
    assert "Heading Five" in h4_texts
    assert "Heading Six" in h4_texts
    assert soup.find("h5") is None
    assert soup.find("h6") is None
