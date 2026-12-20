"""Persistent file storage abstraction supporting local disk and S3/R2 object storage."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Protocol

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class StorageError(Exception):
    """Safe storage error message that never exposes credentials or bucket URLs."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class StorageBackend(Protocol):
    def put_bytes(self, key: str, data: bytes, content_type: str | None = None) -> str:
        ...

    def get_bytes(self, key: str) -> bytes:
        ...

    def delete(self, key: str) -> None:
        ...


class LocalStorageBackend:
    """User-scoped local filesystem storage for development."""

    def __init__(self, base_dir: str) -> None:
        self.base_dir = Path(base_dir).resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _resolve_safe_path(self, key: str) -> Path:
        # Handle legacy paths that already include base_dir prefix (e.g., "uploads/resumes/...")
        normalized = Path(key)
        if normalized.is_absolute():
            candidate = normalized.resolve()
        else:
            candidate = (self.base_dir / normalized).resolve()
            if not candidate.exists():
                legacy_candidate = normalized.resolve()
                if str(legacy_candidate).startswith(str(self.base_dir)):
                    candidate = legacy_candidate

        try:
            candidate.relative_to(self.base_dir)
        except ValueError as exc:
            raise StorageError("Invalid storage key path.") from exc
        return candidate

    def put_bytes(self, key: str, data: bytes, content_type: str | None = None) -> str:
        _ = content_type
        target = self._resolve_safe_path(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            target.write_bytes(data)
        except OSError as exc:
            logger.error("Local resume write failed: %s", type(exc).__name__)
            raise StorageError("Failed to store uploaded resume.") from exc
        return key

    def get_bytes(self, key: str) -> bytes:
        target = self._resolve_safe_path(key)
        if not target.exists() or not target.is_file():
            raise StorageError("Stored resume file could not be found.")
        try:
            return target.read_bytes()
        except OSError as exc:
            logger.error("Local resume read failed: %s", type(exc).__name__)
            raise StorageError("Failed to read stored resume.") from exc

    def delete(self, key: str) -> None:
        try:
            target = self._resolve_safe_path(key)
            if target.exists() and target.is_file():
                target.unlink(missing_ok=True)
        except StorageError:
            logger.warning("Skipped deleting out-of-bounds storage key.")
        except OSError as exc:
            logger.error("Local resume delete failed: %s", type(exc).__name__)


class S3StorageBackend:
    """S3-compatible object storage backend (AWS S3, Cloudflare R2, Backblaze B2)."""

    def __init__(
        self,
        *,
        bucket_name: str,
        access_key_id: str,
        secret_access_key: str,
        endpoint_url: str | None = None,
        region: str = "auto",
        use_ssl: bool = True,
        client=None,
    ) -> None:
        if not bucket_name or not access_key_id or not secret_access_key:
            raise StorageError(
                "Object storage is not fully configured. Verify S3_BUCKET_NAME, S3_ACCESS_KEY_ID, and S3_SECRET_ACCESS_KEY."
            )
        self.bucket_name = bucket_name
        if client is not None:
            self._client = client
        else:
            import boto3
            from botocore.config import Config

            self._client = boto3.client(
                "s3",
                endpoint_url=endpoint_url or None,
                aws_access_key_id=access_key_id,
                aws_secret_access_key=secret_access_key,
                region_name=region or "auto",
                use_ssl=use_ssl,
                config=Config(retries={"max_attempts": 2, "mode": "standard"}),
            )

    def put_bytes(self, key: str, data: bytes, content_type: str | None = None) -> str:
        params = {
            "Bucket": self.bucket_name,
            "Key": key,
            "Body": data,
            "ContentType": content_type or "application/octet-stream",
        }
        try:
            self._client.put_object(**params)
        except Exception as exc:
            logger.error("Object storage put_object failed: %s", type(exc).__name__)
            raise StorageError("Failed to upload resume to persistent storage.") from exc
        return key

    def get_bytes(self, key: str) -> bytes:
        try:
            resp = self._client.get_object(Bucket=self.bucket_name, Key=key)
            return resp["Body"].read()
        except Exception as exc:
            logger.error("Object storage get_object failed: %s", type(exc).__name__)
            raise StorageError("Failed to retrieve resume from persistent storage.") from exc

    def delete(self, key: str) -> None:
        try:
            self._client.delete_object(Bucket=self.bucket_name, Key=key)
        except Exception as exc:
            logger.error("Object storage delete_object failed: %s", type(exc).__name__)


def get_storage_backend() -> StorageBackend:
    settings = get_settings()
    backend = (settings.storage_backend or "local").strip().lower()

    if backend == "local":
        return LocalStorageBackend(base_dir=settings.upload_dir)

    if backend == "s3":
        if not settings.s3_bucket_name or not settings.s3_access_key_id or not settings.s3_secret_access_key:
            raise StorageError(
                "S3 storage backend selected but required S3 environment variables are missing."
            )
        return S3StorageBackend(
            bucket_name=settings.s3_bucket_name,
            access_key_id=settings.s3_access_key_id,
            secret_access_key=settings.s3_secret_access_key,
            endpoint_url=settings.s3_endpoint_url or None,
            region=settings.s3_region or "auto",
            use_ssl=settings.s3_use_ssl,
        )

    raise StorageError(f"Unsupported STORAGE_BACKEND configuration: {backend}")
