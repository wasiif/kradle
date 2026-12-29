import asyncio

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.routes import router as process_router
from app.config import APP_VERSION, MAX_CONCURRENT_PARSE_JOBS
from app.errors import EngineError

_HTTP_ERROR_DETAILS = {
    400: ("BAD_REQUEST", "The request was invalid."),
    401: ("UNAUTHORIZED", "Authentication required."),
    403: ("FORBIDDEN", "You do not have permission to do that."),
    404: ("NOT_FOUND", "Not found."),
    405: ("NOT_FOUND", "Not found."),
    413: ("TOO_LARGE", "The request is too large."),
    415: ("UNSUPPORTED_TYPE", "That file type is not supported."),
    422: ("UNREADABLE", "The request could not be processed."),
}


def _error_response(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message}},
    )


def create_app() -> FastAPI:
    application = FastAPI(title="Kradle Engine", version=APP_VERSION)
    application.state.parse_semaphore = asyncio.Semaphore(MAX_CONCURRENT_PARSE_JOBS)

    @application.exception_handler(EngineError)
    async def handle_engine_error(_request: Request, exc: EngineError) -> JSONResponse:
        return _error_response(exc.status_code, exc.code, exc.message)

    @application.exception_handler(RequestValidationError)
    async def handle_validation_error(
        _request: Request, _exc: RequestValidationError
    ) -> JSONResponse:
        return _error_response(422, "PAYLOAD_INVALID", "The request payload is invalid.")

    @application.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        _request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        code, message = _HTTP_ERROR_DETAILS.get(
            exc.status_code,
            (
                "INTERNAL_ERROR" if exc.status_code >= 500 else "BAD_REQUEST",
                "An unexpected error occurred."
                if exc.status_code >= 500
                else "The request was invalid.",
            ),
        )
        return _error_response(exc.status_code, code, message)

    @application.exception_handler(Exception)
    async def handle_unexpected_error(
        _request: Request, _exc: Exception
    ) -> JSONResponse:
        return _error_response(500, "INTERNAL_ERROR", "An unexpected error occurred.")

    @application.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok", "version": APP_VERSION}

    application.include_router(process_router)

    return application


app = create_app()
