from pathlib import Path

import httpx
import pytest
import respx
from fastapi.testclient import TestClient

from app.main import create_app
from app.schemas import ProcessedDocument
from app.services import fetcher, file_processor

FIXTURES = Path(__file__).parent / "fixtures"
SAMPLE_PDF = FIXTURES / "sample.pdf"
SAMPLE_DOCX = FIXTURES / "sample.docx"
TEST_KEY = "test-engine-key"
AUTH_HEADERS = {"Authorization": f"Bearer {TEST_KEY}"}
DOCX_MIME = (
    "application/vnd.openxmlformats-officedocument."
    "wordprocessingml.document"
)


class FakeDNS:
    def __init__(self) -> None:
        self.calls: list[tuple[str, int]] = []
        self.mapping: dict[str, list[str]] = {}

    def __call__(self, hostname: str, port: int) -> list[str]:
        self.calls.append((hostname, port))
        if hostname in self.mapping:
            return list(self.mapping[hostname])
        try:
            import ipaddress

            ipaddress.ip_address(hostname)
        except ValueError:
            return ["93.184.216.34"]
        return [hostname]


@pytest.fixture
def public_dns(monkeypatch):
    fake = FakeDNS()
    monkeypatch.setattr(fetcher, "resolve_host", fake)
    return fake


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


def test_process_file_pdf_signed_url_returns_pdf_document(client, public_dns):
    url = "https://storage.example/files/report.pdf?token=abc"
    with respx.mock(assert_all_called=False) as mock:
        route = mock.get(url).mock(
            return_value=httpx.Response(
                200,
                headers={"Content-Type": "application/octet-stream"},
                content=SAMPLE_PDF.read_bytes(),
            )
        )
        response = client.post(
            "/process/file",
            json={"url": url, "filename": "report.pdf"},
            headers=AUTH_HEADERS,
        )

    assert route.called
    assert response.status_code == 200
    document = ProcessedDocument.model_validate(response.json())
    assert document.source_type == "pdf"
    assert document.title == "PDF Fixture Title"
    assert document.slices


def test_process_file_docx_signed_url_returns_docx_document(client, public_dns):
    url = "https://storage.example/files/sample.docx"
    with respx.mock(assert_all_called=False) as mock:
        route = mock.get(url).mock(
            return_value=httpx.Response(
                200,
                headers={"Content-Type": DOCX_MIME},
                content=SAMPLE_DOCX.read_bytes(),
            )
        )
        response = client.post(
            "/process/file",
            json={"url": url, "filename": "sample.docx"},
            headers=AUTH_HEADERS,
        )

    assert route.called
    assert response.status_code == 200
    document = ProcessedDocument.model_validate(response.json())
    assert document.source_type == "docx"
    assert document.title == "DOCX Fixture Title"
    assert document.slices


@pytest.mark.parametrize(
    "filename", ["notes.txt", "macro.docm", "MACRO.DOCM", "archive.zip", "file"]
)
def test_process_file_rejects_unsupported_extension_before_fetch(
    client, public_dns, filename
):
    url = "https://example.com/file"
    with respx.mock(assert_all_called=False) as mock:
        route = mock.get(url).mock(
            return_value=httpx.Response(200, content=b"%PDF-1.7\n")
        )
        response = client.post(
            "/process/file",
            json={"url": url, "filename": filename},
            headers=AUTH_HEADERS,
        )

    assert not route.called
    assert public_dns.calls == []
    _assert_error(response, 415, "UNSUPPORTED_TYPE")


def test_process_file_docx_bytes_named_pdf_is_unsupported(client, public_dns):
    url = "https://storage.example/files/not-really.pdf"
    with respx.mock(assert_all_called=False) as mock:
        route = mock.get(url).mock(
            return_value=httpx.Response(
                200,
                headers={"Content-Type": "application/octet-stream"},
                content=SAMPLE_DOCX.read_bytes(),
            )
        )
        response = client.post(
            "/process/file",
            json={"url": url, "filename": "not-really.pdf"},
            headers=AUTH_HEADERS,
        )

    assert route.called
    _assert_error(response, 415, "UNSUPPORTED_TYPE")


