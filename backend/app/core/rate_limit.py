from collections import defaultdict, deque
import threading
import time
import uuid
from fastapi import Depends, HTTPException, status

from app.core.config import settings
from app.dependencies.auth import get_current_user
from app.models.user import User


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter keyed by user ID."""

    def __init__(self) -> None:
        self._hits: dict[uuid.UUID, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, user_id: uuid.UUID, max_requests: int, window_seconds: int) -> None:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            timestamps = self._hits[user_id]
            while timestamps and timestamps[0] <= cutoff:
                timestamps.popleft()
            if len(timestamps) >= max_requests:
                retry_after = max(1, int(timestamps[0] + window_seconds - now))
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"AI rate limit exceeded. Try again in {retry_after} seconds.",
                    headers={"Retry-After": str(retry_after)},
                )
            timestamps.append(now)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


ai_rate_limiter = SlidingWindowRateLimiter()


def enforce_ai_rate_limit(current_user: User = Depends(get_current_user)) -> None:
    ai_rate_limiter.check(
        user_id=current_user.id,
        max_requests=settings.AI_RATE_LIMIT_REQUESTS,
        window_seconds=settings.AI_RATE_LIMIT_WINDOW_SECONDS,
    )
