from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import TenantContext, require_roles, require_tenant_user
from app.core.entitlements import require_entitlement
from app.core.security import utcnow
from app.models import (
    Company,
    DrugLicence,
    Medicine,
    MedicineBatch,
    PharmacyBranch,
    PharmacyWebsite,
    PlatformSetting,
    QRCodeRecord,
    RegisteredPharmacist,
    RoleName,
    StockPublication,
)
from app.schemas.common import WebsiteUpdateIn
from app.services.audit import log_audit
from app.services.qr_service import generate_qr_png_bytes, generate_qr_svg
from app.services.slug import slugify
from app.services.website_export import build_static_website_zip

router = APIRouter(tags=["Website Generator & Public Pages"])
settings = get_settings()

VALID_THEMES = {"emerald_clinical", "modern_forest", "clean_minimal"}


def _build_public_medicines(db: Session, company_id: str, branch_id: str, show_prices: bool = False) -> list[dict]:
    today = date.today()
    meds = (
        db.query(Medicine)
        .filter(
            Medicine.company_id == company_id,
            Medicine.is_archived.is_(False),
            Medicine.show_on_public_site.is_(True),
        )
        .order_by(Medicine.brand_name.asc())
        .all()
    )
    items = []
    for m in meds:
        usable_batches = (
            db.query(MedicineBatch)
            .filter(
                MedicineBatch.branch_id == branch_id,
                MedicineBatch.medicine_id == m.id,
                MedicineBatch.is_archived.is_(False),
                MedicineBatch.expiry_date >= today,
                MedicineBatch.available_qty > 0,
            )
            .order_by(MedicineBatch.expiry_date.asc())
            .all()
        )
        in_stock = len(usable_batches) > 0
        row = {
            "brand_name": m.brand_name,
            "generic_name": m.generic_name,
            "composition": m.composition,
            "manufacturer": m.manufacturer,
            "strength": m.strength,
            "dosage_form": m.dosage_form,
            "category": m.category,
            "in_stock": in_stock,
        }
        if show_prices and in_stock:
            row["indicative_mrp"] = float(usable_batches[0].mrp or usable_batches[0].selling_price)
        items.append(row)
    return items


def _serialize_website_public(
    db: Session, website: PharmacyWebsite, branch: PharmacyBranch, company: Company
) -> dict:
    licences = (
        db.query(DrugLicence)
        .filter(DrugLicence.branch_id == branch.id, DrugLicence.display_on_public_site.is_(True))
        .all()
    )
    pharmacists = (
        db.query(RegisteredPharmacist)
        .filter(
            RegisteredPharmacist.branch_id == branch.id,
            RegisteredPharmacist.display_on_public_site.is_(True),
        )
        .order_by(RegisteredPharmacist.is_primary.desc())
        .all()
    )
    public_meds = (
        _build_public_medicines(db, company.id, branch.id, show_prices=website.show_prices_public)
        if website.show_medicines
        else []
    )
    target_url = f"{settings.FRONTEND_URL.rstrip('/')}/p/{website.slug}"
    return {
        "slug": website.slug,
        "public_url": target_url,
        "theme": website.theme,
        "primary_color": website.primary_color,
        "pharmacy_name": branch.name or company.name,
        "tagline": website.tagline,
        "about_text": website.about_text,
        "seo_title": website.seo_title or f"{branch.name} | Pharmacy Information",
        "seo_description": website.seo_description,
        "address": {
            "line1": branch.address_line1,
            "line2": branch.address_line2,
            "city": branch.city,
            "district": branch.district,
            "state": branch.state,
            "pincode": branch.pincode,
        },
        "contact": {
            "phone": branch.phone or company.phone,
            "email": branch.email or company.email,
            "whatsapp": branch.whatsapp_number,
            "opening_hours": branch.opening_hours,
            "map_url": branch.map_url,
        },
        "licences": [
            {
                "licence_type": l.licence_type,
                "licence_number": l.licence_number,
                "holder_name": l.holder_name,
                "issuing_authority": l.issuing_authority,
                "valid_until": l.valid_until.isoformat() if l.valid_until else None,
            }
            for l in licences
        ],
        "pharmacists": [
            {
                "full_name": p.full_name,
                "registration_number": p.registration_number,
                "council_name": p.council_name,
                "qualification": p.qualification,
                "photo_url": p.photo_url,
            }
            for p in pharmacists
        ],
        "medicines": public_meds,
        "show_medicines": website.show_medicines,
        "custom_disclaimer": website.custom_disclaimer
        or (
            "Medicine availability displayed on this page is informational only and may change. "
            "This site does not accept online medicine orders, prescriptions, or delivery requests."
        ),
        "last_published_at": website.last_published_at.isoformat() if website.last_published_at else None,
        "last_stock_published_at": (
            website.last_stock_published_at.isoformat() if website.last_stock_published_at else None
        ),
        "qr_svg": generate_qr_svg(target_url),
    }


