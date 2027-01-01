from collections.abc import Callable
from dataclasses import dataclass

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_token
from app.models import Company, PharmacyBranch, RoleName, TenantStatus, User

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class TenantContext:
    user: User
    company_id: str | None
    branch_id: str | None
    is_super_admin: bool


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    try:
        payload = decode_token(credentials.credentials)
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired. Please sign in again.",
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        )

    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type.",
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token subject.")

    user = db.get(User, user_id)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account not found or deactivated.",
        )

    # Server-side token revocation check (triggered by logout or password reset)
    token_ver = payload.get("ver")
    if token_ver is not None and int(token_ver) != int(user.token_version or 1):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session has been revoked. Please sign in again.",
        )

    if user.role_name != RoleName.SUPER_ADMIN.value and user.company_id:
        company = db.get(Company, user.company_id)
        if not company:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Tenant not found.")
        if company.status == TenantStatus.SUSPENDED.value:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This pharmacy account has been suspended. Please contact support.",
            )

    return user


def get_tenant_context(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TenantContext:
    is_super = user.role_name == RoleName.SUPER_ADMIN.value
    if is_super:
        return TenantContext(user=user, company_id=user.company_id, branch_id=user.branch_id, is_super_admin=True)

    if not user.company_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User is not linked to any pharmacy tenant.",
        )
    branch_id = user.branch_id
    if not branch_id:
        branch = (
            db.query(PharmacyBranch)
            .filter(PharmacyBranch.company_id == user.company_id, PharmacyBranch.is_active.is_(True))
            .order_by(PharmacyBranch.is_primary.desc(), PharmacyBranch.created_at.asc())
            .first()
        )
        branch_id = branch.id if branch else None

    return TenantContext(
        user=user,
        company_id=user.company_id,
        branch_id=branch_id,
        is_super_admin=False,
    )


def require_tenant_user(ctx: TenantContext = Depends(get_tenant_context)) -> TenantContext:
    if not ctx.company_id or not ctx.branch_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No active pharmacy premises assigned to this account.",
        )
    return ctx


def require_roles(*allowed_roles: RoleName) -> Callable:
    allowed = {r.value for r in allowed_roles}

    def dependency(ctx: TenantContext = Depends(get_tenant_context)) -> TenantContext:
        if ctx.user.role_name not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action.",
            )
        return ctx

    return dependency


def require_super_admin(user: User = Depends(get_current_user)) -> User:
    if user.role_name != RoleName.SUPER_ADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Super Admin access required.",
        )
    return user
