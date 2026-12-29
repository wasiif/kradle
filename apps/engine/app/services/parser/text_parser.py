import html
import re

from app.config import MAX_TEXT_CHARS
from app.errors import EngineError
from app.schemas import ProcessedDocument
from app.services.document import ParsedContent, assemble_document

MAX_AUTO_TITLE_CHARS = 120


def _collapse_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _split_title(normalized: str) -> tuple[str, str]:
    lines = normalized.split("\n")
    first_index = next(
        (index for index, line in enumerate(lines) if line.strip()), None
    )
    if first_index is None:
        raise EngineError("UNREADABLE", "No readable text was found.", 422)

    candidate = lines[first_index].strip()
    if len(candidate) <= MAX_AUTO_TITLE_CHARS:
        remaining = "\n".join(lines[first_index + 1 :])
        if remaining.strip():
            return candidate, remaining
        return candidate, normalized

    return candidate[:MAX_AUTO_TITLE_CHARS].strip(), normalized


def process_text(text: str, title: str | None = None) -> ProcessedDocument:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    if len(normalized) > MAX_TEXT_CHARS:
        raise EngineError(
            "TOO_LARGE",
            "The text is too long. The limit is 200,000 characters.",
            413,
        )

    if title is not None and title.strip():
        document_title = title.strip()
        body_text = normalized
    else:
        document_title, body_text = _split_title(normalized)

    paragraphs: list[str] = []
    for part in re.split(r"\n\s*\n", body_text):
        collapsed = _collapse_whitespace(part)
        if collapsed:
            paragraphs.append(
                f"<p>{html.escape(collapsed, quote=False)}</p>"
            )

    if not paragraphs:
        raise EngineError("UNREADABLE", "No readable text was found.", 422)

    return assemble_document(
        ParsedContent(title=document_title, blocks_html="".join(paragraphs)),
        source_type="text",
    )