def _get_or_create_website(db: Session, ctx: TenantContext) -> tuple[PharmacyWebsite, PharmacyBranch, Company]:
    branch = db.get(PharmacyBranch, ctx.branch_id)
    company = db.get(Company, ctx.company_id)
    website = db.query(PharmacyWebsite).filter(PharmacyWebsite.branch_id == branch.id).first()
    if not website:
        website = PharmacyWebsite(
            company_id=company.id,
            branch_id=branch.id,
            slug=branch.slug,
            theme="emerald_clinical",
            is_published=True,
            last_published_at=utcnow(),
        )
        db.add(website)
        db.commit()
        db.refresh(website)
    return website, branch, company


@router.get("/website", dependencies=[Depends(require_entitlement("website_export"))])
def get_website_config(
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    website, branch, company = _get_or_create_website(db, ctx)
    target_url = f"{settings.FRONTEND_URL.rstrip('/')}/p/{website.slug}"
    publications = (
        db.query(StockPublication)
        .filter(StockPublication.branch_id == branch.id)
        .order_by(StockPublication.published_at.desc())
        .limit(10)
        .all()
    )
    return {
        "id": website.id,
        "slug": website.slug,
        "public_url": target_url,
        "theme": website.theme,
        "tagline": website.tagline,
        "about_text": website.about_text,
        "primary_color": website.primary_color,
        "show_medicines": website.show_medicines,
        "show_prices_public": website.show_prices_public,
        "custom_disclaimer": website.custom_disclaimer,
        "seo_title": website.seo_title,
        "seo_description": website.seo_description,
        "is_published": website.is_published,
        "last_published_at": website.last_published_at.isoformat() if website.last_published_at else None,
        "last_stock_published_at": (
            website.last_stock_published_at.isoformat() if website.last_stock_published_at else None
        ),
        "static_export_count": website.static_export_count,
        "qr_svg": generate_qr_svg(target_url),
        "preview": _serialize_website_public(db, website, branch, company),
        "recent_publications": [
            {
                "id": p.id,
                "medicine_count": p.medicine_count,
                "in_stock_count": p.in_stock_count,
                "notes": p.notes,
                "published_at": p.published_at.isoformat(),
            }
            for p in publications
        ],
    }


@router.put("/website", dependencies=[Depends(require_entitlement("website_management"))])
def update_website_config(
    payload: WebsiteUpdateIn,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER, RoleName.PHARMACIST)),
    db: Session = Depends(get_db),
):
    website, branch, company = _get_or_create_website(db, ctx)
    data = payload.model_dump(exclude_unset=True)
    if "slug" in data and data["slug"]:
        clean = slugify(data["slug"])
        conflict = (
            db.query(PharmacyWebsite)
            .filter(PharmacyWebsite.slug == clean, PharmacyWebsite.id != website.id)
            .first()
        )
        if conflict:
            raise HTTPException(status_code=400, detail="That public website URL slug is already taken.")
        website.slug = clean
        data.pop("slug")
    if "theme" in data and data["theme"] not in VALID_THEMES:
        raise HTTPException(status_code=400, detail=f"Invalid theme. Choose one of: {', '.join(sorted(VALID_THEMES))}")

    for k, v in data.items():
        setattr(website, k, v)
    website.last_published_at = utcnow()
    log_audit(
        db,
        action="website_updated",
        entity_type="website",
        entity_id=website.id,
        actor=ctx.user,
        details={"slug": website.slug, "theme": website.theme, "is_published": website.is_published},
    )
    db.commit()
    return get_website_config(ctx, db)


