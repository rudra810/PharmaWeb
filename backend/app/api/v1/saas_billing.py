import hashlib
import json
import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import TenantContext, require_roles, require_tenant_user
from app.core.entitlements import get_company_entitlements, get_pricing_config
from app.models import (
    Company,
    Payment,
    PaymentState,
    PaymentStatus,
    PaymentWebhookEvent,
    ProductType,
    RoleName,
    SaasInvoice,
    Subscription,
)
from app.services.activation import (
    activate_verified_payment,
    mark_payment_failed,
    mark_payment_review_required,
    revoke_refunded_payment,
)
from app.services.audit import log_audit
from app.services.razorpay_service import (
    RazorpayGatewayError,
    RazorpayNotConfiguredError,
    create_razorpay_order,
    fetch_razorpay_order_payments,
    is_razorpay_configured,
    verify_checkout_signature,
    verify_webhook_signature,
)
from app.services.saas_invoice import generate_saas_invoice_for_payment, render_saas_invoice_pdf

router = APIRouter(prefix="/api/billing", tags=["SaaS Billing & Razorpay"])


class CreateOrderIn(BaseModel):
    product_type: str = Field(default=ProductType.ONE_TIME_WEBSITE.value)
    # Intentionally NO amount field accepted from the client! Backend computes exact payable amount.


class VerifyPaymentIn(BaseModel):
    razorpay_order_id: str = Field(..., min_length=4, max_length=120)
    razorpay_payment_id: str = Field(..., min_length=4, max_length=120)
    razorpay_signature: str = Field(..., min_length=8, max_length=255)


def _server_price_inr(db: Session, product_type: str) -> Decimal:
    pricing = get_pricing_config(db)
    if product_type == ProductType.ONE_TIME_WEBSITE.value:
        return Decimal(str(pricing["one_time_website_inr"]))
    if product_type == ProductType.ADDITIONAL_BRANCH.value:
        return Decimal(str(pricing["additional_branch_inr"]))
    if product_type == ProductType.MONTHLY_SUBSCRIPTION.value:
        return Decimal(str(pricing["monthly_subscription_inr"]))
    raise HTTPException(status_code=400, detail="Invalid product_type.")


def _serialize_payment(p: Payment) -> dict:
    return {
        "id": p.id,
        "product_type": p.product_type,
        "provider": p.provider,
        "amount_inr": float(p.amount_inr),
        "amount_paise": p.amount_paise,
        "currency": p.currency,
        "reference_id": p.reference_id,
        "razorpay_order_id": p.razorpay_order_id,
        "razorpay_payment_id": p.razorpay_payment_id,
        "status": p.status,
        "payment_state": p.payment_state,
        "failure_reason": p.failure_reason,
        "invoice_id": p.invoice_id,
        "invoice_status": p.invoice_status,
        "invoice_error": p.invoice_error,
        "activated_at": p.activated_at.isoformat() if p.activated_at else None,
        "refunded_at": p.refunded_at.isoformat() if p.refunded_at else None,
        "verified_at": p.verified_at.isoformat() if p.verified_at else None,
        "admin_notes": p.admin_notes,
        "created_at": p.created_at.isoformat(),
    }


def _serialize_invoice(inv: SaasInvoice) -> dict:
    return {
        "id": inv.id,
        "invoice_number": inv.invoice_number,
        "payment_id": inv.payment_id,
        "product_type": inv.product_type,
        "package_description": inv.package_description,
        "buyer_name": inv.buyer_name,
        "buyer_state": inv.buyer_state,
        "buyer_gstin": inv.buyer_gstin,
        "seller_name": inv.seller_name,
        "seller_gstin": inv.seller_gstin,
        "tax_mode": inv.tax_mode,
        "gst_rate": float(inv.gst_rate),
        "taxable_amount": float(inv.taxable_amount),
        "cgst_amount": float(inv.cgst_amount),
        "sgst_amount": float(inv.sgst_amount),
        "igst_amount": float(inv.igst_amount),
        "total_amount": float(inv.total_amount),
        "currency": inv.currency,
        "payment_status": inv.payment_status,
        "razorpay_order_id": inv.razorpay_order_id,
        "razorpay_payment_id": inv.razorpay_payment_id,
        "payment_reference": inv.payment_reference,
        "issued_at": inv.issued_at.isoformat(),
    }


