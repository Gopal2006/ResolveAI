"""ResolveAI FastAPI application factory."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.config import get_settings
from app.database import close_engine
from app.middleware.error_handler import register_exception_handlers
from app.middleware.logging import configure_logging
from app.middleware.request_id import RequestIDMiddleware
from app.redis_client import close_redis
from app.storage import get_storage_provider
from app.storage.local import LocalStorageProvider


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    configure_logging(settings.log_level)
    yield
    await close_redis()
    await close_engine()


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        openapi_url=f"{settings.api_v1_prefix}/openapi.json",
        docs_url=f"{settings.api_v1_prefix}/docs",
        redoc_url=f"{settings.api_v1_prefix}/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-Id"],
    )

    register_exception_handlers(app)
    app.include_router(api_router, prefix=settings.api_v1_prefix)

    @app.get("/health", tags=["health"])
    async def root_health() -> dict[str, str]:
        return {"status": "ok"}

    # Local-storage signed URL dev/test endpoint (never active in production)
    if not settings.is_production:

        @app.put("/api/v1/storage/local/{key:path}", include_in_schema=False)
        async def local_storage_put(key: str, request: Request) -> Response:
            provider = get_storage_provider()
            if not isinstance(provider, LocalStorageProvider):
                return Response(status_code=status.HTTP_404_NOT_FOUND)
            body = await request.body()
            await provider.put_object(
                key, body, request.headers.get("Content-Type", "application/octet-stream")
            )
            return Response(status_code=status.HTTP_200_OK)

        @app.get("/api/v1/storage/local/{key:path}", include_in_schema=False)
        async def local_storage_get(key: str) -> Response:
            provider = get_storage_provider()
            if not isinstance(provider, LocalStorageProvider):
                return Response(status_code=status.HTTP_404_NOT_FOUND)
            if await provider.head_object(key) is None:
                return Response(status_code=status.HTTP_404_NOT_FOUND)
            data = await provider.get_object(key)
            return Response(content=data, media_type="application/octet-stream")

    return app


app = create_app()
