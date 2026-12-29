from __future__ import annotations

from pathlib import Path

from app.config import MAX_DOCX_BYTES, MAX_PDF_BYTES
from app.errors import EngineError
from app.schemas import ProcessedDocument
from app.services.fetcher import safe_fetch
from app.services.parser.docx_parser import process_docx, sniff_docx
from app.services.parser.pdf_parser import process_pdf

FILE_FETCH_TIMEOUT_SECONDS = 30.0
FILE_MAX_REDIRECTS = 5
FILE_CONTENT_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/octet-stream",
}


def _unsupported_file() -> EngineError:
    return EngineError("UNSUPPORTED_TYPE", "That file type is not supported.", 415)


async def process_file(url: str, filename: str) -> ProcessedDocument:
    suffix = Path(filename).suffix.lower()
    if filename.lower().endswith(".docm") or suffix not in {".pdf", ".docx"}:
        raise _unsupported_file()

    max_bytes = MAX_DOCX_BYTES if suffix == ".docx" else MAX_PDF_BYTES
    result = await safe_fetch(
        url,
        allowed_content_types=FILE_CONTENT_TYPES,
        max_bytes=max_bytes,
        timeout=FILE_FETCH_TIMEOUT_SECONDS,
        max_redirects=FILE_MAX_REDIRECTS,
    )

    if suffix == ".pdf":
        if not result.content.startswith(b"%PDF-"):
            raise EngineError(
                "UNSUPPORTED_TYPE",
                "The file does not match its extension.",
                415,
            )
        return process_pdf(result.content, filename)

    if sniff_docx(result.content) != "valid":
        raise EngineError(
            "UNSUPPORTED_TYPE",
            "The file does not match its extension.",
            415,
        )
    return process_docx(result.content, filename)
