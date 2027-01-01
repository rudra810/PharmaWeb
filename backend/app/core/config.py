import os
from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "PharmaWeb"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "dev-only-insecure-secret-key-replace-in-production-pharmaweb-2026"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    ALGORITHM: str = "HS256"

    FRONTEND_URL: str = "http://localhost:5173"
    BACKEND_URL: str = "http://localhost:8000"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    DATABASE_URL: str = "sqlite:///./data/pharmaweb.db"

    STORAGE_BACKEND: str = "local"
    LOCAL_UPLOAD_DIR: str = "./uploads"
    SUPABASE_URL: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_BUCKET_PUBLIC: str = "pharmacy-public"
    SUPABASE_BUCKET_PRIVATE: str = "pharmacy-private-docs"

    PAYMENT_PROVIDER: str = "manual_upi"
    MANUAL_UPI_ID: str = "pharmaweb.billing@upi"
    MANUAL_UPI_PAYEE_NAME: str = "PharmaWeb Technologies"
    RAZORPAY_KEY_ID: str = ""
    RAZORPAY_KEY_SECRET: str = ""
    RAZORPAY_WEBHOOK_SECRET: str = ""

    # Optional PharmaWeb seller invoice details (leave GSTIN blank if not GST-registered — NEVER invent fake GSTINs)
    PLATFORM_LEGAL_NAME: str = "PharmaWeb"
    PLATFORM_ADDRESS: str = ""
    PLATFORM_STATE: str = "Uttar Pradesh"
    PLATFORM_GSTIN: str = ""
    PLATFORM_GST_RATE: float = 0.0  # Set to 18.0 only if GST-registered; 0.0 issues non-GST receipt/invoice
    PLATFORM_INVOICE_PREFIX: str = "PW"
    ALLOW_UNPAID_REGISTRATION: bool = True

    ONE_TIME_WEBSITE_PRICE_INR: int = 3000
    MONTHLY_SUBSCRIPTION_PRICE_INR: int = 499
    ADDITIONAL_BRANCH_PRICE_INR: int = 299
    DEFAULT_STAFF_LIMIT: int = 3

    ALLOW_DEMO_SEED: bool = False
    SEED_SUPER_ADMIN_EMAIL: str = ""
    SEED_SUPER_ADMIN_PASSWORD: str = ""

    RATE_LIMIT_AUTH_PER_MINUTE: int = 20

    @property
    def cors_origins_list(self) -> list[str]:
        origins = [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]
        if self.FRONTEND_URL and self.FRONTEND_URL not in origins:
            origins.append(self.FRONTEND_URL)
        vercel_url = os.getenv("VERCEL_URL")
        if vercel_url:
            origin = f"https://{vercel_url}"
            if origin not in origins:
                origins.append(origin)
        vercel_prod = os.getenv("VERCEL_PROJECT_PRODUCTION_URL")
        if vercel_prod:
            origin = f"https://{vercel_prod}"
            if origin not in origins:
                origins.append(origin)
        return origins

    @property
    def is_sqlite(self) -> bool:
        return self.DATABASE_URL.startswith("sqlite")

    def ensure_dirs(self) -> None:
        if self.is_sqlite:
            db_path = self.DATABASE_URL.replace("sqlite:///", "", 1)
            if db_path and db_path != ":memory:":
                Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        Path(self.LOCAL_UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
        Path(self.LOCAL_UPLOAD_DIR, "public").mkdir(parents=True, exist_ok=True)
        Path(self.LOCAL_UPLOAD_DIR, "private").mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    is_vercel = bool(os.getenv("VERCEL"))
    if is_vercel:
        # Vercel serverless functions have a read-only deployment filesystem; only /tmp is writable.
        if settings.LOCAL_UPLOAD_DIR == "./uploads":
            settings.LOCAL_UPLOAD_DIR = "/tmp/pharmaweb-uploads"
        if settings.is_sqlite and settings.DATABASE_URL == "sqlite:///./data/pharmaweb.db":
            settings.DATABASE_URL = "sqlite:////tmp/pharmaweb.db"
        # In Vercel services mode, frontend and backend share one public domain.
        if not os.getenv("FRONTEND_URL"):
            prod_host = os.getenv("VERCEL_PROJECT_PRODUCTION_URL") or os.getenv("VERCEL_URL")
            if prod_host:
                settings.FRONTEND_URL = f"https://{prod_host}"
        if not os.getenv("BACKEND_URL"):
            prod_host = os.getenv("VERCEL_PROJECT_PRODUCTION_URL") or os.getenv("VERCEL_URL")
            if prod_host:
                settings.BACKEND_URL = f"https://{prod_host}"
    # Normalize relative postgres URL formats if needed (Render/Supabase sometimes emit postgres://)
    if settings.DATABASE_URL.startswith("postgres://"):
        settings.DATABASE_URL = settings.DATABASE_URL.replace(
            "postgres://", "postgresql+psycopg://", 1
        )
    elif settings.DATABASE_URL.startswith("postgresql://") and "+psycopg" not in settings.DATABASE_URL:
        settings.DATABASE_URL = settings.DATABASE_URL.replace(
            "postgresql://", "postgresql+psycopg://", 1
        )
    settings.ensure_dirs()
    return settings
