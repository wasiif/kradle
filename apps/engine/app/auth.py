import hmac
import os

from fastapi import Header

from app.errors import EngineError


def require_api_key(authorization: str | None = Header(default=None)) -> None:
    expected = os.environ.get("ENGINE_API_KEY", "")
    if not expected:
        raise EngineError("UNAUTHORIZED", "Authentication required.", 401)

    scheme, separator, token = (authorization or "").partition(" ")
    token = token.strip()
    if (
        not separator
        or scheme.lower() != "bearer"
        or not token
        or not hmac.compare_digest(token, expected)
    ):
        raise EngineError("UNAUTHORIZED", "Authentication required.", 401)
