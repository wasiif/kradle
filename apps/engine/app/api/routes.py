from fastapi import APIRouter, Depends

from app.auth import require_api_key
from app.schemas import ProcessedDocument, TextRequest
from app.services.parser.text_parser import process_text

router = APIRouter(prefix="/process", dependencies=[Depends(require_api_key)])


@router.post("/text", response_model=ProcessedDocument)
async def process_text_route(payload: TextRequest) -> ProcessedDocument:
    return process_text(payload.text, payload.title)
