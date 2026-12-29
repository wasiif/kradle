import pytest
from fastapi.testclient import TestClient

from app.auth import require_api_key
from app.errors import EngineError
from app.main import create_app


def _assert_error_envelope(response, status: int, code: str) -> dict:
    assert response.status_code == status
    body = response.json()
    assert set(body) == {"error"}
    assert body["error"]["code"] == code
    assert isinstance(body["error"]["message"], str)
    assert body["error"]["message"].strip()
    return body


def test_health_is_public_and_returns_version():
    client = TestClient(create_app())

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "1.0.0"}


def test_require_api_key_accepts_matching_bearer_token(monkeypatch):
    monkeypatch.setenv("ENGINE_API_KEY", "super-secret-key")

    assert require_api_key(authorization="Bearer super-secret-key") is None
    assert require_api_key(authorization="bearer super-secret-key") is None


@pytest.mark.parametrize(
    "authorization",
    [None, "", "Bearer wrong-key", "Basic super-secret-key", "super-secret-key"],
)
def test_require_api_key_rejects_missing_or_malformed_credentials(monkeypatch, authorization):
    monkeypatch.setenv("ENGINE_API_KEY", "super-secret-key")

    with pytest.raises(EngineError) as exc_info:
        require_api_key(authorization=authorization)

    error = exc_info.value
    assert error.code == "UNAUTHORIZED"
    assert error.status_code == 401
    assert error.message.strip()


@pytest.mark.parametrize("value", [None, ""])
def test_require_api_key_rejects_when_server_key_is_missing(monkeypatch, value):
    if value is None:
        monkeypatch.delenv("ENGINE_API_KEY", raising=False)
    else:
        monkeypatch.setenv("ENGINE_API_KEY", value)

    with pytest.raises(EngineError) as exc_info:
        require_api_key(authorization="Bearer anything")

    error = exc_info.value
    assert error.code == "UNAUTHORIZED"
    assert error.status_code == 401


def test_engine_error_is_rendered_as_json_envelope():
    application = create_app()

    @application.get("/test-engine-error")
    def raise_engine_error():
        raise EngineError("UNREADABLE", "Nothing readable was found.", 422)

    client = TestClient(application)

    response = client.get("/test-engine-error")

    body = _assert_error_envelope(response, 422, "UNREADABLE")
    assert body["error"]["message"] == "Nothing readable was found."


def test_unknown_route_returns_not_found_envelope():
    client = TestClient(create_app())

    response = client.get("/does-not-exist")

    body = _assert_error_envelope(response, 404, "NOT_FOUND")
    assert body["error"]["message"] == "Not found."


def test_unexpected_exception_returns_safe_internal_error_envelope():
    application = create_app()

    @application.get("/test-unexpected-error")
    def raise_unexpected_error():
        raise RuntimeError("secret internal details")

    client = TestClient(application, raise_server_exceptions=False)

    response = client.get("/test-unexpected-error")

    body = _assert_error_envelope(response, 500, "INTERNAL_ERROR")
    assert "secret internal details" not in response.text
    assert "Traceback" not in response.text
    assert body["error"]["message"] == "An unexpected error occurred."
