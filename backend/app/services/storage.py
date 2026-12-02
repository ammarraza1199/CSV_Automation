"""
Object storage service — abstraction over local filesystem and S3/MinIO.
"""
from __future__ import annotations

import os
import uuid
from abc import ABC, abstractmethod
from pathlib import Path

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class StorageBackend(ABC):
    @abstractmethod
    async def upload(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        """Upload data and return the storage key."""

    @abstractmethod
    async def download(self, key: str) -> bytes:
        """Download and return file bytes."""

    @abstractmethod
    async def delete(self, key: str) -> None:
        """Delete a file."""

    @abstractmethod
    async def get_download_url(self, key: str, expires_in: int = 3600) -> str:
        """Return a pre-signed or direct URL."""


class LocalStorageBackend(StorageBackend):
    def __init__(self, base_path: str):
        self.base = Path(base_path)
        self.base.mkdir(parents=True, exist_ok=True)

    def _full_path(self, key: str) -> Path:
        """Resolve key to a canonical absolute path strictly inside the storage root.

        Raises ValueError on path traversal attempts (../, absolute paths,
        encoded traversals, symlink escapes).
        """
        # Resolve the base to its real canonical path
        base = self.base.resolve()
        # Resolve the joined path — handles ../, encoded chars, symlinks
        target = (base / key).resolve()
        # Enforce containment: target must be inside base
        try:
            target.relative_to(base)
        except ValueError:
            raise ValueError(
                f"Security violation: storage key {key!r} resolves outside the "
                "storage root. Path traversal rejected."
            )
        return target

    async def upload(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        path = self._full_path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        logger.debug("Local storage upload", key=key, size=len(data))
        return key

    async def download(self, key: str) -> bytes:
        path = self._full_path(key)
        if not path.exists():
            raise FileNotFoundError(f"Storage key not found: {key}")
        return path.read_bytes()

    async def delete(self, key: str) -> None:
        path = self._full_path(key)
        if path.exists():
            path.unlink()

    async def get_download_url(self, key: str, expires_in: int = 3600) -> str:
        # For local storage, return an API proxy URL
        return f"/api/v1/documents/download/{key}"


class S3StorageBackend(StorageBackend):
    def __init__(self):
        import boto3
        from botocore.config import Config
        self._s3 = boto3.client(
            "s3",
            endpoint_url=settings.S3_ENDPOINT_URL or None,
            aws_access_key_id=settings.S3_ACCESS_KEY_ID,
            aws_secret_access_key=settings.S3_SECRET_ACCESS_KEY,
            region_name=settings.S3_REGION,
            config=Config(signature_version="s3v4"),
        )
        self._bucket = settings.S3_BUCKET_NAME
        self._ensure_bucket()

    def _ensure_bucket(self) -> None:
        try:
            self._s3.head_bucket(Bucket=self._bucket)
        except Exception:
            try:
                self._s3.create_bucket(Bucket=self._bucket)
                logger.info("Created S3 bucket", bucket=self._bucket)
            except Exception as e:
                logger.warning("Could not create bucket", error=str(e))

    async def upload(self, key: str, data: bytes, content_type: str = "application/octet-stream") -> str:
        import asyncio
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(
            None,
            lambda: self._s3.put_object(
                Bucket=self._bucket,
                Key=key,
                Body=data,
                ContentType=content_type,
            ),
        )
        return key

    async def download(self, key: str) -> bytes:
        import asyncio
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: self._s3.get_object(Bucket=self._bucket, Key=key),
        )
        return response["Body"].read()

    async def delete(self, key: str) -> None:
        import asyncio
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(
            None,
            lambda: self._s3.delete_object(Bucket=self._bucket, Key=key),
        )

    async def get_download_url(self, key: str, expires_in: int = 3600) -> str:
        import asyncio
        loop = asyncio.get_event_loop()
        url = await loop.run_in_executor(
            None,
            lambda: self._s3.generate_presigned_url(
                "get_object",
                Params={"Bucket": self._bucket, "Key": key},
                ExpiresIn=expires_in,
            ),
        )
        return url


def generate_storage_key(project_id: str, filename: str, prefix: str = "documents") -> str:
    """Generate a unique, non-guessable storage key."""
    unique_id = str(uuid.uuid4())
    ext = Path(filename).suffix.lower()
    return f"{prefix}/{project_id}/{unique_id}{ext}"


_storage_backend: StorageBackend | None = None


def get_storage() -> StorageBackend:
    global _storage_backend
    if _storage_backend is None:
        if settings.STORAGE_BACKEND == "s3":
            _storage_backend = S3StorageBackend()
        else:
            _storage_backend = LocalStorageBackend(settings.LOCAL_STORAGE_PATH)
    return _storage_backend
