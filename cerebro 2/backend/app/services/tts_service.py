"""ElevenLabs text-to-speech client. The API key stays on the server."""
from __future__ import annotations

import os
from typing import Dict, Literal

import httpx
from dotenv import load_dotenv

load_dotenv()

AgentName = Literal["JOY", "ANGER", "ANXIETY", "LOGIC", "SADNESS"]

CHARACTER_VOICES: Dict[str, Dict[str, float | str]] = {
    "JOY": {"voice_id": "EXAVITQu4vr4xnSDxMaL", "stability": 0.2, "similarity_boost": 0.7},
    "ANGER": {"voice_id": "TxGEqnHWrfWFTfGW9XjX", "stability": 0.8, "similarity_boost": 0.5},
    "ANXIETY": {"voice_id": "MF3mGyEYCl7XYWbV9V6O", "stability": 0.3, "similarity_boost": 0.6},
    "LOGIC": {"voice_id": "pNInz6obpgDQGcFmaJgB", "stability": 0.9, "similarity_boost": 0.9},
    "SADNESS": {"voice_id": "21m00Tcm4TlvDq8ikWAM", "stability": 0.4, "similarity_boost": 0.7},
}

ELEVENLABS_TTS_URL = "https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
MAX_TTS_CHARS = 500


class TtsServiceError(Exception):
    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.status_code = status_code


def get_elevenlabs_api_key() -> str:
    return (os.getenv("ELEVENLABS_API_KEY") or "").strip()


async def synthesize_speech(text: str, agent: str) -> bytes:
    api_key = get_elevenlabs_api_key()
    if not api_key:
        raise TtsServiceError("Text-to-speech is not configured.", status_code=503)

    voice = CHARACTER_VOICES.get(agent)
    if not voice:
        raise TtsServiceError("Unknown voice agent.", status_code=400)

    url = ELEVENLABS_TTS_URL.format(voice_id=voice["voice_id"])
    headers = {
        "xi-api-key": api_key,
        "Content-Type": "application/json",
        "Accept": "audio/mpeg",
    }
    payload = {
        "text": text,
        "voice_settings": {
            "stability": voice["stability"],
            "similarity_boost": voice["similarity_boost"],
        },
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, headers=headers, json=payload)
    except httpx.HTTPError as exc:
        raise TtsServiceError("Text-to-speech provider is unavailable.") from exc

    if response.status_code == 401:
        raise TtsServiceError("Text-to-speech provider rejected the server credential.", status_code=502)
    if response.status_code == 429:
        raise TtsServiceError("Text-to-speech provider quota was exceeded.", status_code=429)
    if response.status_code >= 400:
        raise TtsServiceError("Text-to-speech provider request failed.", status_code=502)

    audio = response.content
    if not audio:
        raise TtsServiceError("Text-to-speech provider returned empty audio.")
    return audio
