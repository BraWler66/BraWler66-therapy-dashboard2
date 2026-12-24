"""Tests use a new, temporary database. The one in .env is never touched."""

import os
import sys
import tempfile
from pathlib import Path

os.environ.update({
    "DATABASE_URL": f"sqlite+aiosqlite:///{Path(tempfile.mkdtemp()).as_posix()}/test.db",
    "JWT_SECRET_KEY": "test-secret-key-that-is-long-enough-for-hs256",
    "ADMIN_ACCESS_CODE": "test-code",
    "LOAD_MISTRAL": "false",
    "RATE_LIMIT_ENABLED": "false",
    "LOCAL_MODELS_DIR": "no-local-models",
    "OPENAI_API_KEY": "",
    "DEEPSEEK_API_KEY": "",
    "ELEVENLABS_API_KEY": "",
    "LOG_FILE": "logs/test.log",
})
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="session")
def client():
    import main

    with TestClient(main.app, raise_server_exceptions=False) as test_client:
        assert main.database_ready()
        yield test_client


@pytest.fixture(scope="session")
def admin(client):
    base = "/dashboard/api/v1/dashboard"
    created = client.post(f"{base}/admin/verify-code", json={"access_code": "test-code"})
    assert created.status_code == 200, created.text
    login = client.post(f"{base}/admin/login", json={
        "username": created.json()["username"], "password": created.json()["password"]
    })
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


@pytest.fixture
def web_user(client, admin):
    base = "/dashboard/api/v1/dashboard"
    user = client.post(f"{base}/admin/users/create", json={"name": "Sara Khan"}, headers=admin)
    assert user.status_code in (200, 201), user.text
    login = client.post(f"{base}/user/login", json={
        "username": user.json()["username"], "password": user.json()["password"]
    })
    return user.json(), {"Authorization": f"Bearer {login.json()['access_token']}"}


@pytest.fixture
def fake_ai(monkeypatch):
    """Stand-ins for the services that need a large GPU or an API key."""
    import main
    from services import elevenlabs_service, mistral_service, whisper_service

    main._spoken.clear()

    heard = {"text": "I feel anxious about my deadlines"}

    async def transcribe(data, filename="", content_type=""):
        return heard["text"]

    async def generate(message, history, **kwargs):
        return "That sounds hard \u2014 I\u2019m here.\nTell me more."

    async def speak(text):
        return b"mp3-bytes"

    monkeypatch.setattr(whisper_service, "transcribe", transcribe)
    monkeypatch.setattr(mistral_service, "generate_response", generate)
    monkeypatch.setattr(elevenlabs_service, "text_to_speech", speak)
    return heard
