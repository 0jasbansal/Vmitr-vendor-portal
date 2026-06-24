import time
from typing import Dict, List
from fastapi import HTTPException, status

_rate_limits: Dict[str, List[float]] = {}


def check_rate_limit(key: str, max_attempts: int = 5, window_seconds: int = 900) -> None:
    now = time.time()
    if key not in _rate_limits:
        _rate_limits[key] = []
    _rate_limits[key] = [
        timestamp for timestamp in _rate_limits[key]
        if now - timestamp < window_seconds
    ]
    if len(_rate_limits[key]) >= max_attempts:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please try again later.",
        )
    _rate_limits[key].append(now)