def _assert_not_demo_company(db: Session, company_id: str | None, action_label: str) -> None:
    if not company_id:
        return
    company = db.get(Company, company_id)
    if company and company.is_demo:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Demo accounts cannot {action_label}. No real Razorpay payment or refund can be triggered for demo pharmacies.",
        )


@router.get("/status")
def billing_status(
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    entitlements = get_company_entitlements(db, ctx.company_id)
    pricing = get_pricing_config(db)
    company = db.get(Company, ctx.company_id) if ctx.company_id else None
    is_demo = bool(company and company.is_demo)
    latest_payment = (
        db.query(Payment)
        .filter(Payment.company_id == ctx.company_id)
        .order_by(Payment.created_at.desc())
        .first()
    )
    settings = get_settings()
    return {
        "is_demo": is_demo,
        "entitlements": entitlements,
        "pricing": pricing,
        "razorpay_configured": False if is_demo else is_razorpay_configured(),
        "razorpay_key_id": settings.RAZORPAY_KEY_ID if (not is_demo and is_razorpay_configured()) else None,
        "latest_payment": _serialize_payment(latest_payment) if latest_payment else None,
    }


@router.get("/history")
def billing_history(
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    payments = (
        db.query(Payment)
        .filter(Payment.company_id == ctx.company_id)
        .order_by(Payment.created_at.desc())
        .all()
    )
    invoices = (
        db.query(SaasInvoice)
        .filter(SaasInvoice.company_id == ctx.company_id)
        .order_by(SaasInvoice.issued_at.desc())
        .all()
    )
    return {
        "payments": [_serialize_payment(p) for p in payments],
        "invoices": [_serialize_invoice(i) for i in invoices],
    }


@router.post("/create-order", status_code=status.HTTP_201_CREATED)
def create_order(
    payload: CreateOrderIn,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER)),
    db: Session = Depends(get_db),
):
    _assert_not_demo_company(db, ctx.company_id, "create real Razorpay orders")
    amount_inr = _server_price_inr(db, payload.product_type)
    amount_paise = int(amount_inr * 100)
    receipt = f"pw_{uuid.uuid4().hex[:20]}"

    sub = (
        db.query(Subscription)
        .filter(Subscription.company_id == ctx.company_id)
        .order_by(Subscription.created_at.desc())
        .first()
    )

    try:
        order = create_razorpay_order(
            amount_paise=amount_paise,
            currency="INR",
            receipt=receipt,
            notes={
                "company_id": ctx.company_id,
                "product_type": payload.product_type,
                "receipt": receipt,
            },
        )
    except RazorpayNotConfiguredError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
    except RazorpayGatewayError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))

    order_id = order["id"]
    payment = Payment(
        company_id=ctx.company_id,
        subscription_id=sub.id if sub else None,
        product_type=payload.product_type,
        provider="razorpay",
        amount_inr=amount_inr,
        amount_paise=amount_paise,
        currency="INR",
        reference_id=order_id,
        razorpay_order_id=order_id,
        status=PaymentStatus.PENDING.value,
        payment_state=PaymentState.PAYMENT_PENDING.value,
    )
    db.add(payment)
    if sub and sub.payment_state == PaymentState.UNPAID.value:
        sub.payment_state = PaymentState.PAYMENT_PENDING.value
    db.flush()
    log_audit(
        db,
        action="razorpay_order_created",
        entity_type="payment",
        entity_id=payment.id,
        actor=ctx.user,
        details={"order_id": order_id, "amount_paise": amount_paise, "product_type": payload.product_type},
    )
    db.commit()

    settings = get_settings()
    return {
        "payment_id": payment.id,
        "order_id": order_id,
        "amount": amount_paise,
        "amount_inr": float(amount_inr),
        "currency": "INR",
        "key_id": settings.RAZORPAY_KEY_ID,
        "product_type": payload.product_type,
        "payment_state": payment.payment_state,
    }


