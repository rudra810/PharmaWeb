from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import TenantContext, require_roles, require_tenant_user
from app.core.entitlements import get_company_entitlements, require_entitlement
from app.core.security import hash_password, utcnow
from app.core.storage import LocalStorageProvider, get_storage
from app.models import (
    AuditLog,
    Company,
    DrugLicence,
    Medicine,
    MedicineBatch,
    PharmacyBranch,
    PharmacyWebsite,
    Purchase,
    RegisteredPharmacist,
    Role,
    RoleName,
    Sale,
    Subscription,
    User,
)
from app.schemas.common import (
    BranchUpdate,
    DrugLicenceIn,
    PharmacistIn,
    StaffCreateIn,
    StaffUpdateIn,
)
from app.services.audit import log_audit
from app.services.compliance import evaluate_compliance

router = APIRouter(prefix="/pharmacy", tags=["Pharmacy & Compliance"])


def _get_branch(db: Session, ctx: TenantContext) -> PharmacyBranch:
    branch = (
        db.query(PharmacyBranch)
        .filter(PharmacyBranch.id == ctx.branch_id, PharmacyBranch.company_id == ctx.company_id)
        .first()
    )
    if not branch:
        raise HTTPException(status_code=404, detail="Pharmacy branch not found.")
    return branch


