import os
from functools import lru_cache
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url


LOCAL_DB_HOSTS = {"localhost", "127.0.0.1", "::1"}


def normalize_database_url(raw_url: str) -> str:
    """Normalize a database URL for SQLAlchemy + psycopg3 and remote SSL.

    - Strips surrounding whitespace and accidental quotes.
    - Converts postgres://, postgresql://, postgresql+psycopg2:// -> postgresql+psycopg://
    - Adds sslmode=require for remote PostgreSQL hosts (e.g. Supabase) if omitted.
    - Validates URL parsing without exposing credentials in error messages.
    """
    url = (raw_url or "").strip().strip('"').strip("'")
    if not url:
        return url
    if url.startswith("sqlite"):
        return url

    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://") :]
    elif url.startswith("postgresql+psycopg2://"):
        url = "postgresql+psycopg://" + url[len("postgresql+psycopg2://") :]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://") :]

    # Validate syntax via SQLAlchemy + urlsplit (never echo raw URL / password on error)
    try:
        parsed_sa = make_url(url)
        parts = urlsplit(url)
    except Exception as exc:
        raise ValueError(
            "Invalid DATABASE_URL format. Check that special characters in the password "
            "(such as @, :, /, ?, #, [, ]) are URL-encoded."
        ) from exc

    if parsed_sa.drivername.startswith("postgresql") and parsed_sa.host:
        query_items = dict(parse_qsl(parts.query, keep_blank_values=True))
        if parsed_sa.host.lower() not in LOCAL_DB_HOSTS and "sslmode" not in query_items:
            query_items["sslmode"] = "require"
            url = urlunsplit(
                (parts.scheme, parts.netloc, parts.path, urlencode(query_items), parts.fragment)
            )

    return url


def describe_database_target(database_url: str) -> dict:
    """Return safe, non-secret metadata about the configured database target."""
    if not database_url:
        return {"dialect": "none", "host_type": "unset"}
    if database_url.startswith("sqlite"):
        return {"dialect": "sqlite", "host_type": "local_file" if ":memory:" not in database_url else "memory"}
    try:
        u = make_url(database_url)
        host = (u.host or "").lower()
        is_supabase_pooler = "pooler.supabase.com" in host
        is_supabase_direct = host.endswith(".supabase.co")
        return {
            "dialect": "postgresql",
            "driver": u.drivername,
            "port": u.port,
            "sslmode": u.query.get("sslmode", "default"),
            "host_type": (
                "supabase_pooler"
                if is_supabase_pooler
                else "supabase_direct"
                if is_supabase_direct
                else "local"
                if host in LOCAL_DB_HOSTS
                else "remote"
            ),
            "is_transaction_pooler": is_supabase_pooler and u.port == 6543,
        }
    except Exception:
        return {"dialect": "unknown", "host_type": "invalid"}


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

    @property
    def is_vercel(self) -> bool:
        return bool(os.getenv("VERCEL"))

    @property
    def is_production(self) -> bool:
        return (
            self.APP_ENV.strip().lower() == "production"
            or os.getenv("VERCEL_ENV", "").strip().lower() == "production"
        )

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
    raw_env_db = os.getenv("DATABASE_URL")

    if is_vercel:
        # Vercel serverless functions have a read-only deployment filesystem; only /tmp is writable.
        if settings.LOCAL_UPLOAD_DIR == "./uploads":
            settings.LOCAL_UPLOAD_DIR = "/tmp/pharmaweb-uploads"
        # In Vercel services mode, frontend and backend share one public domain.
        if not os.getenv("FRONTEND_URL"):
            prod_host = os.getenv("VERCEL_PROJECT_PRODUCTION_URL") or os.getenv("VERCEL_URL")
            if prod_host:
                settings.FRONTEND_URL = f"https://{prod_host}"
        if not os.getenv("BACKEND_URL"):
            prod_host = os.getenv("VERCEL_PROJECT_PRODUCTION_URL") or os.getenv("VERCEL_URL")
            if prod_host:
                settings.BACKEND_URL = f"https://{prod_host}"

    # Normalize & validate DATABASE_URL (supports postgres://, postgresql://, postgresql+psycopg2://)
    settings.DATABASE_URL = normalize_database_url(settings.DATABASE_URL)

    # CRITICAL: Never silently fall back to SQLite in production!
    if settings.is_production and (not raw_env_db and settings.is_sqlite or settings.is_sqlite):
        raise RuntimeError(
            "SQLite is not permitted in production. Set DATABASE_URL to a PostgreSQL "
            "connection string (for Vercel + Supabase, use the Transaction Pooler URI on port 6543)."
        )

    # Only allow ephemeral /tmp SQLite on non-production Vercel previews when explicitly not production
    if is_vercel and not settings.is_production and settings.is_sqlite and settings.DATABASE_URL == "sqlite:///./data/pharmaweb.db":
        settings.DATABASE_URL = "sqlite:////tmp/pharmaweb.db"

    settings.ensure_dirs()
    return settings
