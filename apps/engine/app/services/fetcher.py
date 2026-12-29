from __future__ import annotations

import asyncio
import ipaddress
import socket
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit

import httpx

from app.errors import EngineError

ALLOWED_PORTS = {80, 443, 8080, 8443}
REDIRECT_STATUSES = {301, 302, 303, 307, 308}
METADATA_ADDRESSES = {ipaddress.ip_address("169.254.169.254")}

_HTTPX_ERRORS = (
    httpx.HTTPError,
    httpx.InvalidURL,
    getattr(httpx, "StreamError", httpx.HTTPError),
)


@dataclass(frozen=True)
class FetchResult:
    url: str
    content: bytes
    content_type: str
    charset: str | None


def _invalid_url() -> EngineError:
    return EngineError("INVALID_URL", "That URL is not valid.", 400)


def _blocked_host() -> EngineError:
    return EngineError("BLOCKED_HOST", "That address is not allowed.", 400)


def _fetch_failed() -> EngineError:
    return EngineError("FETCH_FAILED", "The page could not be fetched.", 502)


def _too_large() -> EngineError:
    return EngineError("TOO_LARGE", "The page is too large to process.", 413)


def _unsupported_type() -> EngineError:
    return EngineError(
        "UNSUPPORTED_TYPE", "That content type is not supported.", 415
    )


def validate_url(url: str) -> str:
    if (
        not isinstance(url, str)
        or not url
        or any(char.isspace() or ord(char) < 32 for char in url)
    ):
        raise _invalid_url()

    try:
        parsed = urlsplit(url)
    except ValueError as exc:
        raise _invalid_url() from exc

    if parsed.scheme.lower() not in {"http", "https"}:
        raise _invalid_url()
    if (
        "@" in parsed.netloc
        or parsed.username is not None
        or parsed.password is not None
    ):
        raise _invalid_url()

    try:
        hostname = parsed.hostname
        port = parsed.port
    except ValueError as exc:
        raise _invalid_url() from exc

    if not hostname:
        raise _invalid_url()
    if any(char.isspace() or ord(char) < 32 for char in hostname):
        raise _invalid_url()
    if port is not None and port not in ALLOWED_PORTS:
        raise _invalid_url()

    return hostname


def resolve_host(hostname: str, port: int) -> list[str]:
    infos = socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
    addresses: list[str] = []
    seen: set[str] = set()
    for info in infos:
        address = info[4][0]
        if address not in seen:
            seen.add(address)
            addresses.append(address)
    return addresses


def validate_public_addresses(addresses: list[str]) -> None:
    if not addresses:
        raise _blocked_host()

    for raw_address in addresses:
        try:
            address = ipaddress.ip_address(raw_address)
        except ValueError as exc:
            raise _blocked_host() from exc

        if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped:
            mapped = address.ipv4_mapped
            if not mapped.is_global or mapped in METADATA_ADDRESSES:
                raise _blocked_host()

        if (
            address in METADATA_ADDRESSES
            or not address.is_global
            or address.is_private
            or address.is_loopback
            or address.is_link_local
            or address.is_multicast
            or address.is_reserved
            or address.is_unspecified
        ):
            raise _blocked_host()


def _parse_content_type(header: str) -> tuple[str, str | None]:
    parts = header.split(";")
    media_type = parts[0].strip().lower()
    charset: str | None = None
    for part in parts[1:]:
        if "=" not in part:
            continue
        key, value = part.split("=", 1)
        if key.strip().lower() == "charset":
            cleaned = value.strip().strip("\"'")
            charset = cleaned or None
    return media_type, charset


def decode_text(result: FetchResult) -> str:
    if result.charset:
        try:
            return result.content.decode(result.charset, errors="replace")
        except LookupError:
            pass
    return result.content.decode("utf-8", errors="replace")


async def safe_fetch(
    url: str,
    *,
    allowed_content_types: set[str],
    max_bytes: int,
    timeout: float = 15.0,
    max_redirects: int = 5,
) -> FetchResult:
    allowed = {item.strip().lower() for item in allowed_content_types}
    current_url = url
    redirect_count = 0

    try:
        async with httpx.AsyncClient(
            follow_redirects=False, timeout=timeout
        ) as client:
            while True:
                hostname = validate_url(current_url)
                parsed = urlsplit(current_url)
                port = parsed.port
                if port is None:
                    port = 443 if parsed.scheme.lower() == "https" else 80

                try:
                    addresses = await asyncio.to_thread(
                        resolve_host, hostname, port
                    )
                except (OSError, UnicodeError) as exc:
                    raise _fetch_failed() from exc

                validate_public_addresses(addresses)

                try:
                    async with client.stream("GET", current_url) as response:
                        if response.status_code in REDIRECT_STATUSES:
                            location = response.headers.get("location")
                            if not location:
                                raise _fetch_failed()
                            if redirect_count >= max_redirects:
                                raise _fetch_failed()
                            current_url = urljoin(
                                current_url, location.strip()
                            )
                            redirect_count += 1
                            continue

                        if not 200 <= response.status_code < 300:
                            raise _fetch_failed()

                        media_type, charset = _parse_content_type(
                            response.headers.get("content-type", "")
                        )
                        if media_type not in allowed:
                            raise _unsupported_type()

                        content_length = response.headers.get("content-length")
                        if content_length is not None:
                            try:
                                declared_length = int(content_length)
                            except ValueError:
                                declared_length = None
                            if (
                                declared_length is not None
                                and declared_length > max_bytes
                            ):
                                raise _too_large()

                        chunks: list[bytes] = []
                        total = 0
                        async for chunk in response.aiter_bytes():
                            total += len(chunk)
                            if total > max_bytes:
                                raise _too_large()
                            chunks.append(chunk)

                        return FetchResult(
                            url=current_url,
                            content=b"".join(chunks),
                            content_type=media_type,
                            charset=charset,
                        )
                except _HTTPX_ERRORS as exc:
                    raise _fetch_failed() from exc
    except _HTTPX_ERRORS as exc:
        raise _fetch_failed() from exc