@router.get("/overview", dependencies=[Depends(require_entitlement("dashboard"))])
def dashboard_overview(
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    branch = _get_branch(db, ctx)
    today = date.today()
    near_expiry_cutoff = today + timedelta(days=90)
    now_utc = utcnow()
    day_start = datetime(now_utc.year, now_utc.month, now_utc.day, tzinfo=timezone.utc)
    month_start = datetime(now_utc.year, now_utc.month, 1, tzinfo=timezone.utc)

    total_products = (
        db.query(func.count(Medicine.id))
        .filter(Medicine.company_id == ctx.company_id, Medicine.is_archived.is_(False))
        .scalar()
        or 0
    )

    batches = (
        db.query(MedicineBatch)
        .filter(
            MedicineBatch.company_id == ctx.company_id,
            MedicineBatch.branch_id == branch.id,
            MedicineBatch.is_archived.is_(False),
        )
        .all()
    )

    available_units = sum(b.available_qty for b in batches if b.expiry_date >= today)
    expired_batches = sum(1 for b in batches if b.expiry_date < today and b.available_qty > 0)
    near_expiry_batches = sum(
        1 for b in batches if today <= b.expiry_date <= near_expiry_cutoff and b.available_qty > 0
    )
    low_stock_batches = sum(
        1 for b in batches if b.expiry_date >= today and 0 <= b.available_qty <= b.min_stock_threshold
    )

    today_sales_sum = (
        db.query(func.coalesce(func.sum(Sale.grand_total), 0))
        .filter(
            Sale.company_id == ctx.company_id,
            Sale.branch_id == branch.id,
            Sale.status != "cancelled",
            Sale.created_at >= day_start,
        )
        .scalar()
    )
    month_sales_sum = (
        db.query(func.coalesce(func.sum(Sale.grand_total), 0))
        .filter(
            Sale.company_id == ctx.company_id,
            Sale.branch_id == branch.id,
            Sale.status != "cancelled",
            Sale.created_at >= month_start,
        )
        .scalar()
    )

    recent_sales = (
        db.query(Sale)
        .filter(Sale.company_id == ctx.company_id, Sale.branch_id == branch.id)
        .order_by(Sale.created_at.desc())
        .limit(6)
        .all()
    )
    recent_purchases = (
        db.query(Purchase)
        .filter(Purchase.company_id == ctx.company_id, Purchase.branch_id == branch.id)
        .order_by(Purchase.created_at.desc())
        .limit(5)
        .all()
    )

    # 7-day sales trend
    trend = []
    for offset in range(6, -1, -1):
        d = today - timedelta(days=offset)
        d_start = datetime(d.year, d.month, d.day, tzinfo=timezone.utc)
        d_end = d_start + timedelta(days=1)
        val = (
            db.query(func.coalesce(func.sum(Sale.grand_total), 0))
            .filter(
                Sale.company_id == ctx.company_id,
                Sale.branch_id == branch.id,
                Sale.status != "cancelled",
                Sale.created_at >= d_start,
                Sale.created_at < d_end,
            )
            .scalar()
        )
        trend.append({"date": d.strftime("%d %b"), "sales": float(val or 0)})

    website = db.query(PharmacyWebsite).filter(PharmacyWebsite.branch_id == branch.id).first()
    company = db.get(Company, ctx.company_id)
    sub = (
        db.query(Subscription)
        .filter(Subscription.company_id == ctx.company_id)
        .order_by(Subscription.created_at.desc())
        .first()
    )
    compliance = evaluate_compliance(db, branch)

    return {
        "kpis": {
            "total_products": total_products,
            "available_stock_units": available_units,
            "low_stock_count": low_stock_batches,
            "near_expiry_count": near_expiry_batches,
            "expired_batch_count": expired_batches,
            "today_sales": float(Decimal(str(today_sales_sum or 0))),
            "monthly_sales": float(Decimal(str(month_sales_sum or 0))),
        },
        "sales_trend": trend,
        "recent_invoices": [
            {
                "id": s.id,
                "invoice_number": s.invoice_number,
                "customer_name": s.customer_name,
                "grand_total": float(s.grand_total),
                "payment_method": s.payment_method,
                "status": s.status,
                "created_at": s.created_at.isoformat(),
            }
            for s in recent_sales
        ],
        "recent_purchases": [
            {
                "id": p.id,
                "supplier_invoice_no": p.supplier_invoice_no,
                "supplier_name": p.supplier.name if p.supplier else "Direct Purchase",
                "total_amount": float(p.total_amount),
                "purchase_date": p.purchase_date.isoformat(),
                "payment_status": p.payment_status,
            }
            for p in recent_purchases
        ],
        "website": {
            "slug": website.slug if website else branch.slug,
            "is_published": website.is_published if website else False,
            "theme": website.theme if website else "emerald_clinical",
            "last_stock_published_at": (
                website.last_stock_published_at.isoformat()
                if website and website.last_stock_published_at
                else None
            ),
        },
        "company": {
            "is_demo": bool(company.is_demo) if company else False,
            "name": company.name if company else branch.name,
        },
        "subscription": {
            "product_type": sub.product_type if sub else "monthly_subscription",
            "status": sub.status if sub else "trial",
            "payment_state": sub.payment_state if sub else "UNPAID",
            "price_inr": float(sub.price_inr) if sub else 499.0,
            "staff_limit": sub.staff_limit if sub else 3,
            "branch_limit": sub.branch_limit if sub else 1,
            "starts_at": sub.starts_at.isoformat() if sub and sub.starts_at else None,
            "activated_at": sub.activated_at.isoformat() if sub and sub.activated_at else None,
            "expires_at": sub.expires_at.isoformat() if sub and sub.expires_at else None,
            "auto_renew": bool(sub.auto_renew) if sub else False,
        },
        "compliance": {
            "overall_status": compliance["overall_status"],
            "score_percent": compliance["score_percent"],
            "stock_update_overdue": compliance["stock_update_overdue"],
            "information_missing_count": compliance["information_missing_count"],
            "documents_pending_verification": compliance["documents_pending_verification"],
            "expiring_licences": compliance["expiring_licences"],
            "expired_licences": compliance["expired_licences"],
        },
        "entitlements": get_company_entitlements(db, ctx.company_id),
    }


@router.get("/profile", dependencies=[Depends(require_entitlement("pharmacy_details"))])
def get_profile(
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    branch = _get_branch(db, ctx)
    company = db.get(Company, ctx.company_id)
    return {
        "company": {
            "id": company.id,
            "name": company.name,
            "legal_name": company.legal_name,
            "slug": company.slug,
            "owner_name": company.owner_name,
            "email": company.email,
            "phone": company.phone,
            "gstin": company.gstin,
            "state": company.state,
            "status": company.status,
            "plan_type": company.plan_type,
        },
        "branch": {
            "id": branch.id,
            "name": branch.name,
            "code": branch.code,
            "slug": branch.slug,
            "address_line1": branch.address_line1,
            "address_line2": branch.address_line2,
            "city": branch.city,
            "district": branch.district,
            "state": branch.state,
            "pincode": branch.pincode,
            "phone": branch.phone,
            "email": branch.email,
            "whatsapp_number": branch.whatsapp_number,
            "opening_hours": branch.opening_hours,
            "map_url": branch.map_url,
            "latitude": branch.latitude,
            "longitude": branch.longitude,
            "gstin": branch.gstin,
            "pan_number": branch.pan_number,
            "business_type": branch.business_type,
            "licence_classification": branch.licence_classification,
            "invoice_prefix": branch.invoice_prefix,
            "stock_update_reminder_days": branch.stock_update_reminder_days,
        },
    }


@router.put("/profile", dependencies=[Depends(require_entitlement("pharmacy_details"))])
def update_profile(
    payload: BranchUpdate,
    ctx: TenantContext = Depends(
        require_roles(RoleName.PHARMACY_OWNER, RoleName.PHARMACIST)
    ),
    db: Session = Depends(get_db),
):
    branch = _get_branch(db, ctx)
    company = db.get(Company, ctx.company_id)
    updates = payload.model_dump(exclude_unset=True)
    for k, v in updates.items():
        setattr(branch, k, v.strip() if isinstance(v, str) else v)
    if "name" in updates and updates["name"]:
        company.name = updates["name"].strip()
    if "gstin" in updates and updates["gstin"] is not None:
        company.gstin = updates["gstin"].strip()
    if "phone" in updates and updates["phone"] is not None:
        company.phone = updates["phone"].strip()
    if "state" in updates and updates["state"] is not None:
        company.state = updates["state"].strip()

    log_audit(
        db,
        action="pharmacy_profile_updated",
        entity_type="branch",
        entity_id=branch.id,
        actor=ctx.user,
        details={"updated_fields": sorted(updates.keys())},
    )
    db.commit()
    return get_profile(ctx, db)


# --- Drug Licences ---
@router.get("/licences", dependencies=[Depends(require_entitlement("pharmacy_details"))])
def list_licences(
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    items = (
        db.query(DrugLicence)
        .filter(DrugLicence.company_id == ctx.company_id, DrugLicence.branch_id == ctx.branch_id)
        .order_by(DrugLicence.created_at.desc())
        .all()
    )
    return [
        {
            "id": l.id,
            "licence_type": l.licence_type,
            "licence_number": l.licence_number,
            "holder_name": l.holder_name,
            "issuing_authority": l.issuing_authority,
            "issued_date": l.issued_date.isoformat() if l.issued_date else None,
            "valid_until": l.valid_until.isoformat() if l.valid_until else None,
            "document_filename": l.document_filename,
            "has_document": bool(l.document_key),
            "verification_status": l.verification_status,
            "verification_notes": l.verification_notes,
            "display_on_public_site": l.display_on_public_site,
            "updated_at": l.updated_at.isoformat(),
        }
        for l in items
    ]


@router.post("/licences", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_entitlement("pharmacy_details"))])
def create_licence(
    payload: DrugLicenceIn,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER, RoleName.PHARMACIST)),
    db: Session = Depends(get_db),
):
    lic = DrugLicence(
        company_id=ctx.company_id,
        branch_id=ctx.branch_id,
        **payload.model_dump(),
        verification_status="pending",
    )
    db.add(lic)
    db.flush()
    log_audit(
        db,
        action="licence_added",
        entity_type="drug_licence",
        entity_id=lic.id,
        actor=ctx.user,
        details={"licence_number": lic.licence_number, "licence_type": lic.licence_type},
    )
    db.commit()
    return {"id": lic.id, "licence_number": lic.licence_number, "verification_status": lic.verification_status}


