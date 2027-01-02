from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.api.v1 import admin, auth, billing, billing_plans, inventory, operations, pharmacy, saas_billing, seo, stock, website
from app.core.config import describe_database_target, get_settings
from app.core.database import Base, SessionLocal, engine
from app.services.bootstrap import ensure_system_defaults

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.ensure_dirs()
    # Local SQLite dev convenience ONLY.
    # In production / PostgreSQL / Vercel serverless, NEVER query or mutate the DB during
    # cold-start lifespan(). Run `alembic upgrade head` and `scripts/bootstrap_db.py` explicitly.
    if settings.APP_ENV == "development" and settings.is_sqlite and not settings.is_vercel:
        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        try:
            ensure_system_defaults(db)
        finally:
            db.close()
    yield


app = FastAPI(
    title="PharmaWeb API",
    version="1.0.0",
    description=(
        "Multi-tenant Pharmacy SaaS Platform API supporting public pharmacy disclosure websites, "
        "one-time static website exports (₹3,000), monthly subscription management (₹499/mo), "
        "batch-wise FEFO inventory, GST billing & POS, compliance tracking, and super-admin operations."
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount ONLY public uploaded assets (e.g. pharmacist photos). Private drug licence docs are served strictly via authenticated endpoints.
public_upload_dir = Path(settings.LOCAL_UPLOAD_DIR) / "public"
public_upload_dir.mkdir(parents=True, exist_ok=True)
app.mount("/uploads/public", StaticFiles(directory=str(public_upload_dir)), name="public_uploads")

api_prefix = "/api/v1"
app.include_router(auth.router, prefix=api_prefix)
app.include_router(pharmacy.router, prefix=api_prefix)
app.include_router(inventory.router, prefix=api_prefix)
app.include_router(stock.router, prefix=api_prefix)
app.include_router(billing.router, prefix=api_prefix)
app.include_router(operations.router, prefix=api_prefix)
app.include_router(website.router, prefix=api_prefix)
app.include_router(billing_plans.router, prefix=api_prefix)
app.include_router(admin.router, prefix=api_prefix)
app.include_router(saas_billing.router)
app.include_router(seo.router)


@app.get("/health", tags=["Health"])
def health_check():
    """Lightweight liveness check — never fails due to cold-start DB latency."""
    meta = describe_database_target(settings.DATABASE_URL)
    return {
        "status": "ok",
        "service": "PharmaWeb API",
        "environment": settings.APP_ENV,
        "runtime": "vercel" if settings.is_vercel else "server",
        "database": meta["dialect"],
        "db_host_type": meta.get("host_type"),
        "pool_mode": "null_pool" if (settings.is_vercel or meta.get("is_transaction_pooler")) else "pooled",
    }


@app.get("/health/db", tags=["Health"])
def health_check_db():
    """Explicit database readiness check executing SELECT 1 with safe redacted diagnostics."""
    meta = describe_database_target(settings.DATABASE_URL)
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {
            "status": "ok",
            "database": meta["dialect"],
            "db_host_type": meta.get("host_type"),
            "port": meta.get("port"),
            "sslmode": meta.get("sslmode"),
        }
    except Exception as exc:
        return JSONResponse(
            status_code=503,
            content={
                "status": "error",
                "database": meta["dialect"],
                "db_host_type": meta.get("host_type"),
                "port": meta.get("port"),
                "error_type": type(exc).__name__,
                "detail": "Database connectivity check failed. Verify DATABASE_URL, Supabase Transaction Pooler (port 6543), SSL, and password encoding.",
            },
        )


@app.get("/", tags=["Health"])
def root():
    return {
        "name": "PharmaWeb API",
        "docs": "/docs",
        "health": "/health",
        "health_db": "/health/db",
    }