@router.post("/verify-payment")
def verify_payment(
    payload: VerifyPaymentIn,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER)),
    db: Session = Depends(get_db),
):
    _assert_not_demo_company(db, ctx.company_id, "verify real Razorpay payments")
    payment = (
        db.query(Payment)
        .filter(
            Payment.company_id == ctx.company_id,
            Payment.razorpay_order_id == payload.razorpay_order_id.strip(),
        )
        .first()
    )
    if not payment:
        raise HTTPException(status_code=404, detail="Payment order not found for this pharmacy.")

    if payment.payment_state == PaymentState.PAYMENT_VERIFIED.value:
        return {
            "status": "already_verified",
            "payment": _serialize_payment(payment),
            "entitlements": get_company_entitlements(db, ctx.company_id),
        }

    is_valid = verify_checkout_signature(
        order_id=payload.razorpay_order_id.strip(),
        payment_id=payload.razorpay_payment_id.strip(),
        signature=payload.razorpay_signature.strip(),
    )
    if not is_valid:
        mark_payment_failed(
            db,
            payment,
            reason="Invalid Razorpay payment signature",
            actor=ctx.user,
            source="verify_payment",
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid payment signature. Access has not been granted.",
        )

    payment, _, invoice = activate_verified_payment(
        db,
        payment,
        actor=ctx.user,
        razorpay_payment_id=payload.razorpay_payment_id.strip(),
        razorpay_signature=payload.razorpay_signature.strip(),
        source="checkout_verification",
    )
    db.commit()
    return {
        "status": "verified",
        "payment": _serialize_payment(payment),
        "invoice": _serialize_invoice(invoice) if invoice else None,
        "entitlements": get_company_entitlements(db, ctx.company_id),
    }


@router.post("/webhook")
async def razorpay_webhook(request: Request, db: Session = Depends(get_db)):
    raw_body = await request.body()
    sig = request.headers.get("X-Razorpay-Signature", "")
    if not verify_webhook_signature(raw_body=raw_body, signature=sig):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid webhook signature.")

    try:
        data = json.loads(raw_body.decode("utf-8"))
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid webhook JSON payload.")

    event_type = data.get("event", "")
    event_id = request.headers.get("X-Razorpay-Event-Id") or hashlib.sha256(raw_body).hexdigest()

    # Webhook idempotency guard
    existing_evt = (
        db.query(PaymentWebhookEvent).filter(PaymentWebhookEvent.event_id == event_id).first()
    )
    if existing_evt:
        return {"status": "duplicate_ignored", "event_id": event_id}

    payload_obj = data.get("payload", {})
    pay_entity = (payload_obj.get("payment") or {}).get("entity") or {}
    order_entity = (payload_obj.get("order") or {}).get("entity") or {}
    refund_entity = (payload_obj.get("refund") or {}).get("entity") or {}

    order_id = pay_entity.get("order_id") or order_entity.get("id") or ""
    rzp_payment_id = pay_entity.get("id") or refund_entity.get("payment_id") or ""

    evt_row = PaymentWebhookEvent(
        event_id=event_id,
        event_type=event_type,
        razorpay_order_id=order_id,
        razorpay_payment_id=rzp_payment_id,
        payload_json=data,
        processing_status="received",
    )
    db.add(evt_row)
    db.flush()

    payment = None
    if order_id:
        payment = db.query(Payment).filter(Payment.razorpay_order_id == order_id).first()
    if not payment and rzp_payment_id:
        payment = db.query(Payment).filter(Payment.razorpay_payment_id == rzp_payment_id).first()

    if not payment:
        evt_row.processing_status = "ignored_unknown_order"
        db.commit()
        return {"status": "ignored_unknown_order", "event_id": event_id}

    if payment.provider == "demo":
        evt_row.processing_status = "ignored_demo_transaction"
        db.commit()
        return {"status": "ignored_demo_transaction", "event_id": event_id}

    if event_type in {"payment.captured", "order.paid"}:
        paid_amount = pay_entity.get("amount") or order_entity.get("amount_paid")
        expected = payment.amount_paise or int(Decimal(str(payment.amount_inr)) * 100)
        if paid_amount is not None and int(paid_amount) != expected:
            mark_payment_review_required(
                db,
                payment,
                reason=f"Amount mismatch: expected {expected} paise, got {paid_amount} paise",
                source=f"webhook:{event_type}",
            )
            evt_row.processing_status = "review_required"
        else:
            activate_verified_payment(
                db,
                payment,
                razorpay_payment_id=rzp_payment_id or None,
                source=f"webhook:{event_type}",
            )
            evt_row.processing_status = "processed"
    elif event_type == "payment.failed":
        reason = pay_entity.get("error_description") or "Payment failed at gateway"
        mark_payment_failed(db, payment, reason=reason, source=f"webhook:{event_type}")
        evt_row.processing_status = "processed"
    elif event_type in {"refund.processed", "payment.refunded"}:
        revoke_refunded_payment(
            db,
            payment,
            reason=f"Refund confirmed via {event_type}",
            source=f"webhook:{event_type}",
        )
        evt_row.processing_status = "processed"
    else:
        evt_row.processing_status = "ignored_event_type"

    db.commit()
    return {"status": evt_row.processing_status, "event_id": event_id}