@router.put("/licences/{licence_id}", dependencies=[Depends(require_entitlement("pharmacy_details"))])
def update_licence(
    licence_id: str,
    payload: DrugLicenceIn,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER, RoleName.PHARMACIST)),
    db: Session = Depends(get_db),
):
    lic = (
        db.query(DrugLicence)
        .filter(DrugLicence.id == licence_id, DrugLicence.company_id == ctx.company_id)
        .first()
    )
    if not lic:
        raise HTTPException(status_code=404, detail="Drug licence not found.")
    for k, v in payload.model_dump().items():
        setattr(lic, k, v)
    lic.verification_status = "pending"
    log_audit(
        db,
        action="licence_updated",
        entity_type="drug_licence",
        entity_id=lic.id,
        actor=ctx.user,
        details={"licence_number": lic.licence_number},
    )
    db.commit()
    return {"message": "Licence updated.", "id": lic.id}


@router.delete("/licences/{licence_id}", dependencies=[Depends(require_entitlement("pharmacy_details"))])
def delete_licence(
    licence_id: str,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER)),
    db: Session = Depends(get_db),
):
    lic = (
        db.query(DrugLicence)
        .filter(DrugLicence.id == licence_id, DrugLicence.company_id == ctx.company_id)
        .first()
    )
    if not lic:
        raise HTTPException(status_code=404, detail="Drug licence not found.")
    log_audit(
        db,
        action="licence_deleted",
        entity_type="drug_licence",
        entity_id=lic.id,
        actor=ctx.user,
        details={"licence_number": lic.licence_number},
    )
    db.delete(lic)
    db.commit()
    return {"message": "Licence deleted."}


