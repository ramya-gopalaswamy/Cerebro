"""Tests for the server-side TTS proxy."""
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.main import app
from app.routers import tts as tts_router
from app.services.rate_limit import TtsQuotaGuard


client = TestClient(app)


def setup_function() -> None:
    tts_router.quota_guard = TtsQuotaGuard(
        per_minute=2,
        per_hour=10,
        per_day=20,
        chars_per_hour=1000,
        chars_per_day=2000,
        global_chars_per_day=5000,
    )


def test_tts_rejects_unknown_agent() -> None:
    response = client.post("/api/tts", json={"text": "Hello there", "agent": "FEAR"})
    assert response.status_code == 422


def test_tts_rejects_empty_text() -> None:
    response = client.post("/api/tts", json={"text": "   ", "agent": "JOY"})
    assert response.status_code == 422


def test_tts_rejects_oversized_text() -> None:
    response = client.post("/api/tts", json={"text": "a" * 501, "agent": "LOGIC"})
    assert response.status_code == 422


def test_tts_returns_audio_without_exposing_provider_key() -> None:
    with patch("app.routers.tts.synthesize_speech", new=AsyncMock(return_value=b"ID3fake-mp3")):
        response = client.post("/api/tts", json={"text": "Nice work today.", "agent": "JOY"})

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("audio/mpeg")
    assert response.content == b"ID3fake-mp3"
    assert "xi-api-key" not in response.headers
    assert b"sk_" not in response.content


def test_tts_rate_limit() -> None:
    with patch("app.routers.tts.synthesize_speech", new=AsyncMock(return_value=b"ID3fake-mp3")):
        first = client.post("/api/tts", json={"text": "One", "agent": "LOGIC"})
        second = client.post("/api/tts", json={"text": "Two", "agent": "LOGIC"})
        third = client.post("/api/tts", json={"text": "Three", "agent": "LOGIC"})

    assert first.status_code == 200
    assert second.status_code == 200
    assert third.status_code == 429
    assert third.headers.get("retry-after")
