import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.schemas import ProcessedDocument

TEST_KEY = "test-engine-key"
AUTH_HEADERS = {"Authorization": f"Bearer {TEST_KEY}"}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("ENGINE_API_KEY", TEST_KEY)
    return TestClient(create_app())


def _assert_error(response, status: int, code: str) -> dict:
    assert response.status_code == status
    body = response.json()
    assert set(body) == {"error"}
    assert body["error"]["code"] == code
    assert isinstance(body["error"]["message"], str)
    assert body["error"]["message"].strip()
    return body


def test_process_text_requires_bearer_token(client):
    response = client.post("/process/text", json={"text": "Hello world."})

    _assert_error(response, 401, "UNAUTHORIZED")


def test_process_text_rejects_wrong_bearer_token(client):
    response = client.post(
        "/process/text",
        json={"text": "Hello world."},
        headers={"Authorization": "Bearer wrong-key"},
    )

    _assert_error(response, 401, "UNAUTHORIZED")


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"text": ["not", "a", "string"]},
        {"text": "Hello.", "title": ["not", "a", "string"]},
        {"text": ""},
    ],
)
def test_process_text_invalid_body_returns_payload_invalid_envelope(client, payload):
    response = client.post("/process/text", json=payload, headers=AUTH_HEADERS)

    _assert_error(response, 422, "PAYLOAD_INVALID")


def test_process_text_returns_processed_document(client):
    response = client.post(
        "/process/text",
        json={"text": "A short pasted note.", "title": "Pasted Note"},
        headers=AUTH_HEADERS,
    )

    assert response.status_code == 200
    document = ProcessedDocument.model_validate(response.json())
    assert document.title == "Pasted Note"
    assert document.source_type == "text"
    assert document.source_url is None
    assert document.language == "en"
    assert document.direction == "ltr"
    assert document.slices
    assert document.word_count == 4


def test_process_text_engine_error_returns_mapped_envelope(client):
    response = client.post(
        "/process/text", json={"text": " \n\n  "}, headers=AUTH_HEADERS
    )

    _assert_error(response, 422, "UNREADABLE")


def test_process_text_too_large_returns_413_envelope(client):
    response = client.post(
        "/process/text", json={"text": "a" * 200_001}, headers=AUTH_HEADERS
    )

    _assert_error(response, 413, "TOO_LARGE")


def test_unknown_route_returns_not_found_envelope(client):
    response = client.get("/does-not-exist")

    _assert_error(response, 404, "NOT_FOUND")
