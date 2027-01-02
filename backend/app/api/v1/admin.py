import csv
import io
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse, Response, StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_super_admin
from app.core.security import hash_password, utcnow
from app.core.storage import LocalStorageProvider, get_storage
from app.models import (
    AuditLog,
    Company,
    DrugLicence,
    Payment,
    PaymentState,
    PaymentStatus,
    PharmacyBranch,
    PharmacyWebsite,
    PlatformSetting,
    ProductType,
    RoleName,
    SaasInvoice,
    Subscription,
    SubscriptionStatus,
    SupportTicket,
    User,
)
from app.schemas.common import (
    AdminLicenceReviewIn,
    AdminSettingUpdateIn,
    AdminTenantStatusIn,
)
from app.services.activation import (
    activate_verified_payment,
    mark_payment_failed,
    revoke_refunded_payment,
)
from app.services.audit import log_audit
from app.services.razorpay_service import (
    RazorpayGatewayError,
    RazorpayNotConfiguredError,
    initiate_razorpay_refund,
)
from app.services.saas_invoice import generate_saas_invoice_for_payment, render_saas_invoice_pdf

router = APIRouter(prefix="/admin", tags=["Super Admin Portal"])


def _ip(request: Request) -> str:
    return request.client.host if request.client else ""


class AdminTenantEditIn(BaseModel):
    name: str | None = Field(default=None, max_length=160)
    owner_name: str | None = Field(default=None, max_length=120)
    phone: str | None = Field(default=None, max_length=24)
    state: str | None = Field(default=None, max_length=80)
    gstin: str | None = Field(default=None, max_length=20)
    notes: str | None = None
    reason: str = Field(default="Admin update", max_length=255)


class AdminSubManageIn(BaseModel):
    product_type: str | None = None
    status: str | None = None
    payment_state: str | None = None
    staff_limit: int | None = Field(default=None, ge=1, le=100)
    branch_limit: int | None = Field(default=None, ge=1, le=100)
    extend_days: int | None = Field(default=None, ge=1, le=3650)
    expires_at: datetime | None = None
    notes: str | None = None
    reason: str = Field(..., min_length=3, max_length=255)


class AdminPaymentActionIn(BaseModel):
    status: str  # verified | rejected | refunded
    admin_notes: str = ""
    extend_days: int = Field(default=30, ge=1, le=3650)
    override_verified_evidence: bool = False


class AdminRefundIn(BaseModel):
    reason: str = Field(..., min_length=3, max_length=255)
    amount_inr: Decimal | None = Field(default=None, gt=0)


class AdminUserUpdateIn(BaseModel):
    is_active: bool | None = None
    full_name: str | None = None
    phone: str | None = None
    reason: str = Field(default="Admin user update", max_length=255)


class AdminUserResetPasswordIn(BaseModel):
    new_password: str = Field(..., min_length=8, max_length=128)
    reason: str = Field(default="Admin password reset", max_length=255)


class AdminTicketManageIn(BaseModel):
    status: str | None = None  # open | pending | resolved | closed
    priority: str | None = None  # low | normal | high | urgent
    assigned_to_id: str | None = None
    internal_notes: str | None = None
    admin_reply: str | None = None


