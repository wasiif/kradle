from __future__ import annotations

import io
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

import mammoth

from app.config import MAX_DOCX_BYTES, MAX_TITLE_CHARS
from app.errors import EngineError
from app.schemas import ProcessedDocument
from app.services.document import ParsedContent, assemble_document

REQUIRED_PARTS = {"[Content_Types].xml", "word/document.xml"}
STYLE_MAP = """
p.Heading1 => h1:fresh
p.Heading2 => h2:fresh
p.Heading3 => h3:fresh
p.Heading4 => h4:fresh
p.Heading5 => h4:fresh
p.Heading6 => h4:fresh
p[style-name='Heading 1'] => h1:fresh
p[style-name='Heading 2'] => h2:fresh
p[style-name='Heading 3'] => h3:fresh
p[style-name='Heading 4'] => h4:fresh
p[style-name='Heading 5'] => h4:fresh
p[style-name='Heading 6'] => h4:fresh
"""


def _unsupported_type() -> EngineError:
    return EngineError(
        "UNSUPPORTED_TYPE", "Macro-enabled Word documents are not supported.", 415
    )


def sniff_docx(data: bytes) -> str:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            names = set(archive.namelist())
            if not REQUIRED_PARTS.issubset(names):
                return "invalid"
            content_types = archive.read("[Content_Types].xml").decode(
                "utf-8", errors="replace"
            )
            if "macroenabled" in content_types.lower():
                return "macro"
            for name in names:
                lower_name = name.lower()
                if lower_name.endswith("vbaproject.bin") or "vbadata" in lower_name:
                    return "macro"
        return "valid"
    except Exception:
        return "invalid"


def _read_core_properties(data: bytes) -> tuple[str | None, str | None]:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if "docProps/core.xml" not in archive.namelist():
                return None, None
            raw = archive.read("docProps/core.xml")
    except Exception as exc:
        raise EngineError(
            "PARSE_FAILED", "The DOCX could not be parsed.", 422
        ) from exc

    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        raise EngineError(
            "PARSE_FAILED", "The DOCX could not be parsed.", 422
        ) from exc

    title: str | None = None
    author: str | None = None
    for child in list(root):
        if not isinstance(child.tag, str):
            continue
        local_name = child.tag.rsplit("}", 1)[-1]
        text = (child.text or "").strip()
        if not text:
            continue
        if local_name == "title" and title is None:
            title = text
        elif local_name == "creator" and author is None:
            author = text
    return title, author


def _clean_optional(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def process_docx(data: bytes, filename: str) -> ProcessedDocument:
    if filename.lower().endswith(".docm"):
        raise _unsupported_type()
    if len(data) > MAX_DOCX_BYTES:
        raise EngineError(
            "TOO_LARGE", "The document is too large to process.", 413
        )

    status = sniff_docx(data)
    if status == "macro":
        raise _unsupported_type()
    if status != "valid":
        raise EngineError("PARSE_FAILED", "The DOCX could not be parsed.", 422)

    core_title, author = _read_core_properties(data)

    try:
        result = mammoth.convert_to_html(
            io.BytesIO(data),
            style_map=STYLE_MAP,
            convert_image=lambda image: [],
        )
        blocks_html = result.value
    except Exception as exc:
        raise EngineError(
            "PARSE_FAILED", "The DOCX could not be parsed.", 422
        ) from exc

    if not isinstance(blocks_html, str):
        blocks_html = str(blocks_html or "")

    title = (
        _clean_optional(core_title)
        or Path(filename).stem.strip()
        or "Untitled"
    )
    title = title[:MAX_TITLE_CHARS].strip() or "Untitled"

    return assemble_document(
        ParsedContent(
            title=title,
            blocks_html=blocks_html,
            author=_clean_optional(author),
            site_name=None,
        ),
        source_type="docx",
        drop_images=True,
    )
