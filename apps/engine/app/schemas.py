from typing import Literal

from pydantic import BaseModel, Field

Language = Literal["en", "ur", "und"]
Direction = Literal["ltr", "rtl"]
SourceType = Literal["url", "pdf", "docx", "text"]


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorDetail


class UrlRequest(BaseModel):
    url: str


class FileRequest(BaseModel):
    url: str
    filename: str = Field(min_length=1, max_length=255)


class TextRequest(BaseModel):
    text: str = Field(min_length=1)
    title: str | None = Field(default=None, max_length=300)


class Slice(BaseModel):
    idx: int = Field(ge=0)
    html: str
    word_count: int = Field(ge=0)
    est_minutes: int = Field(ge=0)
    start_heading: str | None = None


class ProcessedDocument(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    author: str | None = None
    site_name: str | None = None
    source_type: SourceType
    source_url: str | None = None
    language: Language
    direction: Direction
    word_count: int = Field(ge=0)
    est_minutes: int = Field(ge=0)
    slices: list[Slice]
