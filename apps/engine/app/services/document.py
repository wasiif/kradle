from dataclasses import dataclass

from app.config import MAX_TITLE_CHARS
from app.errors import EngineError
from app.schemas import ProcessedDocument, SourceType
from app.services.html_text import html_to_text
from app.services.language import detect_language
from app.services.sanitizer import sanitize_html
from app.services.slicer import slice_html


@dataclass
class ParsedContent:
    title: str
    blocks_html: str
    author: str | None = None
    site_name: str | None = None


def _optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _clean_title(title: str | None) -> str:
    cleaned = (title or "").strip() or "Untitled"
    return cleaned[:MAX_TITLE_CHARS].strip() or "Untitled"


def assemble_document(
    content: ParsedContent,
    *,
    source_type: SourceType,
    source_url: str | None = None,
    drop_images: bool = False,
) -> ProcessedDocument:
    sanitized_html = sanitize_html(content.blocks_html, drop_images=drop_images)
    visible_text = html_to_text(sanitized_html)
    if not visible_text.strip():
        raise EngineError("UNREADABLE", "No readable text was found.", 422)

    language, direction = detect_language(visible_text)
    slices = slice_html(sanitized_html, language)
    if not slices:
        raise EngineError("UNREADABLE", "No readable text was found.", 422)

    return ProcessedDocument(
        title=_clean_title(content.title),
        author=_optional_text(content.author),
        site_name=_optional_text(content.site_name),
        source_type=source_type,
        source_url=source_url,
        language=language,
        direction=direction,
        word_count=sum(item.word_count for item in slices),
        est_minutes=sum(item.est_minutes for item in slices),
        slices=slices,
    )