@router.post("/website/publish-stock", dependencies=[Depends(require_entitlement("website_management"))])
def publish_stock_snapshot(
    notes: str = "Manual stock availability update",
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER, RoleName.PHARMACIST)),
    db: Session = Depends(get_db),
):
    website, branch, company = _get_or_create_website(db, ctx)
    public_meds = _build_public_medicines(db, company.id, branch.id)
    in_stock_count = sum(1 for m in public_meds if m["in_stock"])
    now = utcnow()
    website.last_stock_published_at = now
    website.last_published_at = now
    website.is_published = True

    pub = StockPublication(
        company_id=company.id,
        branch_id=branch.id,
        medicine_count=len(public_meds),
        in_stock_count=in_stock_count,
        published_by_id=ctx.user.id,
        notes=notes[:250],
        published_at=now,
    )
    db.add(pub)
    log_audit(
        db,
        action="stock_published",
        entity_type="website",
        entity_id=website.id,
        actor=ctx.user,
        details={"medicine_count": len(public_meds), "in_stock_count": in_stock_count},
    )
    db.commit()
    return {
        "message": "Stock availability published to your public pharmacy website.",
        "medicine_count": len(public_meds),
        "in_stock_count": in_stock_count,
        "published_at": now.isoformat(),
    }


@router.get("/website/qr.png", dependencies=[Depends(require_entitlement("website_export"))])
def download_qr_png(
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    website, branch, company = _get_or_create_website(db, ctx)
    target_url = f"{settings.FRONTEND_URL.rstrip('/')}/p/{website.slug}"
    png_bytes = generate_qr_png_bytes(target_url)

    qr = db.query(QRCodeRecord).filter(QRCodeRecord.branch_id == branch.id).first()
    if not qr:
        qr = QRCodeRecord(
            company_id=company.id,
            branch_id=branch.id,
            target_url=target_url,
            svg_data=generate_qr_svg(target_url),
            download_count=1,
        )
        db.add(qr)
    else:
        qr.target_url = target_url
        qr.download_count += 1
    db.commit()

    return Response(
        content=png_bytes,
        media_type="image/png",
        headers={"Content-Disposition": f'attachment; filename="{website.slug}-qr.png"'},
    )


@router.get("/website/export-zip", dependencies=[Depends(require_entitlement("website_export"))])
def export_static_website_zip(
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER, RoleName.PHARMACIST)),
    db: Session = Depends(get_db),
):
    website, branch, company = _get_or_create_website(db, ctx)
    licences = db.query(DrugLicence).filter(DrugLicence.branch_id == branch.id).all()
    pharmacists = db.query(RegisteredPharmacist).filter(RegisteredPharmacist.branch_id == branch.id).all()
    public_meds = _build_public_medicines(db, company.id, branch.id, show_prices=False)
    target_url = f"{settings.FRONTEND_URL.rstrip('/')}/p/{website.slug}"

    zip_bytes = build_static_website_zip(
        company=company,
        branch=branch,
        website=website,
        licences=licences,
        pharmacists=pharmacists,
        public_medicines=public_meds,
        target_url=target_url,
    )
    website.static_export_count += 1
    log_audit(
        db,
        action="static_website_exported",
        entity_type="website",
        entity_id=website.id,
        actor=ctx.user,
        details={"slug": website.slug, "theme": website.theme},
    )
    db.commit()

    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{website.slug}-static-website.zip"'},
    )


# --- Public (Unauthenticated) Endpoints ---
@router.get("/public/p/{slug}")
def get_public_pharmacy_site(slug: str, db: Session = Depends(get_db)):
    website = (
        db.query(PharmacyWebsite)
        .filter(PharmacyWebsite.slug == slug, PharmacyWebsite.is_published.is_(True))
        .first()
    )
    if not website:
        raise HTTPException(status_code=404, detail="Pharmacy website not found or unpublished.")
    branch = db.get(PharmacyBranch, website.branch_id)
    company = db.get(Company, website.company_id)
    if not branch or not company or company.status == "suspended":
        raise HTTPException(status_code=404, detail="Pharmacy website is currently unavailable.")
    return _serialize_website_public(db, website, branch, company)


@router.get("/public/pricing")
def get_public_pricing(db: Session = Depends(get_db)):
    pricing = db.get(PlatformSetting, "pricing")
    payment_info = db.get(PlatformSetting, "payment_instructions")
    return {
        "pricing": pricing.value_json
        if pricing
        else {
            "one_time_website_inr": settings.ONE_TIME_WEBSITE_PRICE_INR,
            "monthly_subscription_inr": settings.MONTHLY_SUBSCRIPTION_PRICE_INR,
            "additional_branch_inr": settings.ADDITIONAL_BRANCH_PRICE_INR,
            "default_staff_limit": settings.DEFAULT_STAFF_LIMIT,
        },
        "payment_instructions": payment_info.value_json
        if payment_info
        else {
            "provider": settings.PAYMENT_PROVIDER,
            "upi_id": settings.MANUAL_UPI_ID,
            "payee_name": settings.MANUAL_UPI_PAYEE_NAME,
        },
    }
