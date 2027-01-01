from datetime import timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, Response
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_super_admin
from app.core.security import utcnow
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
    SaasInvoice,
    Subscription,
    SubscriptionStatus,
    SupportTicket,
    User,
)
from app.schemas.common import (
    AdminLicenceReviewIn,
    AdminPaymentReviewIn,
    AdminSettingUpdateIn,
    AdminSubscriptionUpdateIn,
    AdminTenantStatusIn,
    AdminTicketReplyIn,
)
from app.services.activation import (
    activate_verified_payment,
    mark_payment_failed,
    revoke_refunded_payment,
)
from app.services.audit import log_audit
from app.services.saas_invoice import generate_saas_invoice_for_payment, render_saas_invoice_pdf

router = APIRouter(prefix="/admin", tags=["Super Admin Portal"])


@router.get("/overview")
def admin_overview(
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    total_pharmacies = db.query(func.count(Company.id)).scalar() or 0
    active_subs = (
        db.query(func.count(Subscription.id))
        .filter(
            Subscription.product_type == ProductType.MONTHLY_SUBSCRIPTION.value,
            Subscription.status == SubscriptionStatus.ACTIVE.value,
        )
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
            Payment.status == PaymentStatus.VERIFIED.value,
        )
        .scalar()
        or 0
    )
    mrr_val = (
        db.query(func.coalesce(func.sum(Subscription.price_inr), 0))
        .filter(
            Subscription.product_type == ProductType.MONTHLY_SUBSCRIPTION.value,
            Subscription.status == SubscriptionStatus.ACTIVE.value,
        )
        .scalar()
        or 0
    )
    pending_payments = (
        db.query(func.count(Payment.id))
        .filter(Payment.status == PaymentStatus.PENDING.value)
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
        .filter(SupportTicket.status == "open")
        .scalar()
        or 0
    )
    recent_companies = (
        db.query(Company).order_by(Company.created_at.desc()).limit(10).all()
    )
    return {
        "kpis": {
            "total_pharmacies": total_pharmacies,
            "active_subscriptions": active_subs,
            "expired_subscriptions": expired_subs,
            "one_time_website_purchases": one_time_purchases,
            "mrr_inr": float(mrr_val),
            "pending_payments": pending_payments,
            "pending_licences": pending_licences,
            "open_tickets": open_tickets,
        },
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


@router.get("/tenants")
def list_tenants(
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    companies = db.query(Company).order_by(Company.created_at.desc()).all()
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
        lic_count = db.query(func.count(DrugLicence.id)).filter(DrugLicence.company_id == c.id).scalar() or 0
        result.append(
            {
                "id": c.id,
                "name": c.name,
                "slug": c.slug,
                "owner_name": c.owner_name,
                "email": c.email,
                "phone": c.phone,
                "state": c.state,
                "status": c.status,
                "plan_type": c.plan_type,
                "licence_count": lic_count,
                "website_slug": website.slug if website else "",
                "website_published": website.is_published if website else False,
                "last_stock_published_at": (
                    website.last_stock_published_at.isoformat()
                    if website and website.last_stock_published_at
                    else None
                ),
                "subscription": {
                    "id": sub.id,
                    "product_type": sub.product_type,
                    "status": sub.status,
                    "price_inr": float(sub.price_inr),
                    "staff_limit": sub.staff_limit,
                    "branch_limit": sub.branch_limit,
                    "expires_at": sub.expires_at.isoformat() if sub.expires_at else None,
                }
                if sub
                else None,
                "city": branch.city if branch else "",
                "created_at": c.created_at.isoformat(),
            }
        )
    return result


@router.patch("/tenants/{company_id}/status")
def update_tenant_status(
    company_id: str,
    payload: AdminTenantStatusIn,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    if payload.status not in {"active", "suspended", "pending_approval"}:
        raise HTTPException(status_code=400, detail="Invalid status.")
    company = db.get(Company, company_id)
    if not company:
        raise HTTPException(status_code=404, detail="Tenant not found.")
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
        details={"status": payload.status, "notes": payload.notes},
    )
    db.commit()
    return {"id": company.id, "status": company.status}


@router.patch("/subscriptions/{subscription_id}")
def update_subscription(
    subscription_id: str,
    payload: AdminSubscriptionUpdateIn,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    sub = db.get(Subscription, subscription_id)
    if not sub:
        raise HTTPException(status_code=404, detail="Subscription not found.")
    updates = payload.model_dump(exclude_unset=True)
    for k, v in updates.items():
        setattr(sub, k, v)
    log_audit(
        db,
        action="admin_subscription_updated",
        entity_type="subscription",
        entity_id=sub.id,
        actor=admin,
        company_id=sub.company_id,
        details={k: str(v) for k, v in updates.items()},
    )
    db.commit()
    return {"id": sub.id, "status": sub.status}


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
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    if payload.verification_status not in {"verified", "rejected", "pending"}:
        raise HTTPException(status_code=400, detail="Invalid verification_status.")
    lic = db.get(DrugLicence, licence_id)
    if not lic:
        raise HTTPException(status_code=404, detail="Licence not found.")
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
        details={"status": payload.verification_status, "notes": payload.verification_notes},
    )
    db.commit()
    return {"id": lic.id, "verification_status": lic.verification_status}


@router.get("/payments")
def list_all_payments(
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    rows = db.query(Payment).order_by(Payment.created_at.desc()).all()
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
            "invoice_id": p.invoice_id,
            "invoice_status": p.invoice_status,
            "invoice_error": p.invoice_error,
            "admin_notes": p.admin_notes,
            "verified_at": p.verified_at.isoformat() if p.verified_at else None,
            "created_at": p.created_at.isoformat(),
        }
        for p in rows
    ]


@router.patch("/payments/{payment_id}")
def review_payment(
    payment_id: str,
    payload: AdminPaymentReviewIn,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    if payload.status not in {PaymentStatus.VERIFIED.value, PaymentStatus.REJECTED.value, "refunded"}:
        raise HTTPException(status_code=400, detail="Status must be verified, rejected, or refunded.")
    payment = db.get(Payment, payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found.")

    invoice = None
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

    db.commit()
    return {
        "id": payment.id,
        "status": payment.status,
        "payment_state": payment.payment_state,
        "invoice_id": payment.invoice_id,
        "invoice_status": payment.invoice_status,
        "invoice_number": invoice.invoice_number if invoice else None,
    }


@router.post("/payments/{payment_id}/retry-invoice")
def admin_retry_invoice(
    payment_id: str,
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


@router.get("/tickets")
def admin_list_tickets(
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    rows = db.query(SupportTicket).order_by(SupportTicket.created_at.desc()).all()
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
            "admin_reply": t.admin_reply,
            "created_at": t.created_at.isoformat(),
        }
        for t in rows
    ]


@router.patch("/tickets/{ticket_id}")
def admin_reply_ticket(
    ticket_id: str,
    payload: AdminTicketReplyIn,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    t = db.get(SupportTicket, ticket_id)
    if not t:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    t.status = payload.status
    t.admin_reply = payload.admin_reply
    log_audit(
        db,
        action="admin_ticket_replied",
        entity_type="support_ticket",
        entity_id=t.id,
        actor=admin,
        company_id=t.company_id,
        details={"status": payload.status},
    )
    db.commit()
    return {"id": t.id, "status": t.status}


@router.get("/settings")
def get_platform_settings(
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    rows = db.query(PlatformSetting).all()
    return {r.key: {"value_json": r.value_json, "description": r.description} for r in rows}


@router.put("/settings/{key}")
def update_platform_setting(
    key: str,
    payload: AdminSettingUpdateIn,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    row = db.get(PlatformSetting, key)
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
    )
    db.commit()
    return {"key": key, "value_json": row.value_json}


@router.get("/audit-logs")
def admin_audit_logs(
    limit: int = 100,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
):
    rows = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(min(limit, 300)).all()
    return [
        {
            "id": l.id,
            "company_id": l.company_id,
            "actor_email": l.actor_email,
            "actor_role": l.actor_role,
            "action": l.action,
            "entity_type": l.entity_type,
            "entity_id": l.entity_id,
            "details": l.details,
            "created_at": l.created_at.isoformat(),
        }
        for l in rows
    ]