@router.post("/licences/{licence_id}/document", dependencies=[Depends(require_entitlement("pharmacy_details"))])
async def upload_licence_document(
    licence_id: str,
    file: UploadFile = File(...),
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER, RoleName.PHARMACIST)),
    db: Session = Depends(get_db),
):
    lic = (
        db.query(DrugLicence)
        .filter(DrugLicence.id == licence_id, DrugLicence.company_id == ctx.company_id)
        .first()
    )
    if not lic:
        raise HTTPException(status_code=404, detail="Drug licence not found.")
    storage = get_storage()
    key, _ = await storage.save(file, folder="licences", company_id=ctx.company_id, public=False)
    lic.document_key = key
    lic.document_filename = (file.filename or "licence-document")[:180]
    lic.verification_status = "pending"
    log_audit(
        db,
        action="licence_document_uploaded",
        entity_type="drug_licence",
        entity_id=lic.id,
        actor=ctx.user,
        details={"filename": lic.document_filename},
    )
    db.commit()
    return {"message": "Private licence document uploaded.", "filename": lic.document_filename}


@router.get("/licences/{licence_id}/document", dependencies=[Depends(require_entitlement("pharmacy_details"))])
def download_licence_document(
    licence_id: str,
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    lic = (
        db.query(DrugLicence)
        .filter(DrugLicence.id == licence_id, DrugLicence.company_id == ctx.company_id)
        .first()
    )
    if not lic or not lic.document_key:
        raise HTTPException(status_code=404, detail="Document not found.")
    storage = get_storage()
    if isinstance(storage, LocalStorageProvider):
        path = storage.resolve_path(lic.document_key)
        if not path.exists():
            raise HTTPException(status_code=404, detail="Stored file missing.")
        return FileResponse(path, filename=lic.document_filename or path.name)
    raise HTTPException(status_code=501, detail="Download through signed Supabase Storage URL.")


# --- Registered Pharmacists ---
@router.get("/pharmacists", dependencies=[Depends(require_entitlement("pharmacy_details"))])
def list_pharmacists(
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    items = (
        db.query(RegisteredPharmacist)
        .filter(
            RegisteredPharmacist.company_id == ctx.company_id,
            RegisteredPharmacist.branch_id == ctx.branch_id,
        )
        .order_by(RegisteredPharmacist.is_primary.desc(), RegisteredPharmacist.created_at.desc())
        .all()
    )
    return [
        {
            "id": p.id,
            "full_name": p.full_name,
            "registration_number": p.registration_number,
            "council_name": p.council_name,
            "qualification": p.qualification,
            "valid_until": p.valid_until.isoformat() if p.valid_until else None,
            "photo_url": p.photo_url,
            "verification_status": p.verification_status,
            "is_primary": p.is_primary,
            "display_on_public_site": p.display_on_public_site,
            "updated_at": p.updated_at.isoformat(),
        }
        for p in items
    ]


@router.post("/pharmacists", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_entitlement("pharmacy_details"))])
def create_pharmacist(
    payload: PharmacistIn,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER, RoleName.PHARMACIST)),
    db: Session = Depends(get_db),
):
    pharm = RegisteredPharmacist(
        company_id=ctx.company_id,
        branch_id=ctx.branch_id,
        **payload.model_dump(),
        verification_status="pending",
    )
    db.add(pharm)
    db.flush()
    log_audit(
        db,
        action="pharmacist_added",
        entity_type="pharmacist",
        entity_id=pharm.id,
        actor=ctx.user,
        details={"full_name": pharm.full_name, "registration_number": pharm.registration_number},
    )
    db.commit()
    return {"id": pharm.id, "full_name": pharm.full_name, "registration_number": pharm.registration_number}


