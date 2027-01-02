from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import TenantContext, require_roles, require_tenant_user
from app.core.entitlements import get_company_entitlements
from app.models import (
    Company,
    Payment,
    PaymentState,
    PaymentStatus,
    PlatformSetting,
    ProductType,
    RoleName,
    SaasInvoice,
    Subscription,
    SupportTicket,
)
from app.schemas.common import PaymentSubmitIn, SupportTicketIn
from app.services.audit import log_audit
from app.services.payments import get_payment_provider
from app.services.razorpay_service import is_razorpay_configured

router = APIRouter(prefix="/subscriptions", tags=["Subscriptions, Payments & Support"])
settings = get_settings()


def _product_price(db: Session, product_type: str) -> Decimal:
    setting = db.get(PlatformSetting, "pricing")
    data = setting.value_json if setting else {}
    if product_type == ProductType.ONE_TIME_WEBSITE.value:
        return Decimal(str(data.get("one_time_website_inr", settings.ONE_TIME_WEBSITE_PRICE_INR)))
    if product_type == ProductType.ADDITIONAL_BRANCH.value:
        return Decimal(str(data.get("additional_branch_inr", settings.ADDITIONAL_BRANCH_PRICE_INR)))
    return Decimal(str(data.get("monthly_subscription_inr", settings.MONTHLY_SUBSCRIPTION_PRICE_INR)))


@router.get("/current")
def get_subscription_overview(
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    company = db.get(Company, ctx.company_id) if ctx.company_id else None
    is_demo = bool(company and company.is_demo)
    sub = (
        db.query(Subscription)
        .filter(Subscription.company_id == ctx.company_id)
        .order_by(Subscription.created_at.desc())
        .first()
    )
    payments = (
        db.query(Payment)
        .filter(Payment.company_id == ctx.company_id)
        .order_by(Payment.created_at.desc())
        .all()
    )
    pay_setting = db.get(PlatformSetting, "payment_instructions")
    pricing_setting = db.get(PlatformSetting, "pricing")

    invoices = (
        db.query(SaasInvoice)
        .filter(SaasInvoice.company_id == ctx.company_id)
        .order_by(SaasInvoice.issued_at.desc())
        .all()
    )

    return {
        "is_demo": is_demo,
        "razorpay_configured": False if is_demo else is_razorpay_configured(),
        "razorpay_key_id": settings.RAZORPAY_KEY_ID if (not is_demo and is_razorpay_configured()) else None,
        "subscription": {
            "id": sub.id,
            "product_type": sub.product_type,
            "status": sub.status,
            "payment_state": sub.payment_state,
            "price_inr": float(sub.price_inr),
            "staff_limit": sub.staff_limit,
            "branch_limit": sub.branch_limit,
            "starts_at": sub.starts_at.isoformat() if sub.starts_at else None,
            "activated_at": sub.activated_at.isoformat() if sub.activated_at else None,
            "expires_at": sub.expires_at.isoformat() if sub.expires_at else None,
            "cancelled_at": sub.cancelled_at.isoformat() if sub.cancelled_at else None,
            "auto_renew": bool(sub.auto_renew),
            "notes": sub.notes,
        }
        if sub
        else None,
        "pricing": pricing_setting.value_json
        if pricing_setting
        else {
            "one_time_website_inr": settings.ONE_TIME_WEBSITE_PRICE_INR,
            "monthly_subscription_inr": settings.MONTHLY_SUBSCRIPTION_PRICE_INR,
            "additional_branch_inr": settings.ADDITIONAL_BRANCH_PRICE_INR,
            "default_staff_limit": settings.DEFAULT_STAFF_LIMIT,
        },
        "payment_instructions": pay_setting.value_json
        if pay_setting
        else {
            "provider": "manual_upi",
            "upi_id": settings.MANUAL_UPI_ID,
            "payee_name": settings.MANUAL_UPI_PAYEE_NAME,
            "instructions": "Pay via UPI and submit the UTR reference number below for verification.",
        },
        "entitlements": get_company_entitlements(db, ctx.company_id),
        "payments": [
            {
                "id": p.id,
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
                "created_at": p.created_at.isoformat(),
            }
            for p in payments
        ],
        "invoices": [
            {
                "id": inv.id,
                "invoice_number": inv.invoice_number,
                "payment_id": inv.payment_id,
                "package_description": inv.package_description,
                "total_amount": float(inv.total_amount),
                "tax_mode": inv.tax_mode,
                "payment_status": inv.payment_status,
                "payment_reference": inv.payment_reference,
                "issued_at": inv.issued_at.isoformat(),
            }
            for inv in invoices
        ],
    }


@router.post("/payment-intent")
def create_payment_intent(
    product_type: str = ProductType.MONTHLY_SUBSCRIPTION.value,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER)),
    db: Session = Depends(get_db),
):
    company = db.get(Company, ctx.company_id) if ctx.company_id else None
    if company and company.is_demo:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo accounts cannot initiate real payments or payment intents.",
        )
    amount = _product_price(db, product_type)
    provider = get_payment_provider()
    try:
        intent = provider.create_intent(amount_inr=amount, description=product_type.replace("_", " "))
        return intent.__dict__
    except (RuntimeError, NotImplementedError) as exc:
        raise HTTPException(status_code=501, detail=str(exc))


