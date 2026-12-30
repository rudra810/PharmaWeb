import mimetypes
import re
import uuid
from abc import ABC, abstractmethod
from pathlib import Path
from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_DOC_TYPES = {"image/jpeg", "image/png", "image/webp", "application/pdf"}
MAX_FILE_BYTES = 5 * 1024 * 1024  # 5 MB

EXT_MAP = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "application/pdf": ".pdf",
}


def _safe_segment(val: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]", "", val)[:40] or "file"


class StorageProvider(ABC):
    @abstractmethod
    async def save(
        self, file: UploadFile, folder: str, company_id: str, public: bool = False
    ) -> tuple[str, str]:
        """Return (storage_key, public_url_or_private_ref)."""


class LocalStorageProvider(StorageProvider):
    def __init__(self, base_dir: str):
        self.base_dir = Path(base_dir).resolve()
        (self.base_dir / "public").mkdir(parents=True, exist_ok=True)
        (self.base_dir / "private").mkdir(parents=True, exist_ok=True)

    async def save(
        self, file: UploadFile, folder: str, company_id: str, public: bool = False
    ) -> tuple[str, str]:
        allowed = ALLOWED_IMAGE_TYPES if public else ALLOWED_DOC_TYPES
        content_type = file.content_type or mimetypes.guess_type(file.filename or "")[0] or ""
        if content_type not in allowed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file type '{content_type}'. Allowed: {', '.join(sorted(allowed))}",
            )
        raw = await file.read()
        if not raw or len(raw) > MAX_FILE_BYTES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File must be non-empty and under 5 MB.",
            )
        ext = EXT_MAP[content_type]
        scope = "public" if public else "private"
        safe_company = _safe_segment(company_id)
        safe_folder = _safe_segment(folder)
        filename = f"{uuid.uuid4().hex}{ext}"
        rel_key = f"{scope}/{safe_company}/{safe_folder}/{filename}"
        target = (self.base_dir / rel_key).resolve()
        if not str(target).startswith(str(self.base_dir)):
            raise HTTPException(status_code=400, detail="Invalid upload path.")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        if public:
            return rel_key, f"/uploads/{rel_key}"
        return rel_key, f"private://{rel_key}"

    def resolve_path(self, key: str) -> Path:
        target = (self.base_dir / key).resolve()
        if not str(target).startswith(str(self.base_dir)):
            raise HTTPException(status_code=400, detail="Invalid file key.")
        return target


class SupabaseStorageProvider(StorageProvider):
    """Interface for Supabase Storage (uses REST API with service role key)."""

    def __init__(self, url: str, service_key: str, bucket_public: str, bucket_private: str):
        self.url = url.rstrip("/")
        self.service_key = service_key
        self.bucket_public = bucket_public
        self.bucket_private = bucket_private

    async def save(
        self, file: UploadFile, folder: str, company_id: str, public: bool = False
    ) -> tuple[str, str]:
        import httpx

        allowed = ALLOWED_IMAGE_TYPES if public else ALLOWED_DOC_TYPES
        content_type = file.content_type or mimetypes.guess_type(file.filename or "")[0] or ""
        if content_type not in allowed:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file type '{content_type}'.",
            )
        raw = await file.read()
        if not raw or len(raw) > MAX_FILE_BYTES:
            raise HTTPException(status_code=400, detail="File must be non-empty and under 5 MB.")

        bucket = self.bucket_public if public else self.bucket_private
        ext = EXT_MAP[content_type]
        rel_key = f"{_safe_segment(company_id)}/{_safe_segment(folder)}/{uuid.uuid4().hex}{ext}"
        upload_url = f"{self.url}/storage/v1/object/{bucket}/{rel_key}"
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.post(
                upload_url,
                headers={
                    "Authorization": f"Bearer {self.service_key}",
                    "apikey": self.service_key,
                    "Content-Type": content_type,
                },
                content=raw,
            )
            if resp.status_code >= 400:
                raise HTTPException(status_code=502, detail="Cloud storage upload failed.")
        if public:
            return f"{bucket}/{rel_key}", f"{self.url}/storage/v1/object/public/{bucket}/{rel_key}"
        return f"{bucket}/{rel_key}", f"private://{bucket}/{rel_key}"


def get_storage() -> StorageProvider:
    settings = get_settings()
    if (
        settings.STORAGE_BACKEND == "supabase"
        and settings.SUPABASE_URL
        and settings.SUPABASE_SERVICE_ROLE_KEY
    ):
        return SupabaseStorageProvider(
            settings.SUPABASE_URL,
            settings.SUPABASE_SERVICE_ROLE_KEY,
            settings.SUPABASE_BUCKET_PUBLIC,
            settings.SUPABASE_BUCKET_PRIVATE,
        )
    return LocalStorageProvider(settings.LOCAL_UPLOAD_DIR)
