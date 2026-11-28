"""Object storage provider interface."""

from abc import ABC, abstractmethod


class StorageProvider(ABC):
    """Abstract private object storage interface."""

    @abstractmethod
    async def generate_upload_url(
        self, key: str, content_type: str, expires_in: int = 600
    ) -> str:
        """Generate a short-lived signed PUT URL for direct upload."""

    @abstractmethod
    async def generate_download_url(
        self, key: str, expires_in: int = 600, filename: str | None = None
    ) -> str:
        """Generate a short-lived signed GET URL."""

    @abstractmethod
    async def head_object(self, key: str) -> dict[str, int | str] | None:
        """Return object metadata (size_bytes, content_type) or None if missing."""

    @abstractmethod
    async def get_object(self, key: str) -> bytes:
        """Download object bytes from private storage."""

    @abstractmethod
    async def put_object(self, key: str, data: bytes, content_type: str) -> None:
        """Upload object bytes directly from backend (e.g., generated exports)."""

    @abstractmethod
    async def delete_object(self, key: str) -> None:
        """Delete an object from private storage."""