@router.get("/overview")
def admin_overview(
    days: int = Query(default=30, ge=1, le=365),
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    since_dt = utcnow() - timedelta(days=days)

    total_pharmacies = db.query(func.count(Company.id)).scalar() or 0
    active_pharmacies = db.query(func.count(Company.id)).filter(Company.status == "active").scalar() or 0
    pending_approval = db.query(func.count(Company.id)).filter(Company.status == "pending_approval").scalar() or 0
    suspended_pharmacies = db.query(func.count(Company.id)).filter(Company.status == "suspended").scalar() or 0
    new_registrations = (
        db.query(func.count(Company.id)).filter(Company.created_at >= since_dt).scalar() or 0
    )

    active_subs = (
        db.query(func.count(Subscription.id))
        .filter(
            Subscription.product_type == ProductType.MONTHLY_SUBSCRIPTION.value,
            Subscription.status == SubscriptionStatus.ACTIVE.value,
            Subscription.payment_state == PaymentState.PAYMENT_VERIFIED.value,
        )
        .scalar()
        or 0
    )
    verified_paid_companies = (
        db.query(func.count(func.distinct(Subscription.company_id)))
        .filter(Subscription.payment_state == PaymentState.PAYMENT_VERIFIED.value)
        .scalar()
        or 0
    )
    expired_subs = (
        db.query(func.count(Subscription.id))
        .filter(Subscription.status == SubscriptionStatus.EXPIRED.value)
        .scalar()
        or 0
    )
    one_time_purchases = (
        db.query(func.count(Payment.id))
        .filter(
            Payment.product_type == ProductType.ONE_TIME_WEBSITE.value,
            Payment.payment_state == PaymentState.PAYMENT_VERIFIED.value,
        )
        .scalar()
        or 0
    )
    mrr_val = (
        db.query(func.coalesce(func.sum(Subscription.price_inr), 0))
        .filter(
            Subscription.product_type == ProductType.MONTHLY_SUBSCRIPTION.value,
            Subscription.status == SubscriptionStatus.ACTIVE.value,
            Subscription.payment_state == PaymentState.PAYMENT_VERIFIED.value,
        )
        .scalar()
        or 0
    )
    total_collection = (
        db.query(func.coalesce(func.sum(Payment.amount_inr), 0))
        .filter(Payment.payment_state == PaymentState.PAYMENT_VERIFIED.value)
        .scalar()
        or 0
    )
    pending_payments = (
        db.query(func.count(Payment.id))
        .filter(Payment.payment_state == PaymentState.PAYMENT_PENDING.value)
        .scalar()
        or 0
    )
    failed_payments = (
        db.query(func.count(Payment.id))
        .filter(Payment.payment_state == PaymentState.PAYMENT_FAILED.value)
        .scalar()
        or 0
    )
    refunded_payments = (
        db.query(func.count(Payment.id))
        .filter(Payment.payment_state == PaymentState.REFUNDED.value)
        .scalar()
        or 0
    )
    pending_licences = (
        db.query(func.count(DrugLicence.id))
        .filter(DrugLicence.verification_status == "pending")
        .scalar()
        or 0
    )
    open_tickets = (
        db.query(func.count(SupportTicket.id))
        .filter(SupportTicket.status.in_(["open", "pending"]))
        .scalar()
        or 0
    )
    conversion_rate = round((verified_paid_companies / total_pharmacies) * 100, 1) if total_pharmacies else 0.0

    # Daily registration & verified payment trend (last 14 days max for readable chart)
    chart_days = min(days, 14)
    trend = []
    today = date.today()
    for offset in range(chart_days - 1, -1, -1):
        d = today - timedelta(days=offset)
        d_start = datetime(d.year, d.month, d.day, tzinfo=timezone.utc)
        d_end = d_start + timedelta(days=1)
        regs = (
            db.query(func.count(Company.id))
            .filter(Company.created_at >= d_start, Company.created_at < d_end)
            .scalar()
            or 0
        )
        rev = (
            db.query(func.coalesce(func.sum(Payment.amount_inr), 0))
            .filter(
                Payment.payment_state == PaymentState.PAYMENT_VERIFIED.value,
                Payment.verified_at >= d_start,
                Payment.verified_at < d_end,
            )
            .scalar()
            or 0
        )
        trend.append({"date": d.strftime("%d %b"), "registrations": regs, "revenue": float(rev)})

    recent_companies = db.query(Company).order_by(Company.created_at.desc()).limit(10).all()
    return {
        "period_days": days,
        "kpis": {
            "total_pharmacies": total_pharmacies,
            "active_pharmacies": active_pharmacies,
            "pending_approval_pharmacies": pending_approval,
            "suspended_pharmacies": suspended_pharmacies,
            "active_subscriptions": active_subs,
            "expired_subscriptions": expired_subs,
            "one_time_website_purchases": one_time_purchases,
            "mrr_inr": float(mrr_val),
            "total_collection_inr": float(total_collection),
            "pending_payments": pending_payments,
            "failed_payments": failed_payments,
            "refunded_payments": refunded_payments,
            "new_registrations": new_registrations,
            "conversion_rate_percent": conversion_rate,
            "pending_licences": pending_licences,
            "open_tickets": open_tickets,
        },
        "trend": trend,
        "recent_registrations": [
            {
                "id": c.id,
                "name": c.name,
                "owner_name": c.owner_name,
                "email": c.email,
                "state": c.state,
                "status": c.status,
                "plan_type": c.plan_type,
                "created_at": c.created_at.isoformat(),
            }
            for c in recent_companies
        ],
    }


# --- B. Pharmacy Management ---
@router.get("/tenants")
def list_tenants(
    search: str = Query(default=""),
    status_filter: str = Query(default=""),
    plan_filter: str = Query(default=""),
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    q = db.query(Company)
    if status_filter:
        q = q.filter(Company.status == status_filter)
    if plan_filter:
        q = q.filter(Company.plan_type == plan_filter)
    if search.strip():
        like = f"%{search.strip()}%"
        q = q.filter(or_(Company.name.ilike(like), Company.owner_name.ilike(like), Company.email.ilike(like), Company.state.ilike(like)))
    companies = q.order_by(Company.created_at.desc()).all()
    result = []
    for c in companies:
        branch = db.query(PharmacyBranch).filter(PharmacyBranch.company_id == c.id).first()
        website = db.query(PharmacyWebsite).filter(PharmacyWebsite.company_id == c.id).first()
        sub = (
            db.query(Subscription)
            .filter(Subscription.company_id == c.id)
            .order_by(Subscription.created_at.desc())
            .first()
        )
        latest_payment = (
            db.query(Payment)
            .filter(Payment.company_id == c.id)
            .order_by(Payment.created_at.desc())
            .first()
        )
        last_login_at = (
            db.query(func.max(User.last_login_at))
            .filter(User.company_id == c.id)
            .scalar()
        )
        lic_count = db.query(func.count(DrugLicence.id)).filter(DrugLicence.company_id == c.id).scalar() or 0
        payment_state = (
            sub.payment_state
            if sub and sub.payment_state
            else (latest_payment.payment_state if latest_payment else PaymentState.UNPAID.value)
        )
        payment_provider = latest_payment.provider if latest_payment else ""
        if payment_state == PaymentState.PAYMENT_VERIFIED.value and payment_provider == "demo":
            payment_status_label = "PAID (Demo Transaction)"
        elif payment_state == PaymentState.PAYMENT_VERIFIED.value:
            payment_status_label = "PAID"
        else:
            payment_status_label = payment_state.replace("_", " ")
        result.append(
            {
                "id": c.id,
                "name": c.name,
                "slug": c.slug,
                "owner_name": c.owner_name,
                "email": c.email,
                "phone": c.phone,
                "state": c.state,
                "gstin": c.gstin,
                "status": c.status,
                "plan_type": c.plan_type,
                "is_demo": bool(c.is_demo),
                "notes": c.notes,
                "licence_count": lic_count,
                "website_slug": website.slug if website else "",
                "website_published": website.is_published if website else False,
                "payment_provider": payment_provider,
                "payment_status_label": payment_status_label,
                "last_login_at": last_login_at.isoformat() if last_login_at else None,
                "subscription": {
                    "id": sub.id,
                    "product_type": sub.product_type,
                    "status": sub.status,
                    "payment_state": sub.payment_state,
                    "price_inr": float(sub.price_inr),
                    "staff_limit": sub.staff_limit,
                    "branch_limit": sub.branch_limit,
                    "starts_at": sub.starts_at.isoformat() if sub.starts_at else None,
                    "expires_at": sub.expires_at.isoformat() if sub.expires_at else None,
                }
                if sub
                else None,
                "city": branch.city if branch else "",
                "created_at": c.created_at.isoformat(),
            }
        )
    return result


@router.get("/tenants/{company_id}")
def get_tenant_detail(
    company_id: str,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    c = db.get(Company, company_id)
    if not c:
        raise HTTPException(status_code=404, detail="Pharmacy not found.")
    branches = db.query(PharmacyBranch).filter(PharmacyBranch.company_id == c.id).all()
    users = db.query(User).filter(User.company_id == c.id).all()
    licences = db.query(DrugLicence).filter(DrugLicence.company_id == c.id).all()
    subs = db.query(Subscription).filter(Subscription.company_id == c.id).order_by(Subscription.created_at.desc()).all()
    payments = db.query(Payment).filter(Payment.company_id == c.id).order_by(Payment.created_at.desc()).all()
    return {
        "company": {
            "id": c.id, "name": c.name, "legal_name": c.legal_name, "slug": c.slug,
            "owner_name": c.owner_name, "email": c.email, "phone": c.phone,
            "gstin": c.gstin, "state": c.state, "status": c.status,
            "plan_type": c.plan_type, "is_demo": bool(c.is_demo),
            "notes": c.notes, "created_at": c.created_at.isoformat(),
        },
        "branches": [
            {
                "id": b.id, "name": b.name, "code": b.code, "city": b.city, "state": b.state,
                "pincode": b.pincode, "phone": b.phone, "licence_classification": b.licence_classification,
                "pan_number": b.pan_number, "gstin": b.gstin,
            }
            for b in branches
        ],
        "users": [
            {
                "id": u.id, "full_name": u.full_name, "email": u.email, "phone": u.phone,
                "role_name": u.role_name, "is_active": u.is_active,
                "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
            }
            for u in users
        ],
        "licences": [
            {
                "id": l.id, "licence_type": l.licence_type, "licence_number": l.licence_number,
                "holder_name": l.holder_name, "valid_until": l.valid_until.isoformat() if l.valid_until else None,
                "has_document": bool(l.document_key), "verification_status": l.verification_status,
            }
            for l in licences
        ],
        "subscriptions": [
            {
                "id": s.id, "product_type": s.product_type, "status": s.status,
                "payment_state": s.payment_state, "price_inr": float(s.price_inr),
                "staff_limit": s.staff_limit, "branch_limit": s.branch_limit,
                "activated_at": s.activated_at.isoformat() if s.activated_at else None,
                "expires_at": s.expires_at.isoformat() if s.expires_at else None,
            }
            for s in subs
        ],
        "payments": [
            {
                "id": p.id, "product_type": p.product_type, "provider": p.provider,
                "amount_inr": float(p.amount_inr), "payment_state": p.payment_state,
                "reference_id": p.reference_id, "razorpay_payment_id": p.razorpay_payment_id,
                "created_at": p.created_at.isoformat(),
            }
            for p in payments
        ],
    }


@router.patch("/tenants/{company_id}")
def edit_tenant(
    company_id: str,
    payload: AdminTenantEditIn,
    request: Request,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    c = db.get(Company, company_id)
    if not c:
        raise HTTPException(status_code=404, detail="Pharmacy not found.")
    updates = payload.model_dump(exclude_unset=True)
    reason = updates.pop("reason", "Admin update")
    prev = {k: getattr(c, k) for k in updates}
    for k, v in updates.items():
        setattr(c, k, v.strip() if isinstance(v, str) else v)
    log_audit(
        db,
        action="admin_tenant_edited",
        entity_type="company",
        entity_id=c.id,
        actor=admin,
        company_id=c.id,
        reason=reason,
        ip_address=_ip(request),
        previous_value=prev,
        new_value=updates,
    )
    db.commit()
    return {"id": c.id, "name": c.name, "notes": c.notes}


@router.patch("/tenants/{company_id}/status")
def update_tenant_status(
    company_id: str,
    payload: AdminTenantStatusIn,
    request: Request,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    if payload.status not in {"active", "suspended", "pending_approval", "rejected"}:
        raise HTTPException(status_code=400, detail="Invalid status.")
    company = db.get(Company, company_id)
    if not company:
        raise HTTPException(status_code=404, detail="Tenant not found.")
    prev = {"status": company.status, "notes": company.notes}
    company.status = payload.status
    if payload.notes:
        company.notes = payload.notes
    log_audit(
        db,
        action="admin_tenant_status_changed",
        entity_type="company",
        entity_id=company.id,
        actor=admin,
        company_id=company.id,
        reason=payload.notes or f"Status changed to {payload.status}",
        ip_address=_ip(request),
        previous_value=prev,
        new_value={"status": payload.status, "notes": company.notes},
    )
    db.commit()
    return {"id": company.id, "status": company.status}


# --- C. Subscription Management ---
@router.get("/subscriptions")
def list_all_subscriptions(
    plan: str = Query(default=""),
    status_filter: str = Query(default=""),
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    q = db.query(Subscription)
    if plan:
        q = q.filter(Subscription.product_type == plan)
    if status_filter:
        q = q.filter(Subscription.status == status_filter)
    rows = q.order_by(Subscription.created_at.desc()).all()
    comp_map = {c.id: c.name for c in db.query(Company).all()}
    return [
        {
            "id": s.id,
            "company_id": s.company_id,
            "company_name": comp_map.get(s.company_id, ""),
            "product_type": s.product_type,
            "status": s.status,
            "payment_state": s.payment_state,
            "price_inr": float(s.price_inr),
            "staff_limit": s.staff_limit,
            "branch_limit": s.branch_limit,
            "activated_at": s.activated_at.isoformat() if s.activated_at else None,
            "expires_at": s.expires_at.isoformat() if s.expires_at else None,
            "cancelled_at": s.cancelled_at.isoformat() if s.cancelled_at else None,
            "notes": s.notes,
            "created_at": s.created_at.isoformat(),
        }
        for s in rows
    ]


@router.patch("/subscriptions/{subscription_id}")
def manage_subscription(
    subscription_id: str,
    payload: AdminSubManageIn,
    request: Request,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    sub = db.get(Subscription, subscription_id)
    if not sub:
        raise HTTPException(status_code=404, detail="Subscription not found.")

    prev = {
        "product_type": sub.product_type,
        "status": sub.status,
        "payment_state": sub.payment_state,
        "staff_limit": sub.staff_limit,
        "branch_limit": sub.branch_limit,
        "expires_at": sub.expires_at.isoformat() if sub.expires_at else None,
    }
    if payload.product_type is not None:
        sub.product_type = payload.product_type
    if payload.status is not None:
        sub.status = payload.status
        if payload.status == "cancelled":
            sub.cancelled_at = utcnow()
            sub.revoked_at = utcnow()
        elif payload.status == "active" and payload.payment_state is None:
            sub.payment_state = PaymentState.PAYMENT_VERIFIED.value
            sub.activated_at = sub.activated_at or utcnow()
    if payload.payment_state is not None:
        sub.payment_state = payload.payment_state
    if payload.staff_limit is not None:
        sub.staff_limit = payload.staff_limit
    if payload.branch_limit is not None:
        sub.branch_limit = payload.branch_limit
    if payload.extend_days is not None:
        now = utcnow()
        base = sub.expires_at
        if base and base.tzinfo is None:
            base = base.replace(tzinfo=timezone.utc)
        start_from = base if (base and base > now) else now
        sub.expires_at = start_from + timedelta(days=payload.extend_days)
    elif payload.expires_at is not None:
        sub.expires_at = payload.expires_at
    if payload.notes is not None:
        sub.notes = payload.notes

    new_val = {
        "product_type": sub.product_type,
        "status": sub.status,
        "payment_state": sub.payment_state,
        "staff_limit": sub.staff_limit,
        "branch_limit": sub.branch_limit,
        "expires_at": sub.expires_at.isoformat() if sub.expires_at else None,
    }
    log_audit(
        db,
        action="admin_subscription_updated",
        entity_type="subscription",
        entity_id=sub.id,
        actor=admin,
        company_id=sub.company_id,
        reason=payload.reason,
        ip_address=_ip(request),
        previous_value=prev,
        new_value=new_val,
    )
    db.commit()
    return {"id": sub.id, **new_val}


# --- Licences ---
@router.get("/licences")
def list_all_licences(
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    rows = db.query(DrugLicence).order_by(DrugLicence.created_at.desc()).all()
    comp_map = {c.id: c.name for c in db.query(Company).all()}
    return [
        {
            "id": l.id,
            "company_id": l.company_id,
            "company_name": comp_map.get(l.company_id, ""),
            "licence_type": l.licence_type,
            "licence_number": l.licence_number,
            "holder_name": l.holder_name,
            "issuing_authority": l.issuing_authority,
            "valid_until": l.valid_until.isoformat() if l.valid_until else None,
            "has_document": bool(l.document_key),
            "document_filename": l.document_filename,
            "verification_status": l.verification_status,
            "verification_notes": l.verification_notes,
            "verified_at": l.verified_at.isoformat() if l.verified_at else None,
        }
        for l in rows
    ]


@router.get("/licences/{licence_id}/document")
def admin_download_licence_doc(
    licence_id: str,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    lic = db.get(DrugLicence, licence_id)
    if not lic or not lic.document_key:
        raise HTTPException(status_code=404, detail="Document not found.")
    storage = get_storage()
    if isinstance(storage, LocalStorageProvider):
        path = storage.resolve_path(lic.document_key)
        if not path.exists():
            raise HTTPException(status_code=404, detail="Stored file missing.")
        return FileResponse(path, filename=lic.document_filename or path.name)
    raise HTTPException(status_code=501, detail="Download via signed cloud URL.")


@router.patch("/licences/{licence_id}")
def review_licence(
    licence_id: str,
    payload: AdminLicenceReviewIn,
    request: Request,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    if payload.verification_status not in {"verified", "rejected", "pending"}:
        raise HTTPException(status_code=400, detail="Invalid verification_status.")
    lic = db.get(DrugLicence, licence_id)
    if not lic:
        raise HTTPException(status_code=404, detail="Licence not found.")
    prev = {"verification_status": lic.verification_status}
    lic.verification_status = payload.verification_status
    lic.verification_notes = payload.verification_notes
    lic.verified_at = utcnow()
    lic.verified_by_id = admin.id
    if payload.verification_status == "verified":
        branch = db.get(PharmacyBranch, lic.branch_id)
        if branch:
            branch.compliance_verified_at = utcnow()
    log_audit(
        db,
        action="admin_licence_reviewed",
        entity_type="drug_licence",
        entity_id=lic.id,
        actor=admin,
        company_id=lic.company_id,
        reason=payload.verification_notes,
        ip_address=_ip(request),
        previous_value=prev,
        new_value={"verification_status": payload.verification_status},
    )
    db.commit()
    return {"id": lic.id, "verification_status": lic.verification_status}


# --- D. Payment Management ---
@router.get("/payments")
def list_all_payments(
    state: str = Query(default=""),
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    q = db.query(Payment)
    if state:
        q = q.filter(Payment.payment_state == state)
    rows = q.order_by(Payment.created_at.desc()).all()
    comp_map = {c.id: c.name for c in db.query(Company).all()}
    return [
        {
            "id": p.id,
            "company_id": p.company_id,
            "company_name": comp_map.get(p.company_id, ""),
            "product_type": p.product_type,
            "provider": p.provider,
            "amount_inr": float(p.amount_inr),
            "reference_id": p.reference_id,
            "razorpay_order_id": p.razorpay_order_id,
            "razorpay_payment_id": p.razorpay_payment_id,
            "payer_note": p.payer_note,
            "status": p.status,
            "payment_state": p.payment_state,
            "failure_reason": p.failure_reason,
            "invoice_id": p.invoice_id,
            "invoice_status": p.invoice_status,
            "invoice_error": p.invoice_error,
            "admin_notes": p.admin_notes,
            "verified_at": p.verified_at.isoformat() if p.verified_at else None,
            "refunded_at": p.refunded_at.isoformat() if p.refunded_at else None,
            "created_at": p.created_at.isoformat(),
        }
        for p in rows
    ]


@router.get("/payments/export")
def export_payments_csv(
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    rows = db.query(Payment).order_by(Payment.created_at.desc()).all()
    comp_map = {c.id: c.name for c in db.query(Company).all()}
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["created_at", "pharmacy", "product_type", "provider", "amount_inr", "payment_state", "reference_id", "razorpay_order_id", "razorpay_payment_id", "invoice_status"])
    for p in rows:
        w.writerow([
            p.created_at.isoformat(),
            comp_map.get(p.company_id, ""),
            p.product_type,
            p.provider,
            str(p.amount_inr),
            p.payment_state,
            p.reference_id,
            p.razorpay_order_id or "",
            p.razorpay_payment_id or "",
            p.invoice_status,
        ])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="pharmaweb-payments.csv"'},
    )


@router.patch("/payments/{payment_id}")
def review_payment(
    payment_id: str,
    payload: AdminPaymentActionIn,
    request: Request,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    if payload.status not in {PaymentStatus.VERIFIED.value, PaymentStatus.REJECTED.value, "refunded"}:
        raise HTTPException(status_code=400, detail="Status must be verified, rejected, or refunded.")
    payment = db.get(Payment, payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found.")
    if payment.provider == "demo" and payload.status == "refunded":
        raise HTTPException(
            status_code=400,
            detail="Demo transactions cannot trigger refunds.",
        )

    # Security rule: Do not allow blind manual approval of online Razorpay payments without evidence
    if (
        payload.status == PaymentStatus.VERIFIED.value
        and payment.provider == "razorpay"
        and not payment.razorpay_payment_id
        and not (payload.override_verified_evidence and len(payload.admin_notes.strip()) >= 5)
    ):
        raise HTTPException(
            status_code=400,
            detail="Online Razorpay orders cannot be manually marked verified without a captured Razorpay payment ID or documented reconciliation evidence.",
        )

    invoice = None
    prev_state = payment.payment_state
    if payload.status == PaymentStatus.VERIFIED.value:
        payment, _, invoice = activate_verified_payment(
            db,
            payment,
            actor=admin,
            extend_days=payload.extend_days,
            source="admin_manual_verification",
            notes=payload.admin_notes,
        )
    elif payload.status == "refunded":
        revoke_refunded_payment(
            db,
            payment,
            reason=payload.admin_notes or "Refunded by super admin",
            actor=admin,
            source="admin_refund",
        )
    else:
        mark_payment_failed(
            db,
            payment,
            reason=payload.admin_notes or "Rejected by super admin",
            actor=admin,
            source="admin_manual_rejection",
        )

    log_audit(
        db,
        action=f"admin_payment_{payload.status}",
        entity_type="payment",
        entity_id=payment.id,
        actor=admin,
        company_id=payment.company_id,
        reason=payload.admin_notes,
        ip_address=_ip(request),
        previous_value={"payment_state": prev_state},
        new_value={"payment_state": payment.payment_state},
    )
    db.commit()
    return {
        "id": payment.id,
        "status": payment.status,
        "payment_state": payment.payment_state,
        "invoice_id": payment.invoice_id,
        "invoice_status": payment.invoice_status,
        "invoice_number": invoice.invoice_number if invoice else None,
    }


@router.post("/payments/{payment_id}/refund")
def admin_initiate_refund(
    payment_id: str,
    payload: AdminRefundIn,
    request: Request,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    payment = db.get(Payment, payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found.")
    company = db.get(Company, payment.company_id)
    if payment.provider == "demo" or (company and company.is_demo):
        raise HTTPException(
            status_code=400,
            detail="Demo transactions cannot trigger real refunds or live Razorpay refunds.",
        )
    if payment.payment_state != PaymentState.PAYMENT_VERIFIED.value:
        raise HTTPException(status_code=400, detail="Only verified payments can be refunded.")

    gateway_result = None
    if payment.provider == "razorpay" and payment.razorpay_payment_id:
        amount_paise = int(payload.amount_inr * 100) if payload.amount_inr else None
        try:
            gateway_result = initiate_razorpay_refund(
                payment_id=payment.razorpay_payment_id,
                amount_paise=amount_paise,
                notes={"reason": payload.reason, "admin_email": admin.email},
            )
        except RazorpayNotConfiguredError as exc:
            raise HTTPException(status_code=503, detail=str(exc))
        except RazorpayGatewayError as exc:
            raise HTTPException(status_code=502, detail=str(exc))

    revoke_refunded_payment(
        db,
        payment,
        reason=payload.reason,
        actor=admin,
        source="admin_razorpay_refund" if gateway_result else "admin_manual_refund",
    )
    log_audit(
        db,
        action="admin_refund_initiated",
        entity_type="payment",
        entity_id=payment.id,
        actor=admin,
        company_id=payment.company_id,
        reason=payload.reason,
        ip_address=_ip(request),
        new_value={"gateway_refund_id": gateway_result.get("id") if gateway_result else "manual"},
    )
    db.commit()
    return {"id": payment.id, "payment_state": payment.payment_state, "gateway_refund": gateway_result}


# --- E. Invoices ---
@router.post("/payments/{payment_id}/retry-invoice")
def admin_retry_invoice(
    payment_id: str,
    request: Request,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    payment = db.get(Payment, payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found.")
    if payment.payment_state != PaymentState.PAYMENT_VERIFIED.value:
        raise HTTPException(status_code=400, detail="Invoice can only be generated for verified payments.")
    inv = generate_saas_invoice_for_payment(db, payment)
    log_audit(
        db,
        action="admin_invoice_retried",
        entity_type="saas_invoice",
        entity_id=inv.id,
        actor=admin,
        company_id=payment.company_id,
        ip_address=_ip(request),
        details={"invoice_number": inv.invoice_number},
    )
    db.commit()
    return {"id": inv.id, "invoice_number": inv.invoice_number, "invoice_status": payment.invoice_status}


@router.get("/invoices")
def admin_list_invoices(
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    rows = db.query(SaasInvoice).order_by(SaasInvoice.issued_at.desc()).all()
    return [
        {
            "id": i.id,
            "invoice_number": i.invoice_number,
            "company_id": i.company_id,
            "buyer_name": i.buyer_name,
            "buyer_state": i.buyer_state,
            "buyer_gstin": i.buyer_gstin,
            "package_description": i.package_description,
            "tax_mode": i.tax_mode,
            "taxable_amount": float(i.taxable_amount),
            "cgst_amount": float(i.cgst_amount),
            "sgst_amount": float(i.sgst_amount),
            "igst_amount": float(i.igst_amount),
            "total_amount": float(i.total_amount),
            "payment_status": i.payment_status,
            "payment_reference": i.payment_reference,
            "razorpay_order_id": i.razorpay_order_id,
            "razorpay_payment_id": i.razorpay_payment_id,
            "issued_at": i.issued_at.isoformat(),
        }
        for i in rows
    ]


@router.get("/invoices/{invoice_id}/pdf")
def admin_download_invoice_pdf(
    invoice_id: str,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    inv = db.get(SaasInvoice, invoice_id)
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found.")
    pdf_bytes = render_saas_invoice_pdf(inv)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{inv.invoice_number}.pdf"'},
    )


# --- F. User & Staff Directory ---
@router.get("/users")
def admin_list_users(
    search: str = Query(default=""),
    role: str = Query(default=""),
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    q = db.query(User)
    if role:
        q = q.filter(User.role_name == role)
    if search.strip():
        like = f"%{search.strip()}%"
        q = q.filter(or_(User.full_name.ilike(like), User.email.ilike(like), User.phone.ilike(like)))
    rows = q.order_by(User.created_at.desc()).limit(250).all()
    comp_map = {c.id: c.name for c in db.query(Company).all()}
    return [
        {
            "id": u.id,
            "full_name": u.full_name,
            "email": u.email,
            "phone": u.phone,
            "role_name": u.role_name,
            "company_id": u.company_id,
            "company_name": comp_map.get(u.company_id, "Platform") if u.company_id else "Platform",
            "is_active": u.is_active,
            "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
            "created_at": u.created_at.isoformat(),
        }
        for u in rows
    ]


@router.patch("/users/{user_id}")
def admin_update_user(
    user_id: str,
    payload: AdminUserUpdateIn,
    request: Request,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    if user.id == admin.id and payload.is_active is False:
        raise HTTPException(status_code=400, detail="Cannot deactivate your own Super Admin account.")
    prev = {"is_active": user.is_active, "full_name": user.full_name}
    if payload.is_active is not None:
        user.is_active = payload.is_active
        if not payload.is_active:
            user.token_version = (user.token_version or 1) + 1
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        user.phone = payload.phone.strip()
    log_audit(
        db,
        action="admin_user_updated",
        entity_type="user",
        entity_id=user.id,
        actor=admin,
        company_id=user.company_id,
        reason=payload.reason,
        ip_address=_ip(request),
        previous_value=prev,
        new_value={"is_active": user.is_active, "full_name": user.full_name},
    )
    db.commit()
    return {"id": user.id, "is_active": user.is_active}


@router.post("/users/{user_id}/reset-password")
def admin_reset_user_password(
    user_id: str,
    payload: AdminUserResetPasswordIn,
    request: Request,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    user.password_hash = hash_password(payload.new_password)
    user.token_version = (user.token_version or 1) + 1  # Revoke all old tokens
    log_audit(
        db,
        action="admin_user_password_reset",
        entity_type="user",
        entity_id=user.id,
        actor=admin,
        company_id=user.company_id,
        reason=payload.reason,
        ip_address=_ip(request),
    )
    db.commit()
    return {"message": "Password reset and existing sessions revoked."}


# --- G. Support Management ---
@router.get("/tickets")
def admin_list_tickets(
    status_filter: str = Query(default=""),
    priority: str = Query(default=""),
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    q = db.query(SupportTicket)
    if status_filter:
        q = q.filter(SupportTicket.status == status_filter)
    if priority:
        q = q.filter(SupportTicket.priority == priority)
    rows = q.order_by(SupportTicket.created_at.desc()).all()
    comp_map = {c.id: c.name for c in db.query(Company).all()}
    return [
        {
            "id": t.id,
            "company_id": t.company_id,
            "company_name": comp_map.get(t.company_id, ""),
            "subject": t.subject,
            "message": t.message,
            "priority": t.priority,
            "status": t.status,
            "assigned_to_id": t.assigned_to_id,
            "internal_notes": t.internal_notes,
            "admin_reply": t.admin_reply,
            "created_at": t.created_at.isoformat(),
        }
        for t in rows
    ]


@router.patch("/tickets/{ticket_id}")
def admin_manage_ticket(
    ticket_id: str,
    payload: AdminTicketManageIn,
    request: Request,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    t = db.get(SupportTicket, ticket_id)
    if not t:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    prev = {"status": t.status, "priority": t.priority}
    if payload.status is not None and payload.status in {"open", "pending", "resolved", "closed"}:
        t.status = payload.status
    if payload.priority is not None and payload.priority in {"low", "normal", "high", "urgent"}:
        t.priority = payload.priority
    if payload.assigned_to_id is not None:
        t.assigned_to_id = payload.assigned_to_id or None
    if payload.internal_notes is not None:
        t.internal_notes = payload.internal_notes
    if payload.admin_reply is not None:
        t.admin_reply = payload.admin_reply
    log_audit(
        db,
        action="admin_ticket_updated",
        entity_type="support_ticket",
        entity_id=t.id,
        actor=admin,
        company_id=t.company_id,
        ip_address=_ip(request),
        previous_value=prev,
        new_value={"status": t.status, "priority": t.priority},
    )
    db.commit()
    return {"id": t.id, "status": t.status, "priority": t.priority}


# --- H. Platform Settings (never exposes secret keys!) ---
@router.get("/settings")
def get_platform_settings(
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    rows = db.query(PlatformSetting).all()
    safe = {}
    for r in rows:
        safe[r.key] = {"value_json": r.value_json, "description": r.description}
    return safe


@router.put("/settings/{key}")
def update_platform_setting(
    key: str,
    payload: AdminSettingUpdateIn,
    request: Request,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    # Prevent saving plaintext secret keys into platform_settings JSON
    forbidden = {"razorpay_key_secret", "razorpay_webhook_secret", "secret_key", "supabase_service_role_key"}
    lowered_keys = {str(k).lower() for k in (payload.value_json or {}).keys()}
    if lowered_keys & forbidden:
        raise HTTPException(
            status_code=400,
            detail="Secret keys must be stored in environment variables, never in platform settings.",
        )

    row = db.get(PlatformSetting, key)
    prev = row.value_json if row else {}
    if not row:
        row = PlatformSetting(key=key, value_json=payload.value_json, description=payload.description or "")
        db.add(row)
    else:
        row.value_json = payload.value_json
        if payload.description is not None:
            row.description = payload.description
    log_audit(
        db,
        action="admin_setting_updated",
        entity_type="platform_setting",
        entity_id=key,
        actor=admin,
        ip_address=_ip(request),
        previous_value=prev,
        new_value=payload.value_json,
    )
    db.commit()
    return {"key": key, "value_json": row.value_json}


# --- I. Immutable Audit Logs (read-only; no edit/delete endpoints exist) ---
@router.get("/audit-logs")
def admin_audit_logs(
    action: str = Query(default=""),
    limit: int = Query(default=100, ge=1, le=300),
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    q = db.query(AuditLog)
    if action.strip():
        q = q.filter(AuditLog.action.ilike(f"%{action.strip()}%"))
    rows = q.order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [
        {
            "id": l.id,
            "company_id": l.company_id,
            "actor_email": l.actor_email,
            "actor_role": l.actor_role,
            "action": l.action,
            "entity_type": l.entity_type,
            "entity_id": l.entity_id,
            "reason": l.reason,
            "ip_address": l.ip_address,
            "previous_value": l.previous_value,
            "new_value": l.new_value,
            "details": l.details,
            "created_at": l.created_at.isoformat(),
        }
        for l in rows
    ]
