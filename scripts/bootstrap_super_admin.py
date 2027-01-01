"""One-time secure CLI script to create or promote a PharmaWeb Super Admin account.

Usage (PowerShell):
  $env:SUPER_ADMIN_EMAIL="admin@yourdomain.com"
  $env:SUPER_ADMIN_PASSWORD="<strong-unique-password-12+chars>"
  .\backend\.venv\Scripts\python.exe scripts\bootstrap_super_admin.py

Security:
- Never ships hardcoded credentials.
- Refuses weak passwords (< 10 chars).
- Never creates demo pharmacy data.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(ROOT))

from app.core.database import SessionLocal  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.models import Role, RoleName, User  # noqa: E402
from app.services.audit import log_audit  # noqa: E402
from app.services.bootstrap import ensure_system_defaults  # noqa: E402


def main():
    email = (os.getenv("SUPER_ADMIN_EMAIL") or "").strip().lower()
    password = os.getenv("SUPER_ADMIN_PASSWORD") or ""
    full_name = (os.getenv("SUPER_ADMIN_NAME") or "PharmaWeb Super Admin").strip()

    if not email or "@" not in email:
        print("ERROR: Set SUPER_ADMIN_EMAIL environment variable.")
        sys.exit(1)
    if len(password) < 10:
        print("ERROR: SUPER_ADMIN_PASSWORD must be at least 10 characters.")
        sys.exit(1)

    db = SessionLocal()
    try:
        ensure_system_defaults(db)
        sa_role = db.query(Role).filter(Role.name == RoleName.SUPER_ADMIN.value).first()
        existing = db.query(User).filter(User.email == email).first()
        if existing:
            if existing.role_name == RoleName.SUPER_ADMIN.value:
                print(f"Super Admin '{email}' already exists. No changes made.")
                return
            print(f"ERROR: Email '{email}' already belongs to role '{existing.role_name}'. Use a dedicated admin email.")
            sys.exit(1)

        user = User(
            role_id=sa_role.id,
            role_name=RoleName.SUPER_ADMIN.value,
            full_name=full_name,
            email=email,
            password_hash=hash_password(password),
            is_active=True,
            company_id=None,
            branch_id=None,
        )
        db.add(user)
        db.flush()
        log_audit(
            db,
            action="super_admin_bootstrapped",
            entity_type="user",
            entity_id=user.id,
            actor=user,
            reason="One-time CLI bootstrap",
        )
        db.commit()
        print(f"Super Admin '{email}' created successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