@router.put("/pharmacists/{pharmacist_id}", dependencies=[Depends(require_entitlement("pharmacy_details"))])
def update_pharmacist(
    pharmacist_id: str,
    payload: PharmacistIn,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER, RoleName.PHARMACIST)),
    db: Session = Depends(get_db),
):
    pharm = (
        db.query(RegisteredPharmacist)
        .filter(
            RegisteredPharmacist.id == pharmacist_id,
            RegisteredPharmacist.company_id == ctx.company_id,
        )
        .first()
    )
    if not pharm:
        raise HTTPException(status_code=404, detail="Registered pharmacist not found.")
    for k, v in payload.model_dump().items():
        setattr(pharm, k, v)
    log_audit(
        db,
        action="pharmacist_updated",
        entity_type="pharmacist",
        entity_id=pharm.id,
        actor=ctx.user,
        details={"full_name": pharm.full_name},
    )
    db.commit()
    return {"message": "Pharmacist updated.", "id": pharm.id}


@router.delete("/pharmacists/{pharmacist_id}", dependencies=[Depends(require_entitlement("pharmacy_details"))])
def delete_pharmacist(
    pharmacist_id: str,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER)),
    db: Session = Depends(get_db),
):
    pharm = (
        db.query(RegisteredPharmacist)
        .filter(
            RegisteredPharmacist.id == pharmacist_id,
            RegisteredPharmacist.company_id == ctx.company_id,
        )
        .first()
    )
    if not pharm:
        raise HTTPException(status_code=404, detail="Pharmacist not found.")
    log_audit(
        db,
        action="pharmacist_deleted",
        entity_type="pharmacist",
        entity_id=pharm.id,
        actor=ctx.user,
        details={"full_name": pharm.full_name},
    )
    db.delete(pharm)
    db.commit()
    return {"message": "Pharmacist deleted."}


@router.post("/pharmacists/{pharmacist_id}/photo", dependencies=[Depends(require_entitlement("pharmacy_details"))])
async def upload_pharmacist_photo(
    pharmacist_id: str,
    file: UploadFile = File(...),
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER, RoleName.PHARMACIST)),
    db: Session = Depends(get_db),
):
    pharm = (
        db.query(RegisteredPharmacist)
        .filter(
            RegisteredPharmacist.id == pharmacist_id,
            RegisteredPharmacist.company_id == ctx.company_id,
        )
        .first()
    )
    if not pharm:
        raise HTTPException(status_code=404, detail="Pharmacist not found.")
    storage = get_storage()
    _, url = await storage.save(file, folder="pharmacists", company_id=ctx.company_id, public=True)
    pharm.photo_url = url
    log_audit(
        db,
        action="pharmacist_photo_uploaded",
        entity_type="pharmacist",
        entity_id=pharm.id,
        actor=ctx.user,
    )
    db.commit()
    return {"photo_url": url}


