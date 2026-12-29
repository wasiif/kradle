import ipaddress
import socket
from contextlib import contextmanager

import httpx
import pytest
import respx

from app.errors import EngineError
from app.services import fetcher
from app.services.fetcher import (
    FetchResult,
    decode_text,
    safe_fetch,
    validate_public_addresses,
    validate_url,
)


@contextmanager
def raises_engine_error(code: str, status: int):
    with pytest.raises(EngineError) as exc_info:
        yield
    error = exc_info.value
    assert error.code == code
    assert error.status_code == status
    assert error.message.strip()


class FakeDNS:
    def __init__(self) -> None:
        self.calls: list[tuple[str, int]] = []
        self.mapping: dict[str, list[str]] = {}
        self.error: BaseException | None = None

    def __call__(self, hostname: str, port: int) -> list[str]:
        self.calls.append((hostname, port))
        if self.error is not None:
            raise self.error
        if hostname in self.mapping:
            return list(self.mapping[hostname])
        try:
            ipaddress.ip_address(hostname)
        except ValueError:
            return ["93.184.216.34"]
        return [hostname]


@pytest.fixture
def dns(monkeypatch):
    fake = FakeDNS()
    monkeypatch.setattr(fetcher, "resolve_host", fake)
    return fake


class _AsyncByteStream(httpx.AsyncByteStream):
    def __init__(self, chunks: list[bytes]) -> None:
        self._chunks = chunks

    async def __aiter__(self):
        for chunk in self._chunks:
            yield chunk

    async def aclose(self) -> None:
        return None


@pytest.mark.parametrize(
    "url",
    [
        "ftp://example.com/file",
        "file:///etc/passwd",
        "javascript:alert(1)",
        "data:text/html,<h1>x</h1>",
        "http:///missing-host",
        "//example.com/path",
        "",
        "not a url",
        "https://user:pass@example.com/",
        "https://user@example.com/",
        "https://example.com:21/",
        "https://example.com:8000/",
        "https://example.com:abc/",
        "https://example.com:99999/",
        "http://exa mple.com/",
        "http://[::1/",
    ],
)
def test_validate_url_rejects_invalid_urls(url):
    with raises_engine_error("INVALID_URL", 400):
        validate_url(url)


@pytest.mark.parametrize(
    ("url", "expected_hostname"),
    [
        ("http://example.com/path", "example.com"),
        ("https://Example.COM/path", "example.com"),
        ("https://example.com:443/path", "example.com"),
        ("http://example.com:80/path", "example.com"),
        ("http://example.com:8080/path", "example.com"),
        ("https://example.com:8443/path", "example.com"),
        ("http://[2001:db8::1]/path", "2001:db8::1"),
    ],
)
def test_validate_url_accepts_valid_urls(url, expected_hostname):
    assert validate_url(url) == expected_hostname


@pytest.mark.parametrize(
    "addresses",
    [
        ["127.0.0.1"],
        ["10.0.0.1"],
        ["172.16.0.1"],
        ["192.168.1.1"],
        ["169.254.169.254"],
        ["0.0.0.0"],
        ["::1"],
        ["fc00::1"],
        ["fe80::1"],
        ["::ffff:127.0.0.1"],
        ["93.184.216.34", "127.0.0.1"],
        [],
        ["not-an-ip"],
    ],
)
def test_validate_public_addresses_blocks_non_global_or_empty(addresses):
    with raises_engine_error("BLOCKED_HOST", 400):
        validate_public_addresses(addresses)


@pytest.mark.parametrize(
    "addresses",
    [
        ["93.184.216.34"],
        ["2606:2800:220:1:248:1893:25c8:1946"],
        ["93.184.216.34", "8.8.8.8"],
        ["2001:4860:4860::8888"],
    ],
)
def test_validate_public_addresses_allows_public_addresses(addresses):
    assert validate_public_addresses(addresses) is None


def test_resolve_host_uses_socket_and_deduplicates(monkeypatch):
    def fake_getaddrinfo(host, port, type=None):
        assert host == "example.com"
        assert port == 443
        assert type == socket.SOCK_STREAM
        return [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", port)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", port)),
            (
                socket.AF_INET6,
                socket.SOCK_STREAM,
                6,
                "",
                ("2606:2800:220:1:248:1893:25c8:1946", port, 0, 0),
            ),
        ]

    monkeypatch.setattr(fetcher.socket, "getaddrinfo", fake_getaddrinfo)

    assert fetcher.resolve_host("example.com", 443) == [
        "93.184.216.34",
        "2606:2800:220:1:248:1893:25c8:1946",
    ]


