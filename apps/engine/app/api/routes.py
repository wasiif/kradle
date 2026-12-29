from fastapi import APIRouter, Depends

from app.auth import require_api_key
from app.dependencies import acquire_parse_slot
from app.schemas import FileRequest, ProcessedDocument, TextRequest, UrlRequest
from app.services.file_processor import process_file
from app.services.parser.text_parser import process_text
from app.services.scraper.url_scraper import process_url

router = APIRouter(
    prefix="/process",
    dependencies=[Depends(require_api_key), Depends(acquire_parse_slot)],
)


@router.post("/text", response_model=ProcessedDocument)
async def process_text_route(payload: TextRequest) -> ProcessedDocument:
    return process_text(payload.text, payload.title)


@router.post("/url", response_model=ProcessedDocument)
async def process_url_route(payload: UrlRequest) -> ProcessedDocument:
    return await process_url(payload.url)


@router.post("/file", response_model=ProcessedDocument)
async def process_file_route(payload: FileRequest) -> ProcessedDocument:
    return await process_file(payload.url, payload.filename)
