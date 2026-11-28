"""Focused tests for magic-byte file validation, Supabase S3 adapter, local storage, and upload limits."""

import io
import zipfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError
from httpx import AsyncClient
from PIL import Image

from app.config import Settings
from app.document_processing.validator import FileValidationError, inspect_file_bytes
from app.storage.local import LocalStorageProvider
from app.storage.supabase_s3 import SupabaseS3StorageProvider
from tests.conftest import register_and_login


def _make_png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (20, 20), color=(255, 255, 255)).save(buf, format="PNG")
    return buf.getvalue()


def _make_jpeg_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (20, 20), color=(200, 100, 50)).save(buf, format="JPEG")
    return buf.getvalue()


def _make_zip_bytes(entries: dict[str, bytes], compress_type: int = zipfile.ZIP_STORED) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=compress_type) as zf:
        for name, content in entries.items():
            zf.writestr(name, content)
    return buf.getvalue()


def test_file_signature_validation_supported_and_dangerous_inputs() -> None:
    max_sz = 5 * 1024 * 1024

    # Valid PNG & JPEG
    png_res = inspect_file_bytes(_make_png_bytes(), declared_media_type="image/png", max_size_bytes=max_sz)
    assert png_res.detected_media_type == "image/png"
    jpg_res = inspect_file_bytes(_make_jpeg_bytes(), declared_media_type="image/jpeg", max_size_bytes=max_sz)
    assert jpg_res.detected_media_type == "image/jpeg"

    # Empty & oversized
    with pytest.raises(FileValidationError, match="empty") as e_empty:
        inspect_file_bytes(b"", declared_media_type="text/plain", max_size_bytes=max_sz)
    assert e_empty.value.code == "EMPTY_FILE"

    with pytest.raises(FileValidationError) as e_big:
        inspect_file_bytes(b"a" * 100, declared_media_type="text/plain", max_size_bytes=50)
    assert e_big.value.code == "FILE_TOO_LARGE"

    # Dangerous executable signatures
    for sig in (b"MZ\x90\x00", b"\x7fELF", b"#!/bin/sh", b"\xca\xfe\xba\xbe"):
        with pytest.raises(FileValidationError) as exc:
            inspect_file_bytes(sig + b"payload", declared_media_type="application/pdf", max_size_bytes=max_sz)
        assert exc.value.code == "DISALLOWED_EXECUTABLE"

    # Macro-enabled DOCX (.docm) rejected
    macro_zip = _make_zip_bytes({"word/document.xml": b"<doc/>", "word/vbaProject.bin": b"macro"})
    with pytest.raises(FileValidationError) as e_macro:
        inspect_file_bytes(
            macro_zip,
            declared_media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            max_size_bytes=max_sz,
        )
    assert e_macro.value.code == "MACROS_NOT_ALLOWED"

    # Plain ZIP without word/document.xml rejected
    plain_zip = _make_zip_bytes({"readme.txt": b"hello"})
    with pytest.raises(FileValidationError) as e_zip:
        inspect_file_bytes(
            plain_zip,
            declared_media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            max_size_bytes=max_sz,
        )
    assert e_zip.value.code == "UNSUPPORTED_MEDIA_TYPE"

    # Compressed archive bomb (>100MB uncompressed) rejected
    bomb_zip = _make_zip_bytes(
        {"word/document.xml": b"A" * (101 * 1024 * 1024)},
        compress_type=zipfile.ZIP_DEFLATED,
    )
    with pytest.raises(FileValidationError) as e_bomb:
        inspect_file_bytes(
            bomb_zip,
            declared_media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            max_size_bytes=max_sz,
        )
    assert e_bomb.value.code == "ARCHIVE_BOMB_DETECTED"

    # Corrupt JPEG & corrupt PNG rejected
    with pytest.raises(FileValidationError) as e_jpg:
        inspect_file_bytes(b"\xff\xd8\xff\xe0corrupt", declared_media_type="image/jpeg", max_size_bytes=max_sz)
    assert e_jpg.value.code == "CORRUPT_IMAGE"

    with pytest.raises(FileValidationError) as e_png:
        inspect_file_bytes(b"\x89PNG\r\n\x1a\ncorrupt", declared_media_type="image/png", max_size_bytes=max_sz)
    assert e_png.value.code == "CORRUPT_IMAGE"

    # MIME spoofing: PNG bytes claiming application/pdf
    with pytest.raises(FileValidationError) as e_spoof:
        inspect_file_bytes(_make_png_bytes(), declared_media_type="application/pdf", max_size_bytes=max_sz)
    assert e_spoof.value.code == "MEDIA_TYPE_MISMATCH"

    # Binary null bytes disguised as text/plain
    with pytest.raises(FileValidationError) as e_bin_txt:
        inspect_file_bytes(b"hello\x00world", declared_media_type="text/plain", max_size_bytes=max_sz)
    assert e_bin_txt.value.code == "UNSUPPORTED_MEDIA_TYPE"


