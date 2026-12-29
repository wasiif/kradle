from collections.abc import AsyncIterator

from fastapi import Request


async def acquire_parse_slot(request: Request) -> AsyncIterator[None]:
    async with request.app.state.parse_semaphore:
        yield