@router.post("/payments", status_code=status.HTTP_201_CREATED)
def submit_manual_payment(
    payload: PaymentSubmitIn,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER)),
    db: Session = Depends(get_db),
):
    company = db.get(Company, ctx.company_id) if ctx.company_id else None
    if company and company.is_demo:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo accounts cannot submit real payment references or trigger billing.",
        )
    valid_types = {
        ProductType.MONTHLY_SUBSCRIPTION.value,
        ProductType.ONE_TIME_WEBSITE.value,
        ProductType.ADDITIONAL_BRANCH.value,
    }
    if payload.product_type not in valid_types:
        raise HTTPException(status_code=400, detail="Invalid product_type.")

    sub = (
        db.query(Subscription)
        .filter(Subscription.company_id == ctx.company_id)
        .order_by(Subscription.created_at.desc())
        .first()
    )
    amount = _product_price(db, payload.product_type)
    payment = Payment(
        company_id=ctx.company_id,
        subscription_id=sub.id if sub else None,
        product_type=payload.product_type,
        provider="manual_upi",
        amount_inr=amount,
        amount_paise=int(amount * 100),
        reference_id=payload.reference_id.strip(),
        payer_note=payload.payer_note.strip(),
        status=PaymentStatus.PENDING.value,
        payment_state=PaymentState.PAYMENT_PENDING.value,
    )
    if sub and sub.payment_state in {PaymentState.UNPAID.value, PaymentState.PAYMENT_FAILED.value}:
        sub.payment_state = PaymentState.PAYMENT_PENDING.value
    db.add(payment)
    db.flush()
    log_audit(
        db,
        action="payment_reference_submitted",
        entity_type="payment",
        entity_id=payment.id,
        actor=ctx.user,
        details={"product_type": payload.product_type, "reference_id": payment.reference_id, "amount_inr": float(amount)},
    )
    db.commit()
    return {
        "id": payment.id,
        "status": payment.status,
        "amount_inr": float(payment.amount_inr),
        "reference_id": payment.reference_id,
        "message": "Payment reference submitted. Awaiting PharmaWeb admin verification.",
    }


@router.get("/tickets")
def list_tickets(
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(SupportTicket)
        .filter(SupportTicket.company_id == ctx.company_id)
        .order_by(SupportTicket.created_at.desc())
        .all()
    )
    return [
        {
            "id": t.id,
            "subject": t.subject,
            "message": t.message,
            "priority": t.priority,
            "status": t.status,
            "admin_reply": t.admin_reply,
            "created_at": t.created_at.isoformat(),
        }
        for t in rows
    ]


@router.post("/tickets", status_code=status.HTTP_201_CREATED)
def create_ticket(
    payload: SupportTicketIn,
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    ticket = SupportTicket(
        company_id=ctx.company_id,
        created_by_id=ctx.user.id,
        subject=payload.subject.strip(),
        message=payload.message.strip(),
        priority=payload.priority,
        status="open",
    )
    db.add(ticket)
    db.flush()
    log_audit(
        db,
        action="support_ticket_created",
        entity_type="support_ticket",
        entity_id=ticket.id,
        actor=ctx.user,
        details={"subject": ticket.subject},
    )
    db.commit()
    return {"id": ticket.id, "status": ticket.status}
