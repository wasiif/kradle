import asyncio
from pathlib import Path
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.dependencies import acquire_parse_slot
from app.main import create_app

ENGINE_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = ENGINE_DIR.parents[1]
TEST_KEY = "test-engine-key"


async def test_acquire_parse_slot_limits_concurrent_jobs_to_four():
    semaphore = asyncio.Semaphore(4)
    request = SimpleNamespace(
        app=SimpleNamespace(
            state=SimpleNamespace(parse_semaphore=semaphore)
        )
    )
    active = 0
    max_active = 0
    completed: list[int] = []

    async def worker(index: int) -> None:
        nonlocal active, max_active
        async for _ in acquire_parse_slot(request):
            active += 1
            max_active = max(max_active, active)
            await asyncio.sleep(0.02)
            completed.append(index)
            active -= 1

    await asyncio.wait_for(
        asyncio.gather(*(worker(index) for index in range(6))),
        timeout=5,
    )

    assert max_active == 4
    assert sorted(completed) == list(range(6))
    assert semaphore._value == 4


def test_create_app_initializes_parse_semaphore_at_four():
    application = create_app()

    semaphore = application.state.parse_semaphore
    assert isinstance(semaphore, asyncio.Semaphore)
    assert semaphore._value == 4


def test_dockerfile_has_required_runtime_and_hardening():
    content = (ENGINE_DIR / "Dockerfile").read_text(encoding="utf-8")
    lines = [line.strip() for line in content.splitlines() if line.strip()]

    assert "FROM python:3.12-slim" in content
    assert any(
        line.upper().startswith("USER ")
        and line.split(None, 1)[1].strip().lower() not in {"root", "0"}
        for line in lines
    )
    assert any(line.upper().startswith("HEALTHCHECK") for line in lines)
    assert "EXPOSE 8000" in content.upper()
    assert "uvicorn app.main:app" in content
    assert "ENGINE_PORT" in content
    assert "urllib.request.urlopen('http://127.0.0.1:8000/health'" in content


def test_dockerignore_excludes_local_and_test_artifacts():
    content = (ENGINE_DIR / ".dockerignore").read_text(encoding="utf-8")
    entries = {
        line.strip()
        for line in content.splitlines()
        if line.strip() and not line.strip().startswith("#")
    }

    assert {
        "venv",
        ".venv",
        "__pycache__",
        "*.pyc",
        ".pytest_cache",
        "tests",
    }.issubset(entries)


def test_env_examples_document_engine_api_key():
    engine_env = (ENGINE_DIR / ".env.example").read_text(encoding="utf-8")
    assert "ENGINE_API_KEY=replace-with-32-byte-random-secret" in engine_env
    assert "ENGINE_PORT=8000" in engine_env

    root_env = (REPO_ROOT / ".env.example").read_text(encoding="utf-8")
    assert "ENGINE_API_KEY=replace-with-32-byte-random-secret" in root_env


def test_protected_routes_require_auth_while_health_is_public(monkeypatch):
    monkeypatch.setenv("ENGINE_API_KEY", TEST_KEY)
    application = create_app()
    client = TestClient(application)

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok", "version": "1.0.0"}

    requests = [
        ("/process/text", {"text": "Hello world."}),
        ("/process/url", {"url": "https://example.com/article"}),
        (
            "/process/file",
            {
                "url": "https://example.com/file.pdf",
                "filename": "file.pdf",
            },
        ),
    ]
    for path, payload in requests:
        response = client.post(path, json=payload)
        assert response.status_code == 401
        body = response.json()
        assert set(body) == {"error"}
        assert body["error"]["code"] == "UNAUTHORIZED"
        assert body["error"]["message"].strip()

    assert application.state.parse_semaphore._value == 4

    authorized = client.post(
        "/process/text",
        json={"text": "Hello world."},
        headers={"Authorization": f"Bearer {TEST_KEY}"},
    )
    assert authorized.status_code == 200
    assert application.state.parse_semaphore._value == 4
