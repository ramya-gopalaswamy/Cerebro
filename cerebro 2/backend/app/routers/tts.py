"""Server-side text-to-speech proxy with validation and quotas."""
from __future__ import annotations

import os
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response
from pydantic import BaseModel, Field, field_validator

from app.services.rate_limit import TtsQuotaGuard
from app.services.tts_service import MAX_TTS_CHARS, TtsServiceError, synthesize_speech

router = APIRouter()

AgentName = Literal["JOY", "ANGER", "ANXIETY", "LOGIC", "SADNESS"]

quota_guard = TtsQuotaGuard(
    per_minute=int(os.getenv("TTS_RATE_PER_MINUTE", "10")),
    per_hour=int(os.getenv("TTS_RATE_PER_HOUR", "40")),
    per_day=int(os.getenv("TTS_RATE_PER_DAY", "120")),
    chars_per_hour=int(os.getenv("TTS_CHARS_PER_HOUR", "4000")),
    chars_per_day=int(os.getenv("TTS_CHARS_PER_DAY", "12000")),
    global_chars_per_day=int(os.getenv("TTS_GLOBAL_CHARS_PER_DAY", "50000")),
)


class TtsRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=MAX_TTS_CHARS)
    agent: AgentName

    @field_validator("text")
    @classmethod
    def normalize_text(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if not cleaned:
            raise ValueError("text is required")
        if len(cleaned) > MAX_TTS_CHARS:
            raise ValueError(f"text must be at most {MAX_TTS_CHARS} characters")
        return cleaned


def client_id_for(request: Request) -> str:
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


@router.post("/tts")
async def text_to_speech(payload: TtsRequest, request: Request) -> Response:
    decision = quota_guard.allow(client_id_for(request), len(payload.text))
    if not decision.allowed:
        raise HTTPException(
            status_code=429,
            detail=decision.reason,
            headers={"Retry-After": str(decision.retry_after)},
        )

    try:
        audio = await synthesize_speech(payload.text, payload.agent)
    except TtsServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc

    return Response(content=audio, media_type="audio/mpeg")
