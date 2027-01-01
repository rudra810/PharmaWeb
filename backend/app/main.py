from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.v1 import admin, auth, billing, billing_plans, inventory, operations, pharmacy, saas_billing, seo, stock, website
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.services.bootstrap import ensure_system_defaults

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.ensure_dirs()
    # Ensure schema exists for zero-config local dev; in production run `alembic upgrade head`.
    if settings.APP_ENV == "development" and settings.is_sqlite:
        Base.metadata.create_all(bind=engine)
    if settings.APP_ENV != "testing":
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
    return {
        "status": "ok",
        "service": "PharmaWeb API",
        "environment": settings.APP_ENV,
        "database": "sqlite" if settings.is_sqlite else "postgresql",
    }


@app.get("/", tags=["Health"])
def root():
    return {
        "name": "PharmaWeb API",
        "docs": "/docs",
        "health": "/health",
    }