@router.post("/reconcile/{payment_id}")
def reconcile_payment(
    payment_id: str,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER)),
    db: Session = Depends(get_db),
):
    _assert_not_demo_company(db, ctx.company_id, "reconcile demo transactions against Razorpay")
    payment = (
        db.query(Payment)
        .filter(Payment.id == payment_id, Payment.company_id == ctx.company_id)
        .first()
    )
    if payment and payment.provider == "demo":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo transactions cannot be reconciled against Razorpay.",
        )
    if not payment or not payment.razorpay_order_id:
        raise HTTPException(status_code=404, detail="Razorpay payment order not found.")
    try:
        items = fetch_razorpay_order_payments(payment.razorpay_order_id)
    except RazorpayNotConfiguredError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except RazorpayGatewayError as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    captured = next((it for it in items if it.get("status") == "captured"), None)
    refunded = next((it for it in items if it.get("status") == "refunded"), None)
    if captured:
        if int(captured.get("amount", 0)) != payment.amount_paise:
            mark_payment_review_required(
                db, payment, reason="Reconciliation amount mismatch", source="reconcile"
            )
        else:
            activate_verified_payment(
                db, payment, razorpay_payment_id=captured.get("id"), source="reconcile"
            )
    elif refunded:
        revoke_refunded_payment(db, payment, reason="Refund confirmed via reconciliation", source="reconcile")
    elif any(it.get("status") == "failed" for it in items):
        mark_payment_failed(db, payment, reason="Gateway shows failed payment", source="reconcile")

    db.commit()
    return {
        "payment": _serialize_payment(payment),
        "entitlements": get_company_entitlements(db, ctx.company_id),
    }


@router.get("/invoices")
def list_my_invoices(
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(SaasInvoice)
        .filter(SaasInvoice.company_id == ctx.company_id)
        .order_by(SaasInvoice.issued_at.desc())
        .all()
    )
    return [_serialize_invoice(i) for i in rows]


@router.get("/invoices/{invoice_id}/pdf")
def download_saas_invoice_pdf(
    invoice_id: str,
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    inv = (
        db.query(SaasInvoice)
        .filter(SaasInvoice.id == invoice_id, SaasInvoice.company_id == ctx.company_id)
        .first()
    )
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found.")
    pdf_bytes = render_saas_invoice_pdf(inv)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{inv.invoice_number}.pdf"'},
    )


@router.post("/invoices/{payment_id}/retry")
def retry_invoice_generation(
    payment_id: str,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER)),
    db: Session = Depends(get_db),
):
    payment = (
        db.query(Payment)
        .filter(Payment.id == payment_id, Payment.company_id == ctx.company_id)
        .first()
    )
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found.")
    if payment.payment_state != PaymentState.PAYMENT_VERIFIED.value:
        raise HTTPException(
            status_code=400,
            detail="Invoice can only be generated after payment is verified.",
        )
    try:
        inv = generate_saas_invoice_for_payment(db, payment)
        db.commit()
        return _serialize_invoice(inv)
    except Exception as exc:
        db.rollback()
        payment.invoice_status = "failed"
        payment.invoice_error = str(exc)[:250]
        db.commit()
        raise HTTPException(status_code=500, detail=f"Invoice generation failed: {exc}")
