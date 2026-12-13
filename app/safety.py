"""Safety guards before sharing a public link: rate limit, access code, spending cap."""
from collections import defaultdict
from collections.abc import Callable
from datetime import date, datetime, timezone
import hmac
import time


class RateLimiter:
    """In-memory sliding-window per-IP limiter (requests per 60 seconds)."""

    def __init__(
        self,
        limit_per_minute: int = 30,
        clock: Callable[[], float] = time.monotonic,
    ):
        self.limit_per_minute = limit_per_minute
        self.clock = clock
        self._hits: dict[str, list[float]] = defaultdict(list)

    def allow(self, client_key: str) -> bool:
        if self.limit_per_minute <= 0:
            return True
        now = self.clock()
        cutoff = now - 60.0
        bucket = [t for t in self._hits[client_key] if t > cutoff]
        if len(bucket) >= self.limit_per_minute:
            self._hits[client_key] = bucket
            return False
        bucket.append(now)
        self._hits[client_key] = bucket
        return True


class SpendingCap:
    """Tracks estimated daily Sarvam API spend in INR and stops new calls once reached."""

    def __init__(
        self,
        daily_cap_inr: float = 0.0,
        today_fn: Callable[[], date] = lambda: datetime.now(timezone.utc).date(),
    ):
        self.daily_cap_inr = daily_cap_inr
        self.today_fn = today_fn
        self._day = today_fn()
        self.spent = 0.0

    def _roll_day(self) -> None:
        today = self.today_fn()
        if today != self._day:
            self._day = today
            self.spent = 0.0

    def can_spend(self) -> bool:
        if self.daily_cap_inr <= 0:
            return True
        self._roll_day()
        return self.spent < self.daily_cap_inr

    def record(self, amount_inr: float) -> None:
        self._roll_day()
        self.spent += amount_inr


def valid_access_code(expected: str, provided: str | None) -> bool:
    """True when no access code is configured, or the header matches it."""
    if not expected:
        return True
    if not provided:
        return False
    return hmac.compare_digest(expected, provided)
