from __future__ import annotations

import html as html_lib
import re
from dataclasses import dataclass

import pymupdf

from app.config import MAX_PDF_BYTES, MAX_PDF_PAGES, MAX_TITLE_CHARS
from app.errors import EngineError
from app.schemas import ProcessedDocument
from app.services.document import ParsedContent, assemble_document

BULLET_RE = re.compile(r"^[•▪◦\-*]\s+")
PAGE_NUMBER_RE = re.compile(r"^(?:page\s+)?\d{1,4}$", re.IGNORECASE)

MIN_TEXT_CHARS = 200
SCAN_MESSAGE = "This PDF looks like a scan. Try a text-based PDF."
PARSE_FAILED_MESSAGE = "The PDF could not be parsed."
PASSWORD_MESSAGE = "This PDF is password-protected."


@dataclass
class _Line:
    text: str
    size: float
    x0: float
    y0: float
    y1: float

    @property
    def height(self) -> float:
        return max(self.y1 - self.y0, self.size, 1.0)


@dataclass
class _Element:
    kind: str
    text: str


def _extract_page_lines(page: object) -> list[_Line]:
    page_dict = page.get_text("dict")
    lines: list[_Line] = []
    for block in page_dict.get("blocks", []):
        if block.get("type") not in (0, None):
            continue
        for line_dict in block.get("lines", []):
            spans = [
                span
                for span in line_dict.get("spans", [])
                if isinstance(span.get("text"), str) and span["text"].strip()
            ]
            if not spans:
                continue
            text = " ".join("".join(span["text"] for span in spans).split())
            if not text:
                continue
            weight_total = 0
            weighted_size = 0.0
            for span in spans:
                span_text = span["text"].strip()
                weight = max(len(span_text), 1)
                try:
                    span_size = float(span.get("size", 0.0))
                except (TypeError, ValueError):
                    span_size = 0.0
                if span_size <= 0:
                    continue
                weight_total += weight
                weighted_size += span_size * weight
            size = weighted_size / weight_total if weight_total else 11.0
            bbox = line_dict.get("bbox") or (0.0, 0.0, 0.0, 0.0)
            lines.append(
                _Line(
                    text=text,
                    size=size,
                    x0=float(bbox[0]),
                    y0=float(bbox[1]),
                    y1=float(bbox[3]),
                )
            )
    return lines


def _body_font_size(lines: list[_Line]) -> float:
    samples: list[tuple[float, int]] = []
    for line in lines:
        if line.size <= 0:
            continue
        weight = len(re.sub(r"\s+", "", line.text))
        if weight:
            samples.append((line.size, weight))
    if not samples:
        return 11.0
    samples.sort(key=lambda item: item[0])
    half = sum(weight for _, weight in samples) / 2
    accumulated = 0
    for size, weight in samples:
        accumulated += weight
        if accumulated >= half:
            return size
    return samples[-1][0]


def _classify_line(line: _Line, body_size: float) -> str | None:
    if PAGE_NUMBER_RE.fullmatch(line.text.strip()):
        return None
    if BULLET_RE.match(line.text):
        return "li"
    ratio = line.size / body_size
    if ratio + 1e-9 >= 1.6:
        return "h1"
    if ratio + 1e-9 >= 1.35:
        return "h2"
    if ratio + 1e-9 >= 1.2:
        return "h3"
    return "p"


def _build_elements(
    lines: list[_Line], body_size: float
) -> list[_Element]:
    elements: list[_Element] = []
    previous: _Line | None = None
    previous_kind: str | None = None
    previous_size = 0.0

    for line in lines:
        kind = _classify_line(line, body_size)
        if kind is None:
            previous = None
            previous_kind = None
            continue

        text = line.text
        if kind == "li":
            text = BULLET_RE.sub("", text, count=1).strip()
            if not text:
                previous = None
                previous_kind = None
                continue
            elements.append(_Element(kind="li", text=text))
            previous = line
            previous_kind = kind
            previous_size = line.size
            continue

        if (
            previous is not None
            and previous_kind == kind
            and elements
            and kind in {"p", "h1", "h2", "h3"}
        ):
            vertical_gap = line.y0 - previous.y0
            line_height = max(previous.height, line.height)
            size_changed = abs(line.size - previous_size) > 0.5
            if vertical_gap <= 1.5 * line_height and not size_changed:
                elements[-1].text = f"{elements[-1].text} {text}"
                previous = line
                previous_size = line.size
                continue

        elements.append(_Element(kind=kind, text=text))
        previous = line
        previous_kind = kind
        previous_size = line.size

    return elements


def _render_elements(elements: list[_Element]) -> str:
    parts: list[str] = []
    in_list = False
    for element in elements:
        escaped = html_lib.escape(element.text, quote=False)
        if element.kind == "li":
            if not in_list:
                parts.append("<ul>")
                in_list = True
            parts.append(f"<li>{escaped}</li>")
            continue
        if in_list:
            parts.append("</ul>")
            in_list = False
        parts.append(f"<{element.kind}>{escaped}</{element.kind}>")
    if in_list:
        parts.append("</ul>")
    return "".join(parts)


def _clean_metadata_text(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    stripped = value.strip()
    return stripped or None


def _filename_stem(filename: str) -> str:
    base = filename.replace("\\", "/").rsplit("/", 1)[-1]
    stem = base.rsplit(".", 1)[0] if "." in base else base
    return stem.strip()


def process_pdf(data: bytes, filename: str) -> ProcessedDocument:
    if len(data) > MAX_PDF_BYTES:
        raise EngineError("TOO_LARGE", "The PDF is too large to process.", 413)

    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise EngineError("PARSE_FAILED", PARSE_FAILED_MESSAGE, 422) from exc

    try:
        if doc.needs_pass:
            try:
                unlocked = doc.authenticate("")
            except Exception:
                unlocked = 0
            if not unlocked:
                raise EngineError("UNREADABLE", PASSWORD_MESSAGE, 422)

        page_count = doc.page_count
        if page_count > MAX_PDF_PAGES:
            raise EngineError(
                "TOO_LARGE", "The PDF has too many pages.", 413
            )

        lines: list[_Line] = []
        for page_index in range(page_count):
            lines.extend(_extract_page_lines(doc.load_page(page_index)))

        metadata = doc.metadata if isinstance(doc.metadata, dict) else {}
    except EngineError:
        raise
    except Exception as exc:
        raise EngineError("PARSE_FAILED", PARSE_FAILED_MESSAGE, 422) from exc
    finally:
        try:
            doc.close()
        except Exception:
            pass

    non_whitespace_chars = sum(
        len(re.sub(r"\s+", "", line.text)) for line in lines
    )
    if non_whitespace_chars < MIN_TEXT_CHARS:
        raise EngineError("UNREADABLE", SCAN_MESSAGE, 422)

    body_size = _body_font_size(lines)
    elements = _build_elements(lines, body_size)
    blocks_html = _render_elements(elements)

    metadata_title = _clean_metadata_text(metadata.get("title"))
    author = _clean_metadata_text(metadata.get("author"))
    title = metadata_title or _filename_stem(filename) or "Untitled"
    title = title[:MAX_TITLE_CHARS].strip() or "Untitled"

    return assemble_document(
        ParsedContent(
            title=title,
            blocks_html=blocks_html,
            author=author,
            site_name=None,
        ),
        source_type="pdf",
    )
