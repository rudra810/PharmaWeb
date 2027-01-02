"""Explicit, idempotent database bootstrap & connectivity verification CLI.

Runs one-time initialization (system roles + default platform_settings) outside of
FastAPI serverless cold-start lifespan(). Never creates demo accounts and never deletes data.

Usage (from backend/ directory):
  DATABASE_URL="postgresql+psycopg://..." python ../scripts/bootstrap_db.py
  DATABASE_URL="postgresql+psycopg://..." python ../scripts/bootstrap_db.py --check-only
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy import text  # noqa: E402

from app.core.config import describe_database_target, get_settings  # noqa: E402
from app.core.database import SessionLocal, engine  # noqa: E402
from app.services.bootstrap import ensure_system_defaults  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify DB connectivity and bootstrap PharmaWeb system defaults.")
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Only test database connectivity (SELECT 1) without writing defaults.",
    )
    args = parser.parse_args()

    settings = get_settings()
    meta = describe_database_target(settings.DATABASE_URL)
    print(f"Database target: {meta}")

    with engine.connect() as conn:
        result = conn.execute(text("SELECT 1")).scalar()
        print(f"Connectivity check (SELECT 1): OK (result={result})")

    if args.check_only:
        return

    db = SessionLocal()
    try:
        ensure_system_defaults(db)
        print("System defaults (roles & platform_settings) ensured idempotently.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