# --- Compliance ---
@router.get("/compliance", dependencies=[Depends(require_entitlement("pharmacy_details"))])
def get_compliance(
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    branch = _get_branch(db, ctx)
    return evaluate_compliance(db, branch)


# --- Staff Management ---
@router.get("/staff", dependencies=[Depends(require_entitlement("staff_management"))])
def list_staff(
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    users = (
        db.query(User)
        .filter(User.company_id == ctx.company_id)
        .order_by(User.created_at.asc())
        .all()
    )
    sub = (
        db.query(Subscription)
        .filter(Subscription.company_id == ctx.company_id)
        .order_by(Subscription.created_at.desc())
        .first()
    )
    staff_limit = sub.staff_limit if sub else 3
    active_staff = sum(1 for u in users if u.is_active)
    return {
        "staff_limit": staff_limit,
        "active_count": active_staff,
        "items": [
            {
                "id": u.id,
                "full_name": u.full_name,
                "email": u.email,
                "phone": u.phone,
                "role_name": u.role_name,
                "is_active": u.is_active,
                "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
                "created_at": u.created_at.isoformat(),
            }
            for u in users
        ],
    }


@router.post("/staff", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_entitlement("staff_management"))])
def create_staff(
    payload: StaffCreateIn,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER)),
    db: Session = Depends(get_db),
):
    if payload.role_name not in {RoleName.PHARMACIST.value, RoleName.PHARMACY_STAFF.value}:
        raise HTTPException(status_code=400, detail="Staff role must be pharmacist or pharmacy_staff.")

    sub = (
        db.query(Subscription)
        .filter(Subscription.company_id == ctx.company_id)
        .order_by(Subscription.created_at.desc())
        .first()
    )
    staff_limit = sub.staff_limit if sub else 3
    active_count = (
        db.query(func.count(User.id))
        .filter(
            User.company_id == ctx.company_id,
            User.is_active.is_(True),
            User.role_name != RoleName.PHARMACY_OWNER.value,
        )
        .scalar()
        or 0
    )
    if active_count >= staff_limit:
        raise HTTPException(
            status_code=400,
            detail=f"Staff account limit ({staff_limit}) reached for your current plan. Upgrade or contact support.",
        )

    email = payload.email.lower().strip()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=400, detail="Email is already in use.")

    role = db.query(Role).filter(Role.name == payload.role_name).first()
    member = User(
        company_id=ctx.company_id,
        branch_id=ctx.branch_id,
        role_id=role.id,
        role_name=role.name,
        full_name=payload.full_name.strip(),
        email=email,
        phone=payload.phone.strip(),
        password_hash=hash_password(payload.password),
        is_active=True,
    )
    db.add(member)
    db.flush()
    log_audit(
        db,
        action="staff_added",
        entity_type="user",
        entity_id=member.id,
        actor=ctx.user,
        details={"email": email, "role": role.name},
    )
    db.commit()
    return {"id": member.id, "email": member.email, "role_name": member.role_name}


@router.put("/staff/{user_id}", dependencies=[Depends(require_entitlement("staff_management"))])
def update_staff(
    user_id: str,
    payload: StaffUpdateIn,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER)),
    db: Session = Depends(get_db),
):
    member = (
        db.query(User)
        .filter(User.id == user_id, User.company_id == ctx.company_id)
        .first()
    )
    if not member:
        raise HTTPException(status_code=404, detail="Staff member not found.")
    if member.role_name == RoleName.PHARMACY_OWNER.value and payload.is_active is False:
        raise HTTPException(status_code=400, detail="Cannot deactivate the pharmacy owner account.")
    if payload.full_name is not None:
        member.full_name = payload.full_name.strip()
    if payload.phone is not None:
        member.phone = payload.phone.strip()
    if payload.is_active is not None:
        member.is_active = payload.is_active
    if payload.role_name is not None and payload.role_name in {
        RoleName.PHARMACIST.value,
        RoleName.PHARMACY_STAFF.value,
    }:
        role = db.query(Role).filter(Role.name == payload.role_name).first()
        member.role_id = role.id
        member.role_name = role.name
    log_audit(
        db,
        action="staff_updated",
        entity_type="user",
        entity_id=member.id,
        actor=ctx.user,
        details=payload.model_dump(exclude_unset=True),
    )
    db.commit()
    return {"message": "Staff member updated."}


@router.get("/audit-logs", dependencies=[Depends(require_entitlement("pharmacy_details"))])
def tenant_audit_logs(
    limit: int = 50,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER, RoleName.PHARMACIST)),
    db: Session = Depends(get_db),
):
    logs = (
        db.query(AuditLog)
        .filter(AuditLog.company_id == ctx.company_id)
        .order_by(AuditLog.created_at.desc())
        .limit(min(limit, 200))
        .all()
    )
    return [
        {
            "id": l.id,
            "action": l.action,
            "entity_type": l.entity_type,
            "entity_id": l.entity_id,
            "actor_email": l.actor_email,
            "actor_role": l.actor_role,
            "details": l.details,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]