async def test_safe_fetch_success_with_latin1_charset(dns):
    body = "café".encode("latin-1")
    with respx.mock(assert_all_called=False) as mock:
        route = mock.get("https://example.com/page").mock(
            return_value=httpx.Response(
                200,
                headers={"Content-Type": "text/html; charset=ISO-8859-1"},
                content=body,
            )
        )
        result = await safe_fetch(
            "https://example.com/page",
            allowed_content_types={"text/html"},
            max_bytes=1024,
        )

    assert route.called
    assert result == FetchResult(
        url="https://example.com/page",
        content=body,
        content_type="text/html",
        charset="ISO-8859-1",
    )
    assert decode_text(result) == "café"
    assert dns.calls == [("example.com", 443)]


async def test_safe_fetch_unknown_charset_falls_back_to_utf8_with_replacement(dns):
    body = "café".encode("utf-8")
    with respx.mock(assert_all_called=False) as mock:
        mock.get("https://example.com/unknown").mock(
            return_value=httpx.Response(
                200,
                headers={"Content-Type": "text/plain; charset=x-not-real"},
                content=body,
            )
        )
        result = await safe_fetch(
            "https://example.com/unknown",
            allowed_content_types={"text/plain"},
            max_bytes=1024,
        )

    assert result.charset == "x-not-real"
    assert decode_text(result) == "café"

    invalid = FetchResult(
        url="https://example.com/invalid",
        content=b"bad \xff byte",
        content_type="text/plain",
        charset=None,
    )
    assert decode_text(invalid) == "bad \ufffd byte"


async def test_safe_fetch_follows_relative_and_absolute_redirects(dns):
    with respx.mock(assert_all_called=False) as mock:
        start = mock.get("https://example.com/start").mock(
            return_value=httpx.Response(302, headers={"Location": "/next"})
        )
        next_route = mock.get("https://example.com/next").mock(
            return_value=httpx.Response(
                301, headers={"Location": "https://other.example/final"}
            )
        )
        final = mock.get("https://other.example/final").mock(
            return_value=httpx.Response(
                200,
                headers={"Content-Type": "text/plain"},
                content=b"done",
            )
        )
        result = await safe_fetch(
            "https://example.com/start",
            allowed_content_types={"text/plain"},
            max_bytes=1024,
        )

    assert start.called and next_route.called and final.called
    assert result.url == "https://other.example/final"
    assert result.content == b"done"
    assert ("example.com", 443) in dns.calls
    assert ("other.example", 443) in dns.calls


async def test_redirect_to_metadata_address_is_blocked_without_second_request(dns):
    metadata_url = "http://169.254.169.254/latest/meta-data/"
    with respx.mock(assert_all_called=False) as mock:
        start = mock.get("https://example.com/start").mock(
            return_value=httpx.Response(302, headers={"Location": metadata_url})
        )
        metadata = mock.get(metadata_url).mock(
            return_value=httpx.Response(
                200,
                headers={"Content-Type": "text/plain"},
                content=b"secret",
            )
        )
        with raises_engine_error("BLOCKED_HOST", 400):
            await safe_fetch(
                "https://example.com/start",
                allowed_content_types={"text/plain"},
                max_bytes=1024,
            )

    assert start.called
    assert not metadata.called


async def test_redirect_to_private_hostname_is_blocked_without_second_request(dns):
    dns.mapping["internal.example"] = ["10.0.0.5"]
    target_url = "http://internal.example/secret"
    with respx.mock(assert_all_called=False) as mock:
        start = mock.get("https://example.com/start").mock(
            return_value=httpx.Response(302, headers={"Location": target_url})
        )
        target = mock.get(target_url).mock(
            return_value=httpx.Response(
                200,
                headers={"Content-Type": "text/plain"},
                content=b"secret",
            )
        )
        with raises_engine_error("BLOCKED_HOST", 400):
            await safe_fetch(
                "https://example.com/start",
                allowed_content_types={"text/plain"},
                max_bytes=1024,
            )

    assert start.called
    assert not target.called


async def test_mixed_public_and_private_dns_answers_are_blocked(dns):
    dns.mapping["example.com"] = ["93.184.216.34", "127.0.0.1"]
    with respx.mock(assert_all_called=False) as mock:
        route = mock.get("https://example.com/page").mock(
            return_value=httpx.Response(
                200,
                headers={"Content-Type": "text/plain"},
                content=b"never",
            )
        )
        with raises_engine_error("BLOCKED_HOST", 400):
            await safe_fetch(
                "https://example.com/page",
                allowed_content_types={"text/plain"},
                max_bytes=1024,
            )

    assert not route.called


