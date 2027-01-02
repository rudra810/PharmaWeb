from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.entitlements import get_company_entitlements
from app.core.rate_limit import rate_limit
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    utcnow,
    verify_password,
)
from app.models import (
    Company,
    PaymentState,
    PharmacyBranch,
    PharmacyWebsite,
    ProductType,
    Role,
    RoleName,
    Subscription,
    SubscriptionStatus,
    TenantStatus,
    User,
)
from app.schemas.common import ChangePasswordRequest, LoginRequest, RefreshRequest, RegisterRequest
from app.services.audit import log_audit
from app.services.slug import make_unique_slug

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()


def _serialize_user(db: Session, user: User) -> dict:
    company = db.get(Company, user.company_id) if user.company_id else None
    branch = db.get(PharmacyBranch, user.branch_id) if user.branch_id else None
    sub = None
    if company:
        sub = (
            db.query(Subscription)
            .filter(Subscription.company_id == company.id)
            .order_by(Subscription.created_at.desc())
            .first()
        )
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "phone": user.phone,
        "role_name": user.role_name,
        "company_id": user.company_id,
        "branch_id": user.branch_id,
        "is_active": user.is_active,
        "company": {
            "id": company.id,
            "name": company.name,
            "slug": company.slug,
            "status": company.status,
            "plan_type": company.plan_type,
            "is_demo": bool(company.is_demo),
        }
        if company
        else None,
        "branch": {
            "id": branch.id,
            "name": branch.name,
            "slug": branch.slug,
            "city": branch.city,
            "state": branch.state,
        }
        if branch
        else None,
        "subscription": {
            "id": sub.id,
            "product_type": sub.product_type,
            "status": sub.status,
            "price_inr": float(sub.price_inr),
            "staff_limit": sub.staff_limit,
            "branch_limit": sub.branch_limit,
            "starts_at": sub.starts_at.isoformat() if sub.starts_at else None,
            "activated_at": sub.activated_at.isoformat() if sub.activated_at else None,
            "expires_at": sub.expires_at.isoformat() if sub.expires_at else None,
            "auto_renew": bool(sub.auto_renew),
        }
        if sub
        else None,
        "entitlements": get_company_entitlements(db, user.company_id),
    }


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit("auth_register", settings.RATE_LIMIT_AUTH_PER_MINUTE))],
)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=400, detail="An account with this email already exists.")

    if payload.product_type not in {
        ProductType.MONTHLY_SUBSCRIPTION.value,
        ProductType.ONE_TIME_WEBSITE.value,
    }:
        raise HTTPException(status_code=400, detail="Invalid product_type.")

    owner_role = db.query(Role).filter(Role.name == RoleName.PHARMACY_OWNER.value).first()
    if not owner_role:
        raise HTTPException(status_code=500, detail="System roles are not initialized.")

    company_slug = make_unique_slug(db, Company, payload.pharmacy_name)
    branch_slug = make_unique_slug(db, PharmacyBranch, payload.pharmacy_name)
    website_slug = make_unique_slug(db, PharmacyWebsite, branch_slug)

    company = Company(
        name=payload.pharmacy_name.strip(),
        legal_name=payload.pharmacy_name.strip(),
        slug=company_slug,
        owner_name=payload.owner_name.strip(),
        email=email,
        phone=payload.phone.strip(),
        state=payload.state.strip(),
        status=TenantStatus.ACTIVE.value,
        plan_type=payload.product_type,
    )
    db.add(company)
    db.flush()

    branch = PharmacyBranch(
        company_id=company.id,
        name=payload.pharmacy_name.strip(),
        code="MAIN",
        slug=branch_slug,
        city=payload.city.strip(),
        state=payload.state.strip(),
        phone=payload.phone.strip(),
        email=email,
        is_primary=True,
        is_active=True,
    )
    db.add(branch)
    db.flush()

    website = PharmacyWebsite(
        company_id=company.id,
        branch_id=branch.id,
        slug=website_slug,
        theme="emerald_clinical",
        tagline=f"Your trusted pharmacy in {payload.city.strip() or payload.state.strip() or 'India'}",
        about_text=f"{payload.pharmacy_name.strip()} serves patients with genuine medicines, transparent licence disclosures, and helpful pharmacist guidance.",
        seo_title=f"{payload.pharmacy_name.strip()} | Pharmacy Details & Availability",
        seo_description=f"View contact information, drug licence disclosures, registered pharmacist details, and medicine availability for {payload.pharmacy_name.strip()}.",
        is_published=True,
        last_published_at=utcnow(),
    )
    db.add(website)

    user = User(
        company_id=company.id,
        branch_id=branch.id,
        role_id=owner_role.id,
        role_name=RoleName.PHARMACY_OWNER.value,
        full_name=payload.owner_name.strip(),
        email=email,
        phone=payload.phone.strip(),
        password_hash=hash_password(payload.password),
        is_active=True,
        last_login_at=utcnow(),
    )
    db.add(user)
    db.flush()

    price = (
        Decimal(str(settings.ONE_TIME_WEBSITE_PRICE_INR))
        if payload.product_type == ProductType.ONE_TIME_WEBSITE.value
        else Decimal(str(settings.MONTHLY_SUBSCRIPTION_PRICE_INR))
    )
    sub = Subscription(
        company_id=company.id,
        product_type=payload.product_type,
        status=SubscriptionStatus.PENDING_PAYMENT.value,
        payment_state=PaymentState.UNPAID.value,
        price_inr=price,
        staff_limit=settings.DEFAULT_STAFF_LIMIT,
        branch_limit=1,
        starts_at=utcnow(),
        expires_at=None,
        notes="Awaiting verified payment to activate package",
    )
    db.add(sub)

    log_audit(
        db,
        action="pharmacy_registered",
        entity_type="company",
        entity_id=company.id,
        actor=user,
        company_id=company.id,
        branch_id=branch.id,
        details={"product_type": payload.product_type, "slug": website_slug},
    )
    db.commit()
    db.refresh(user)

    access_token = create_access_token(
        subject=user.id,
        role=user.role_name,
        company_id=user.company_id,
        branch_id=user.branch_id,
        token_version=user.token_version,
    )
    refresh_token = create_refresh_token(subject=user.id)
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": _serialize_user(db, user),
    }


