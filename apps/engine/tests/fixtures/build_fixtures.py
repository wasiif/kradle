import io
from pathlib import Path

import pymupdf
from docx import Document
from docx.shared import Inches

FIXTURES_DIR = Path(__file__).resolve().parent


def _write_sample_pdf(path: Path) -> None:
    doc = pymupdf.open()

    first = doc.new_page()
    first.insert_text((72, 72), "Kradle Reading Report", fontsize=18)
    first.insert_text((72, 115), "Why Slicing Matters", fontsize=15)
    first.insert_text(
        (72, 150),
        "Long documents are easier to finish when they are divided",
        fontsize=11,
    )
    first.insert_text(
        (72, 166),
        "into calm reading blocks with clear stopping points.",
        fontsize=11,
    )
    first.insert_text((72, 210), "Practical Habits", fontsize=13.5)
    first.insert_text(
        (72, 242),
        "Readers can pause after each short slice and return later",
        fontsize=11,
    )
    first.insert_text(
        (72, 258),
        "without losing their place in the document.",
        fontsize=11,
    )
    first.insert_text(
        (72, 298), "- Keep one idea per slice.", fontsize=11
    )
    first.insert_text(
        (72, 314), "- Save progress after each block.", fontsize=11
    )
    first.insert_text(
        (72, 330), "- Remove distractions from the reading view.", fontsize=11
    )
    first.insert_text(
        (72, 374),
        "These small habits make long reading feel calm and manageable.",
        fontsize=11,
    )
    first.insert_text((72, 800), "1", fontsize=11)

    second = doc.new_page()
    second.insert_text((72, 72), "Finishing Strong", fontsize=15)
    second.insert_text(
        (72, 110),
        "A good reading system helps the reader return with confidence",
        fontsize=11,
    )
    second.insert_text(
        (72, 126),
        "and keeps the focus on the text rather than the interface.",
        fontsize=11,
    )
    second.insert_text(
        (72, 170),
        "With consistent practice even dense reports become approachable.",
        fontsize=11,
    )
    second.insert_text((72, 800), "2", fontsize=11)

    doc.set_metadata(
        {"title": "PDF Fixture Title", "author": "Fixture Author"}
    )
    path.write_bytes(doc.tobytes())
    doc.close()


def _write_scanned_pdf(path: Path) -> None:
    doc = pymupdf.open()
    page = doc.new_page()
    pixmap = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 120, 80), False)
    pixmap.clear_with(200)
    page.insert_image(pymupdf.Rect(72, 72, 312, 232), pixmap=pixmap)
    path.write_bytes(doc.tobytes())
    doc.close()


def _write_sample_docx(path: Path) -> None:
    document = Document()
    document.core_properties.title = "DOCX Fixture Title"
    document.core_properties.author = "DOCX Author"

    document.add_heading("Kradle DOCX Guide", level=1)
    paragraph = document.add_paragraph("A styled paragraph with ")
    bold_run = paragraph.add_run("bold text")
    bold_run.bold = True
    paragraph.add_run(" and ")
    italic_run = paragraph.add_run("italic text")
    italic_run.italic = True
    paragraph.add_run(
        " that should survive conversion with enough readable words for "
        "detection and slicing."
    )

    document.add_heading("A Clear Subheading", level=2)
    document.add_paragraph(
        "Bullet one: keep reading calm.", style="List Bullet"
    )
    document.add_paragraph(
        "Bullet two: save your progress.", style="List Bullet"
    )
    document.add_paragraph("First numbered step.", style="List Number")
    document.add_paragraph("Second numbered step.", style="List Number")

    table = document.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "Column A"
    table.cell(0, 1).text = "Column B"
    table.cell(1, 0).text = "Value 1"
    table.cell(1, 1).text = "Value 2"

    pixmap = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 16, 16), False)
    pixmap.clear_with(200)
    document.add_picture(io.BytesIO(pixmap.tobytes("png")), width=Inches(0.5))
    document.add_paragraph("A closing paragraph after the picture.")
    document.save(str(path))


def main() -> None:
    _write_sample_pdf(FIXTURES_DIR / "sample.pdf")
    _write_scanned_pdf(FIXTURES_DIR / "scanned.pdf")
    _write_sample_docx(FIXTURES_DIR / "sample.docx")


if __name__ == "__main__":
    main()
