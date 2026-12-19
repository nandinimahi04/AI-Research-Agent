
from collections import defaultdict, deque
from threading import Lock
from time import monotonic
import secrets

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import APIKeyHeader

from agent.agent import run_agent
from config.settings import get_settings


api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False
)

_rate_limit_lock = Lock()
_request_timestamps = defaultdict(deque)


def get_research_agent():
    """Dependency provider for the research agent."""
    return run_agent


def verify_api_key(api_key: str | None = Depends(api_key_header)):
    """Validate the API key using constant-time comparison."""

    settings = get_settings()
    configured_token = settings.api_auth_token

    if configured_token is None or not configured_token.get_secret_value():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="API authentication is not configured."
        )

    if not api_key or not secrets.compare_digest(
        api_key,
        configured_token.get_secret_value()
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key.",
            headers={"WWW-Authenticate": "ApiKey"}
        )

    return True


def enforce_rate_limit(request: Request):
    """Apply a process-local rate limit per client IP."""

    settings = get_settings()
    client_ip = (
        request.client.host
        if request.client
        else "unknown"
    )

    now = monotonic()
    window = settings.api_rate_limit_window
    limit = settings.api_rate_limit_requests

    with _rate_limit_lock:
        timestamps = _request_timestamps[client_ip]

        while timestamps and now - timestamps[0] >= window:
            timestamps.popleft()

        if len(timestamps) >= limit:
            retry_after = max(
                1,
                int(window - (now - timestamps[0]))
            )

            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Research request limit exceeded. Please try again later.",
                headers={"Retry-After": str(retry_after)}
            )

        timestamps.append(now)

    return True
