"""In-memory request and character quotas for the TTS proxy."""
from __future__ import annotations

import time
from collections import defaultdict, deque
from dataclasses import dataclass
from threading import Lock
from typing import Deque, Dict, Tuple


@dataclass(frozen=True)
class QuotaDecision:
    allowed: bool
    retry_after: int = 0
    reason: str = ""


class SlidingWindowLimiter:
    """Track per-key request counts and character usage over sliding windows."""

    def __init__(self) -> None:
        self._events: Dict[str, Deque[Tuple[float, int]]] = defaultdict(deque)
        self._lock = Lock()

    def _prune(self, key: str, now: float, window_seconds: int) -> Deque[Tuple[float, int]]:
        events = self._events[key]
        cutoff = now - window_seconds
        while events and events[0][0] <= cutoff:
            events.popleft()
        return events

    def check_and_add(
        self,
        key: str,
        *,
        chars: int,
        max_requests: int,
        max_chars: int,
        window_seconds: int,
    ) -> QuotaDecision:
        now = time.time()
        with self._lock:
            events = self._prune(key, now, window_seconds)
            request_count = len(events)
            char_count = sum(item[1] for item in events)

            if request_count >= max_requests:
                retry_after = max(1, int(window_seconds - (now - events[0][0])) + 1)
                return QuotaDecision(False, retry_after, "request rate limit exceeded")

            if max_chars >= 0 and char_count + chars > max_chars:
                retry_after = max(1, int(window_seconds - (now - events[0][0])) + 1) if events else window_seconds
                return QuotaDecision(False, retry_after, "character quota exceeded")

            events.append((now, chars))
            return QuotaDecision(True)

    def peek(
        self,
        key: str,
        *,
        chars: int,
        max_requests: int,
        max_chars: int,
        window_seconds: int,
    ) -> QuotaDecision:
        now = time.time()
        with self._lock:
            events = self._prune(key, now, window_seconds)
            if len(events) >= max_requests:
                retry_after = max(1, int(window_seconds - (now - events[0][0])) + 1)
                return QuotaDecision(False, retry_after, "request rate limit exceeded")
            if max_chars >= 0 and sum(item[1] for item in events) + chars > max_chars:
                retry_after = max(1, int(window_seconds - (now - events[0][0])) + 1) if events else window_seconds
                return QuotaDecision(False, retry_after, "character quota exceeded")
        return QuotaDecision(True)


class TtsQuotaGuard:
    """Apply per-client and global TTS quotas."""

    def __init__(
        self,
        *,
        per_minute: int = 10,
        per_hour: int = 40,
        per_day: int = 120,
        chars_per_hour: int = 4000,
        chars_per_day: int = 12000,
        global_chars_per_day: int = 50000,
    ) -> None:
        self.per_minute = per_minute
        self.per_hour = per_hour
        self.per_day = per_day
        self.chars_per_hour = chars_per_hour
        self.chars_per_day = chars_per_day
        self.global_chars_per_day = global_chars_per_day
        self._limiter = SlidingWindowLimiter()

    def allow(self, client_id: str, chars: int) -> QuotaDecision:
        windows = (
            (f"m:{client_id}", self.per_minute, -1, 60),
            (f"h:{client_id}", self.per_hour, self.chars_per_hour, 3600),
            (f"d:{client_id}", self.per_day, self.chars_per_day, 86400),
            ("global:d", 10_000, self.global_chars_per_day, 86400),
        )
        # Check every window first so a later rejection does not consume earlier quotas.
        pending = []
        for key, max_requests, max_chars, window in windows:
            decision = self._limiter.peek(
                key,
                chars=chars,
                max_requests=max_requests,
                max_chars=max_chars,
                window_seconds=window,
            )
            if not decision.allowed:
                return decision
            pending.append((key, chars, max_requests, max_chars, window))

        for key, item_chars, max_requests, max_chars, window in pending:
            decision = self._limiter.check_and_add(
                key,
                chars=item_chars,
                max_requests=max_requests,
                max_chars=max_chars,
                window_seconds=window,
            )
            if not decision.allowed:
                return decision
        return QuotaDecision(True)
