"""API Gateway security headers and global rate-limiting middleware."""

import logging

from redis.exceptions import RedisError
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.config import get_settings
from app.middleware.error_handler import AppError, error_response
from app.redis_client import get_redis
from app.security.rate_limit import enforce_rate_limit

logger = logging.getLogger(__name__)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach strict HTTP security headers to every response."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
        )
        if request.url.path.startswith("/api/"):
            response.headers.setdefault("Cache-Control", "no-store")
        return response


class GlobalRateLimitMiddleware(BaseHTTPMiddleware):
    """Enforce baseline API Gateway sliding-window rate limits across /api/v1/*."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        settings = get_settings()
        path = request.url.path
        if (
            request.method == "OPTIONS"
            or not path.startswith(settings.api_v1_prefix)
            or path.endswith("/health")
        ):
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        try:
            overrides = getattr(request.app, "dependency_overrides", {})
            redis_factory = overrides.get(get_redis, get_redis)
            redis = await redis_factory()
            rate_status = await enforce_rate_limit(
                redis,
                bucket="api_global",
                identifier=client_ip,
                max_requests=settings.rate_limit_global_requests,
                window_seconds=settings.rate_limit_global_window_seconds,
            )
        except AppError as exc:
            resp = error_response(
                code=exc.code,
                message=exc.message,
                status_code=exc.status_code,
                details=exc.details,
            )
            resp.headers["Retry-After"] = str(settings.rate_limit_global_window_seconds)
            resp.headers["X-RateLimit-Limit"] = str(settings.rate_limit_global_requests)
            resp.headers["X-RateLimit-Remaining"] = "0"
            return resp
        except (RedisError, OSError) as exc:
            logger.warning("Global rate limiter bypassed due to Redis error: %s", type(exc).__name__)
            return await call_next(request)

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(rate_status.limit)
        response.headers["X-RateLimit-Remaining"] = str(rate_status.remaining)
        response.headers["X-RateLimit-Reset"] = str(rate_status.reset_at)
        return response
