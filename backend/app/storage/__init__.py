"""Storage factory returning Supabase S3 or local storage provider."""

from app.config import get_settings
from app.storage.base import StorageProvider
from app.storage.local import LocalStorageProvider
from app.storage.supabase_s3 import SupabaseS3StorageProvider

_storage_override: StorageProvider | None = None


def set_storage_provider(provider: StorageProvider | None) -> None:
    """Override storage provider (used in tests)."""
    global _storage_override
    _storage_override = provider


def get_storage_provider() -> StorageProvider:
    """Return configured storage provider."""
    if _storage_override is not None:
        return _storage_override
    settings = get_settings()
    if settings.storage_backend == "local" or (
        settings.environment in {"development", "test"} and not settings.has_valid_s3_credentials
    ):
        return LocalStorageProvider(
            settings.local_storage_dir,
            base_url=settings.backend_public_url,
        )
    return SupabaseS3StorageProvider(settings)
