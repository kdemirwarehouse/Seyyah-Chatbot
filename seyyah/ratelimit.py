"""Bellek içi hız sınırı ve günlük LLM kotası (tek süreçli dağıtım için)."""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from datetime import date
from typing import Callable, Optional


class RateLimiter:
    """Anahtar (ör. IP) başına kayan pencere. `allow()` False ise `retry_after()` saniyesi beklenir."""

    def __init__(self, limit: int, window: float = 60.0, clock: Callable[[], float] = time.monotonic) -> None:
        self.limit, self.window, self._clock = limit, window, clock
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _prune(self, q: deque[float], now: float) -> None:
        while q and now - q[0] >= self.window:
            q.popleft()

    def allow(self, key: str) -> bool:
        now = self._clock()
        with self._lock:
            q = self._hits[key]
            self._prune(q, now)
            if len(q) >= self.limit:
                return False
            q.append(now)
            return True

    def retry_after(self, key: str) -> int:
        now = self._clock()
        with self._lock:
            q = self._hits[key]
            self._prune(q, now)
            if len(q) < self.limit or not q:
                return 0
            return max(1, int(self.window - (now - q[0])) + 1)


class DailyCap:
    """Günlük toplam LLM isteği sınırı (maliyet koruması). Gün değişince sıfırlanır."""

    def __init__(self, cap: int, today: Callable[[], date] = date.today) -> None:
        self.cap, self._today = cap, today
        self._day: Optional[date] = None
        self._used = 0
        self._lock = threading.Lock()

    def try_consume(self) -> bool:
        with self._lock:
            today = self._today()
            if today != self._day:
                self._day, self._used = today, 0
            if self._used >= self.cap:
                return False
            self._used += 1
            return True

    @property
    def used(self) -> int:
        return self._used