async def test_five_redirects_then_success(dns):
    with respx.mock(assert_all_called=False) as mock:
        for index in range(5):
            route = mock.get(f"https://example.com/r{index}").mock(
                return_value=httpx.Response(
                    302, headers={"Location": f"/r{index + 1}"}
                )
            )
            assert route is not None
        final = mock.get("https://example.com/r5").mock(
            return_value=httpx.Response(
                200,
                headers={"Content-Type": "text/plain"},
                content=b"arrived",
            )
        )
        result = await safe_fetch(
            "https://example.com/r0",
            allowed_content_types={"text/plain"},
            max_bytes=1024,
        )

    assert final.called
    assert result.url == "https://example.com/r5"
    assert result.content == b"arrived"


async def test_six_redirects_fail_and_do_not_request_last_target(dns):
    with respx.mock(assert_all_called=False) as mock:
        last = mock.get("https://example.com/r6").mock(
            return_value=httpx.Response(
                200,
                headers={"Content-Type": "text/plain"},
                content=b"never",
            )
        )
        for index in range(6):
            route = mock.get(f"https://example.com/r{index}").mock(
                return_value=httpx.Response(
                    302, headers={"Location": f"/r{index + 1}"}
                )
            )
            assert route is not None
        with raises_engine_error("FETCH_FAILED", 502):
            await safe_fetch(
                "https://example.com/r0",
                allowed_content_types={"text/plain"},
                max_bytes=1024,
            )

    assert not last.called


async def test_redirect_without_location_is_fetch_failed(dns):
    with respx.mock(assert_all_called=False) as mock:
        mock.get("https://example.com/start").mock(
            return_value=httpx.Response(302)
        )
        with raises_engine_error("FETCH_FAILED", 502):
            await safe_fetch(
                "https://example.com/start",
                allowed_content_types={"text/plain"},
                max_bytes=1024,
            )


async def test_disallowed_content_type_is_unsupported(dns):
    with respx.mock(assert_all_called=False) as mock:
        mock.get("https://example.com/data").mock(
            return_value=httpx.Response(
                200,
                headers={"Content-Type": "application/json"},
                content=b"{}",
            )
        )
        with raises_engine_error("UNSUPPORTED_TYPE", 415):
            await safe_fetch(
                "https://example.com/data",
                allowed_content_types={"text/html"},
                max_bytes=1024,
            )


@pytest.mark.parametrize("status_code", [404, 500])
async def test_non_2xx_is_fetch_failed(dns, status_code):
    with respx.mock(assert_all_called=False) as mock:
        mock.get("https://example.com/error").mock(
            return_value=httpx.Response(
                status_code,
                headers={"Content-Type": "text/plain"},
                content=b"error",
            )
        )
        with raises_engine_error("FETCH_FAILED", 502):
            await safe_fetch(
                "https://example.com/error",
                allowed_content_types={"text/plain"},
                max_bytes=1024,
            )


async def test_content_length_over_limit_is_too_large(dns):
    with respx.mock(assert_all_called=False) as mock:
        mock.get("https://example.com/large").mock(
            return_value=httpx.Response(
                200,
                headers={
                    "Content-Type": "text/plain",
                    "Content-Length": "101",
                },
                content=b"x" * 101,
            )
        )
        with raises_engine_error("TOO_LARGE", 413):
            await safe_fetch(
                "https://example.com/large",
                allowed_content_types={"text/plain"},
                max_bytes=100,
            )


async def test_chunked_stream_over_limit_is_too_large_without_content_length(dns):
    response = httpx.Response(
        200,
        headers={"Content-Type": "text/plain"},
        stream=_AsyncByteStream([b"a" * 60, b"b" * 60]),
    )
    with respx.mock(assert_all_called=False) as mock:
        mock.get("https://example.com/chunked").mock(return_value=response)
        with raises_engine_error("TOO_LARGE", 413):
            await safe_fetch(
                "https://example.com/chunked",
                allowed_content_types={"text/plain"},
                max_bytes=100,
            )


@pytest.mark.parametrize(
    "exc",
    [httpx.ReadTimeout("timed out"), httpx.ConnectError("connection failed")],
)
async def test_httpx_errors_are_fetch_failed(dns, exc):
    with respx.mock(assert_all_called=False) as mock:
        mock.get("https://example.com/fail").mock(side_effect=exc)
        with raises_engine_error("FETCH_FAILED", 502):
            await safe_fetch(
                "https://example.com/fail",
                allowed_content_types={"text/plain"},
                max_bytes=1024,
            )


async def test_dns_failure_is_fetch_failed(dns):
    dns.error = socket.gaierror("name resolution failed")
    with respx.mock(assert_all_called=False) as mock:
        route = mock.get("https://example.com/page").mock(
            return_value=httpx.Response(
                200,
                headers={"Content-Type": "text/plain"},
                content=b"never",
            )
        )
        with raises_engine_error("FETCH_FAILED", 502):
            await safe_fetch(
                "https://example.com/page",
                allowed_content_types={"text/plain"},
                max_bytes=1024,
            )

    assert not route.called