@router.post(
    "/login",
    dependencies=[Depends(rate_limit("auth_login", settings.RATE_LIMIT_AUTH_PER_MINUTE))],
)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This user account has been deactivated.",
        )
    if user.role_name != RoleName.SUPER_ADMIN.value and user.company_id:
        company = db.get(Company, user.company_id)
        if company and company.status == TenantStatus.SUSPENDED.value:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This pharmacy account is suspended. Please contact PharmaWeb support.",
            )

    user.last_login_at = utcnow()
    client_ip = request.client.host if request.client else ""
    log_audit(
        db,
        action="admin_login" if user.role_name == RoleName.SUPER_ADMIN.value else "user_login",
        entity_type="user",
        entity_id=user.id,
        actor=user,
        ip_address=client_ip,
    )
    db.commit()

    return {
        "access_token": create_access_token(
            subject=user.id,
            role=user.role_name,
            company_id=user.company_id,
            branch_id=user.branch_id,
            token_version=user.token_version,
        ),
        "refresh_token": create_refresh_token(subject=user.id),
        "token_type": "bearer",
        "user": _serialize_user(db, user),
    }


@router.post("/refresh")
def refresh_token(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        data = decode_token(payload.refresh_token)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token.")
    if data.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid token type.")
    user = db.get(User, data.get("sub"))
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive.")
    return {
        "access_token": create_access_token(
            subject=user.id,
            role=user.role_name,
            company_id=user.company_id,
            branch_id=user.branch_id,
            token_version=user.token_version,
        ),
        "refresh_token": create_refresh_token(subject=user.id),
        "token_type": "bearer",
    }


@router.get("/me")
def me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _serialize_user(db, user)


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    user.password_hash = hash_password(payload.new_password)
    user.token_version = (user.token_version or 1) + 1
    log_audit(db, action="password_changed", entity_type="user", entity_id=user.id, actor=user)
    db.commit()
    return {"message": "Password updated successfully."}


@router.post("/logout")
def logout(
    request: Request,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Server-side logout that revokes all existing access tokens for this user."""
    user.token_version = (user.token_version or 1) + 1
    log_audit(
        db,
        action="user_logout",
        entity_type="user",
        entity_id=user.id,
        actor=user,
        ip_address=request.client.host if request.client else "",
    )
    db.commit()
    return {"message": "Signed out and session revoked."}