def test_process_file_pdf_bytes_named_docx_is_unsupported(client, public_dns):
    url = "https://storage.example/files/not-really.docx"
    with respx.mock(assert_all_called=False) as mock:
        route = mock.get(url).mock(
            return_value=httpx.Response(
                200,
                headers={"Content-Type": "application/octet-stream"},
                content=SAMPLE_PDF.read_bytes(),
            )
        )
        response = client.post(
            "/process/file",
            json={"url": url, "filename": "not-really.docx"},
            headers=AUTH_HEADERS,
        )

    assert route.called
    _assert_error(response, 415, "UNSUPPORTED_TYPE")


def test_process_file_html_content_type_is_unsupported(client, public_dns):
    url = "https://storage.example/files/page.pdf"
    with respx.mock(assert_all_called=False) as mock:
        mock.get(url).mock(
            return_value=httpx.Response(
                200,
                headers={"Content-Type": "text/html; charset=utf-8"},
                content=b"<html><body><p>not a pdf</p></body></html>",
            )
        )
        response = client.post(
            "/process/file",
            json={"url": url, "filename": "page.pdf"},
            headers=AUTH_HEADERS,
        )

    _assert_error(response, 415, "UNSUPPORTED_TYPE")


@pytest.mark.parametrize(
    ("fixture_path", "filename", "limit_name"),
    [
        (SAMPLE_PDF, "report.pdf", "MAX_PDF_BYTES"),
        (SAMPLE_DOCX, "sample.docx", "MAX_DOCX_BYTES"),
    ],
)
def test_process_file_over_byte_cap_is_too_large(
    client,
    public_dns,
    monkeypatch,
    fixture_path,
    filename,
    limit_name,
):
    data = fixture_path.read_bytes()
    monkeypatch.setattr(file_processor, limit_name, len(data) - 1)
    url = f"https://storage.example/files/{filename}"
    with respx.mock(assert_all_called=False) as mock:
        mock.get(url).mock(
            return_value=httpx.Response(
                200,
                headers={"Content-Type": "application/octet-stream"},
                content=data,
            )
        )
        response = client.post(
            "/process/file",
            json={"url": url, "filename": filename},
            headers=AUTH_HEADERS,
        )

    _assert_error(response, 413, "TOO_LARGE")


def test_process_file_requires_bearer_token(client, public_dns):
    payload = {
        "url": "https://storage.example/files/report.pdf",
        "filename": "report.pdf",
    }
    missing = client.post("/process/file", json=payload)
    _assert_error(missing, 401, "UNAUTHORIZED")

    wrong = client.post(
        "/process/file",
        json=payload,
        headers={"Authorization": "Bearer wrong-key"},
    )
    _assert_error(wrong, 401, "UNAUTHORIZED")


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"url": "https://example.com/file.pdf"},
        {"filename": "report.pdf"},
        {"url": "https://example.com/file.pdf", "filename": ""},
        {"url": 123, "filename": "report.pdf"},
        {"url": "https://example.com/file.pdf", "filename": 123},
        {
            "url": "https://example.com/file.pdf",
            "filename": "a" * 256 + ".pdf",
        },
    ],
)
def test_process_file_invalid_body_returns_payload_invalid_envelope(
    client, public_dns, payload
):
    response = client.post(
        "/process/file", json=payload, headers=AUTH_HEADERS
    )

    _assert_error(response, 422, "PAYLOAD_INVALID")


def test_process_file_redirect_to_private_host_is_blocked(client, public_dns):
    public_dns.mapping["internal.example"] = ["127.0.0.1"]
    start_url = "https://example.com/start"
    private_url = "http://internal.example/secret.pdf"
    with respx.mock(assert_all_called=False) as mock:
        start = mock.get(start_url).mock(
            return_value=httpx.Response(
                302, headers={"Location": private_url}
            )
        )
        private = mock.get(private_url).mock(
            return_value=httpx.Response(
                200,
                headers={"Content-Type": "application/pdf"},
                content=SAMPLE_PDF.read_bytes(),
            )
        )
        response = client.post(
            "/process/file",
            json={"url": start_url, "filename": "report.pdf"},
            headers=AUTH_HEADERS,
        )

    assert start.called
    assert not private.called
    _assert_error(response, 400, "BLOCKED_HOST")