@pytest.mark.asyncio
async def test_local_storage_blocks_path_traversal(tmp_path: Path) -> None:
    storage = LocalStorageProvider(tmp_path / "private")
    with pytest.raises(ValueError, match="traversal"):
        await storage.put_object("../outside.txt", b"hack", "text/plain")
    with pytest.raises(ValueError, match="traversal"):
        await storage.head_object("../../etc/passwd")


@pytest.mark.asyncio
async def test_supabase_s3_storage_provider_operations() -> None:
    settings = Settings(
        storage_backend="s3",
        storage_bucket="resolveai-evidence",
        storage_endpoint="https://example.supabase.co/storage/v1/s3",
        storage_access_key_id="test-key",
        storage_secret_access_key="test-secret",
        storage_region="ap-south-1",
    )
    mock_client = MagicMock()
    mock_client.generate_presigned_url.return_value = "https://signed.example.com/put"
    mock_client.head_object.return_value = {"ContentLength": 123, "ContentType": "application/pdf"}
    body_mock = MagicMock()
    body_mock.read.return_value = b"%PDF-1.4..."
    mock_client.get_object.return_value = {"Body": body_mock}

    with patch("app.storage.supabase_s3.boto3.client", return_value=mock_client) as boto_factory:
        provider = SupabaseS3StorageProvider(settings)
        _, kwargs = boto_factory.call_args
        assert kwargs["endpoint_url"] == "https://example.supabase.co/storage/v1/s3"
        assert kwargs["config"].s3 == {"addressing_style": "path"}
        assert kwargs["config"].signature_version == "s3v4"

        put_url = await provider.generate_upload_url("cases/1/a.pdf", "application/pdf", expires_in=300)
        assert put_url == "https://signed.example.com/put"

        dl_url = await provider.generate_download_url("exports/1/e.json", filename="pack.json")
        assert dl_url == "https://signed.example.com/put"

        meta = await provider.head_object("cases/1/a.pdf")
        assert meta == {"size_bytes": 123, "content_type": "application/pdf"}

        data = await provider.get_object("cases/1/a.pdf")
        assert data == b"%PDF-1.4..."

        await provider.put_object("exports/1/e.json", b"{}", "application/json")
        mock_client.put_object.assert_called_once()

        await provider.delete_object("cases/1/a.pdf")
        mock_client.delete_object.assert_called_once_with(
            Bucket="resolveai-evidence", Key="cases/1/a.pdf"
        )

        # 404 from S3 returns None cleanly
        mock_client.head_object.side_effect = ClientError(
            {"Error": {"Code": "404"}}, "HeadObject"
        )
        assert await provider.head_object("missing.pdf") is None


@pytest.mark.asyncio
async def test_upload_complete_missing_object_and_case_document_limit(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, token = await register_and_login(client)
    headers = {"Authorization": f"Bearer {token}"}
    case_id = (
        await client.post(
            "/api/v1/cases",
            headers=headers,
            json={
                "title": "Upload error handling case",
                "category": "electronics",
                "product_or_service": "Tablet",
                "issue_summary": "Touch screen stopped responding after two weeks.",
                "requested_outcome": "repair_or_replacement",
            },
        )
    ).json()["id"]

    # Completing upload when object wasn't PUT to storage returns 400 UPLOAD_NOT_FOUND
    intent = (
        await client.post(
            f"/api/v1/cases/{case_id}/documents/upload-intents",
            headers=headers,
            json={"filename": "missing.pdf", "content_type": "application/pdf", "size_bytes": 200},
        )
    ).json()
    comp = await client.post(
        f"/api/v1/cases/{case_id}/documents/{intent['document_id']}/complete",
        headers=headers,
    )
    assert comp.status_code == 400
    assert comp.json()["error"]["code"] == "UPLOAD_NOT_FOUND"

    # Enforce max_documents_per_case
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "max_documents_per_case", 1)
    over_limit = await client.post(
        f"/api/v1/cases/{case_id}/documents/upload-intents",
        headers=headers,
        json={"filename": "second.pdf", "content_type": "application/pdf", "size_bytes": 200},
    )
    assert over_limit.status_code == 400
    assert over_limit.json()["error"]["code"] == "DOCUMENT_LIMIT_REACHED"
    monkeypatch.undo()
