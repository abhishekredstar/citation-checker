"""In-memory limits. Enough for one process; several instances would need shared storage."""

import math
import time
from collections import deque
from collections.abc import Callable
from datetime import UTC, date, datetime


class RateLimiter:
    """Sliding window: at most `limit` hits per key in any `window_s` seconds."""

    def __init__(
        self, limit: int, window_s: float = 60, clock: Callable[[], float] = time.monotonic
    ):
        self._limit = limit
        self._window = window_s
        self._clock = clock
        self._hits: dict[str, deque[float]] = {}
        self._next_sweep = clock() + window_s

    def hit(self, key: str) -> int | None:
        """Record a hit. Return None if allowed, else the seconds to wait."""
        now = self._clock()
        self._sweep(now)
        hits = self._hits.setdefault(key, deque())
        self._expire(hits, now)
        if len(hits) >= self._limit:
            return max(1, math.ceil(hits[0] + self._window - now))
        hits.append(now)
        return None

    def _expire(self, hits: deque[float], now: float) -> None:
        while hits and hits[0] <= now - self._window:
            hits.popleft()

    def _sweep(self, now: float) -> None:
        """Forget idle keys once per window, so memory does not grow with every new visitor."""
        if now < self._next_sweep:
            return
        self._next_sweep = now + self._window
        for key in list(self._hits):
            self._expire(self._hits[key], now)
            if not self._hits[key]:
                del self._hits[key]


class DailyCap:
    """Global cap per UTC day. Protects the quota when many different IPs visit."""

    def __init__(self, limit: int, today: Callable[[], date] = lambda: datetime.now(UTC).date()):
        self._limit = limit
        self._today = today
        self._day = today()
        self._used = 0

    def try_acquire(self) -> bool:
        today = self._today()
        if today != self._day:
            self._day, self._used = today, 0
        if self._used >= self._limit:
            return False
        self._used += 1
        return True
