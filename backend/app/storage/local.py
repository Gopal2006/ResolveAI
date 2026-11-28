"""Local filesystem storage provider for automated tests and offline development."""

from pathlib import Path

from app.storage.base import StorageProvider


class LocalStorageProvider(StorageProvider):
    """Stores private objects on local disk; signs local test URLs."""

    def __init__(self, base_dir: str | Path, base_url: str = "http://localhost:8000") -> None:
        self.base_dir = Path(base_dir).resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.base_url = base_url.rstrip("/")

    def _resolve_path(self, key: str) -> Path:
        candidate = (self.base_dir / key.lstrip("/")).resolve()
        if not str(candidate).startswith(str(self.base_dir)):
            raise ValueError("Invalid storage key path traversal attempt")
        return candidate

    async def generate_upload_url(
        self, key: str, content_type: str, expires_in: int = 600
    ) -> str:
        return f"{self.base_url}/api/v1/storage/local/{key}?expires_in={expires_in}"

    async def generate_download_url(
        self, key: str, expires_in: int = 600, filename: str | None = None
    ) -> str:
        return f"{self.base_url}/api/v1/storage/local/{key}?expires_in={expires_in}"

    async def head_object(self, key: str) -> dict[str, int | str] | None:
        path = self._resolve_path(key)
        if not path.is_file():
            return None
        return {"size_bytes": path.stat().st_size, "content_type": "application/octet-stream"}

    async def get_object(self, key: str) -> bytes:
        path = self._resolve_path(key)
        return path.read_bytes()

    async def put_object(self, key: str, data: bytes, content_type: str) -> None:
        path = self._resolve_path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    async def delete_object(self, key: str) -> None:
        path = self._resolve_path(key)
        if path.is_file():
            path.unlink()
