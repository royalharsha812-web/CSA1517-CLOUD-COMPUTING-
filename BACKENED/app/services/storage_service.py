"""Storage provider abstraction supporting local filesystem and Google Cloud Storage."""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional
import uuid

from app.core.config import Settings, get_settings
from app.core.exceptions import StorageError
from app.core.logging import get_logger
from app.utils.validators import ensure_within_directory, sanitize_filename

logger = get_logger(__name__)


class StorageService(ABC):
    """Abstract storage interface for datasets, exports, and model artifacts."""

    provider_name: str = "abstract"

    @abstractmethod
    def save_bytes(self, category: str, filename: str, content: bytes) -> str:
        """Persist bytes under a logical category (raw, processed, exports, models) and return object path."""

    @abstractmethod
    def read_bytes(self, object_path: str) -> bytes:
        """Read bytes from an existing storage path."""

    @abstractmethod
    def delete_object(self, object_path: str) -> None:
        """Delete an object if it exists."""

    @abstractmethod
    def exists(self, object_path: str) -> bool:
        """Return whether an object exists."""

    @abstractmethod
    def local_filesystem_path(self, object_path: str) -> Optional[Path]:
        """Return local filesystem path if stored locally, else None."""


class LocalStorageService(StorageService):
    """Local disk storage for development mode (never masquerades as GCS)."""

    provider_name = "local"

    def __init__(self, upload_root: Path, model_root: Path) -> None:
        self.upload_root = upload_root.resolve()
        self.model_root = model_root.resolve()
        for sub in ("raw", "processed", "exports"):
            (self.upload_root / sub).mkdir(parents=True, exist_ok=True)
        self.model_root.mkdir(parents=True, exist_ok=True)

    def _category_root(self, category: str) -> Path:
        if category == "models":
            return self.model_root
        if category in ("raw", "processed", "exports"):
            return self.upload_root / category
        raise StorageError(f"Unsupported storage category: {category}")

    def _resolve_existing_path(self, object_path: str) -> Path:
        p = Path(object_path)
        if not p.is_absolute():
            # Support relative keys like "raw/abc.csv" or "models/model.joblib"
            if object_path.startswith("models/"):
                p = self.model_root / object_path.removeprefix("models/")
            else:
                p = self.upload_root / object_path
        resolved = p.resolve()
        # Ensure inside either upload_root or model_root
        try:
            return ensure_within_directory(self.upload_root, resolved)
        except Exception:
            return ensure_within_directory(self.model_root, resolved)

    def save_bytes(self, category: str, filename: str, content: bytes) -> str:
        root = self._category_root(category)
        safe_name = sanitize_filename(filename) if filename.endswith(".csv") else Path(filename).name
        unique_name = f"{uuid.uuid4().hex[:12]}_{safe_name}"
        target = ensure_within_directory(root, root / unique_name)
        target.write_bytes(content)
        return f"{category}/{unique_name}"

    def read_bytes(self, object_path: str) -> bytes:
        target = self._resolve_existing_path(object_path)
        if not target.exists():
            raise StorageError(f"Stored file not found: {object_path}")
        return target.read_bytes()

    def delete_object(self, object_path: str) -> None:
        try:
            target = self._resolve_existing_path(object_path)
            if target.exists():
                target.unlink()
        except Exception as exc:
            logger.warning(f"Failed deleting local object {object_path}: {exc}")

    def exists(self, object_path: str) -> bool:
        try:
            return self._resolve_existing_path(object_path).exists()
        except Exception:
            return False

    def local_filesystem_path(self, object_path: str) -> Optional[Path]:
        return self._resolve_existing_path(object_path)


class GCSStorageService(StorageService):
    """Google Cloud Storage adapter using official google-cloud-storage SDK."""

    provider_name = "gcs"

    def __init__(self, project_id: str, bucket_name: str, cache_dir: Path) -> None:
        if not bucket_name:
            raise StorageError("GCS_BUCKET_NAME must be configured when STORAGE_PROVIDER=gcs.")
        try:
            from google.cloud import storage
        except ImportError as exc:
            raise StorageError("google-cloud-storage is required for GCS storage mode.") from exc

        self.bucket_name = bucket_name
        self.cache_dir = cache_dir.resolve()
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.client = storage.Client(project=project_id or None)
        self.bucket = self.client.bucket(bucket_name)

    def save_bytes(self, category: str, filename: str, content: bytes) -> str:
        if category not in ("raw", "processed", "exports", "models"):
            raise StorageError(f"Unsupported storage category: {category}")
        safe_name = sanitize_filename(filename) if filename.endswith(".csv") else Path(filename).name
        object_key = f"clientpulse/{category}/{uuid.uuid4().hex[:12]}_{safe_name}"
        blob = self.bucket.blob(object_key)
        # Private by default (uniform bucket-level access, no public ACL)
        blob.upload_from_string(content, content_type="application/octet-stream")
        return object_key

    def read_bytes(self, object_path: str) -> bytes:
        blob = self.bucket.blob(object_path)
        if not blob.exists():
            raise StorageError(f"GCS object not found: {object_path}")
        return blob.download_as_bytes()

    def delete_object(self, object_path: str) -> None:
        blob = self.bucket.blob(object_path)
        if blob.exists():
            blob.delete()

    def exists(self, object_path: str) -> bool:
        return self.bucket.blob(object_path).exists()

    def local_filesystem_path(self, object_path: str) -> Optional[Path]:
        return None


_storage_instance: Optional[StorageService] = None


def get_storage_service(settings: Optional[Settings] = None) -> StorageService:
    global _storage_instance
    if _storage_instance is not None:
        return _storage_instance
    cfg = settings or get_settings()
    if cfg.STORAGE_PROVIDER == "gcs":
        _storage_instance = GCSStorageService(
            project_id=cfg.GCP_PROJECT_ID,
            bucket_name=cfg.GCS_BUCKET_NAME,
            cache_dir=cfg.upload_dir / "cache",
        )
    else:
        _storage_instance = LocalStorageService(
            upload_root=cfg.upload_dir,
            model_root=cfg.model_dir,
        )
    return _storage_instance


def reset_storage_service() -> None:
    global _storage_instance
    _storage_instance = None

