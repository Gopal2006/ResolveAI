"""Supabase Free Tier S3-compatible object storage provider."""

import asyncio
from functools import partial

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError

from app.config import Settings
from app.storage.base import StorageProvider


class SupabaseS3StorageProvider(StorageProvider):
    """S3-compatible storage adapter targeting Supabase Storage (or AWS S3/MinIO)."""

    def __init__(self, settings: Settings) -> None:
        self.bucket = settings.storage_bucket
        self.client = boto3.client(
            "s3",
            endpoint_url=settings.storage_endpoint,
            aws_access_key_id=settings.storage_access_key_id,
            aws_secret_access_key=settings.storage_secret_access_key,
            region_name=settings.storage_region,
            config=Config(
                signature_version="s3v4",
                s3={"addressing_style": "path"},
            ),
        )

    async def generate_upload_url(
        self, key: str, content_type: str, expires_in: int = 600
    ) -> str:
        fn = partial(
            self.client.generate_presigned_url,
            ClientMethod="put_object",
            Params={
                "Bucket": self.bucket,
                "Key": key,
                "ContentType": content_type,
            },
            ExpiresIn=expires_in,
        )
        return str(await asyncio.to_thread(fn))

    async def generate_download_url(
        self, key: str, expires_in: int = 600, filename: str | None = None
    ) -> str:
        params: dict[str, str] = {"Bucket": self.bucket, "Key": key}
        if filename:
            params["ResponseContentDisposition"] = f'attachment; filename="{filename}"'
        fn = partial(
            self.client.generate_presigned_url,
            ClientMethod="get_object",
            Params=params,
            ExpiresIn=expires_in,
        )
        return str(await asyncio.to_thread(fn))

    async def head_object(self, key: str) -> dict[str, int | str] | None:
        def _head() -> dict[str, int | str] | None:
            try:
                resp = self.client.head_object(Bucket=self.bucket, Key=key)
                return {
                    "size_bytes": int(resp.get("ContentLength", 0)),
                    "content_type": str(resp.get("ContentType", "")),
                }
            except ClientError as exc:
                err_code = exc.response.get("Error", {}).get("Code", "")
                if err_code in {"404", "NoSuchKey", "NotFound"}:
                    return None
                raise

        return await asyncio.to_thread(_head)

    async def get_object(self, key: str) -> bytes:
        def _get() -> bytes:
            resp = self.client.get_object(Bucket=self.bucket, Key=key)
            return bytes(resp["Body"].read())

        return await asyncio.to_thread(_get)

    async def put_object(self, key: str, data: bytes, content_type: str) -> None:
        fn = partial(
            self.client.put_object,
            Bucket=self.bucket,
            Key=key,
            Body=data,
            ContentType=content_type,
        )
        await asyncio.to_thread(fn)

    async def delete_object(self, key: str) -> None:
        fn = partial(self.client.delete_object, Bucket=self.bucket, Key=key)
        await asyncio.to_thread(fn)
