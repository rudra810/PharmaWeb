from datetime import timedelta, timezone

from sqlalchemy.orm import Session

from app.core.security import utcnow
from app.models import (
    Payment,
    PaymentState,
    PaymentStatus,
    ProductType,
    SaasInvoice,
    Subscription,
    SubscriptionStatus,
    User,
)
from app.services.audit import log_audit
from app.services.saas_invoice import generate_saas_invoice_for_payment


def activate_verified_payment(
    db: Session,
    payment: Payment,
    *,
    actor: User | None = None,
    razorpay_payment_id: str | None = None,
    razorpay_signature: str | None = None,
    extend_days: int = 30,
    source: str = "razorpay",
    notes: str = "",
) -> tuple[Payment, Subscription | None, SaasInvoice | None]:
    """
    Idempotently activates a pharmacy package ONLY after payment confirmation.
    If invoice generation fails, payment stays PAYMENT_VERIFIED with invoice_status='failed'
    so it can be safely retried without losing payment confirmation or double-activating.
    """
    now = utcnow()
    already_verified = payment.payment_state == PaymentState.PAYMENT_VERIFIED.value

    if razorpay_payment_id and not payment.razorpay_payment_id:
        payment.razorpay_payment_id = razorpay_payment_id
    if razorpay_signature and not payment.razorpay_signature:
        payment.razorpay_signature = razorpay_signature

    sub = db.get(Subscription, payment.subscription_id) if payment.subscription_id else None
    if not sub:
        sub = (
            db.query(Subscription)
            .filter(Subscription.company_id == payment.company_id)
            .order_by(Subscription.created_at.desc())
            .first()
        )
        if sub:
            payment.subscription_id = sub.id

    if not already_verified:
        payment.status = PaymentStatus.VERIFIED.value
        payment.payment_state = PaymentState.PAYMENT_VERIFIED.value
        payment.verified_at = now
        payment.activated_at = now
        if actor:
            payment.verified_by_id = actor.id
        if notes:
            payment.admin_notes = notes

        if sub:
            sub.product_type = (
                sub.product_type
                if payment.product_type == ProductType.ADDITIONAL_BRANCH.value
                else payment.product_type
            )
            sub.price_inr = payment.amount_inr
            sub.status = SubscriptionStatus.ACTIVE.value
            sub.payment_state = PaymentState.PAYMENT_VERIFIED.value
            sub.activated_at = now
            sub.revoked_at = None
            sub.active_payment_id = payment.id
            if payment.product_type == ProductType.MONTHLY_SUBSCRIPTION.value:
                base = sub.expires_at
                if base and base.tzinfo is None:
                    base = base.replace(tzinfo=timezone.utc)
                start_from = base if (base and base > now) else now
                sub.expires_at = start_from + timedelta(days=extend_days)
            elif payment.product_type == ProductType.ONE_TIME_WEBSITE.value:
                sub.expires_at = None
            elif payment.product_type == ProductType.ADDITIONAL_BRANCH.value:
                sub.branch_limit += 1

        log_audit(
            db,
            action="payment_verified_and_activated",
            entity_type="payment",
            entity_id=payment.id,
            actor=actor,
            company_id=payment.company_id,
            details={
                "source": source,
                "product_type": payment.product_type,
                "amount_inr": float(payment.amount_inr),
                "razorpay_order_id": payment.razorpay_order_id,
                "razorpay_payment_id": payment.razorpay_payment_id,
            },
        )
        db.flush()

    # Attempt idempotent invoice generation (never roll back verified payment on invoice error!)
    invoice: SaasInvoice | None = None
    try:
        invoice = generate_saas_invoice_for_payment(db, payment)
    except Exception as exc:
        payment.invoice_status = "failed"
        payment.invoice_error = str(exc)[:250]
        log_audit(
            db,
            action="saas_invoice_generation_failed",
            entity_type="payment",
            entity_id=payment.id,
            actor=actor,
            company_id=payment.company_id,
            details={"error": str(exc)[:250]},
        )

    return payment, sub, invoice


def mark_payment_failed(
    db: Session,
    payment: Payment,
    *,
    reason: str = "",
    actor: User | None = None,
    source: str = "razorpay",
) -> Payment:
    if payment.payment_state == PaymentState.PAYMENT_VERIFIED.value:
        return payment
    payment.status = PaymentStatus.REJECTED.value
    payment.payment_state = PaymentState.PAYMENT_FAILED.value
    payment.failure_reason = (reason or "Payment failed")[:250]
    sub = db.get(Subscription, payment.subscription_id) if payment.subscription_id else None
    if sub and sub.payment_state != PaymentState.PAYMENT_VERIFIED.value:
        sub.payment_state = PaymentState.PAYMENT_FAILED.value
    log_audit(
        db,
        action="payment_failed",
        entity_type="payment",
        entity_id=payment.id,
        actor=actor,
        company_id=payment.company_id,
        details={"source": source, "reason": payment.failure_reason},
    )
    return payment


def mark_payment_review_required(
    db: Session,
    payment: Payment,
    *,
    reason: str,
    actor: User | None = None,
    source: str = "webhook",
) -> Payment:
    payment.payment_state = PaymentState.PAYMENT_REVIEW_REQUIRED.value
    payment.admin_notes = (reason or "Manual reconciliation required")[:500]
    sub = db.get(Subscription, payment.subscription_id) if payment.subscription_id else None
    if sub and (sub.active_payment_id == payment.id or sub.payment_state != PaymentState.PAYMENT_VERIFIED.value):
        sub.payment_state = PaymentState.PAYMENT_REVIEW_REQUIRED.value
        sub.status = SubscriptionStatus.PENDING_PAYMENT.value
    log_audit(
        db,
        action="payment_review_required",
        entity_type="payment",
        entity_id=payment.id,
        actor=actor,
        company_id=payment.company_id,
        details={"source": source, "reason": reason[:250]},
    )
    return payment


def revoke_refunded_payment(
    db: Session,
    payment: Payment,
    *,
    reason: str = "Refund processed",
    actor: User | None = None,
    source: str = "razorpay",
) -> Payment:
    if payment.payment_state == PaymentState.REFUNDED.value:
        return payment
    now = utcnow()
    payment.payment_state = PaymentState.REFUNDED.value
    payment.refunded_at = now
    payment.admin_notes = reason[:500]

    # Mark issued invoice status as REFUNDED (preserving audit record — never deleting!)
    inv = db.query(SaasInvoice).filter(SaasInvoice.payment_id == payment.id).first()
    if inv:
        inv.payment_status = "REFUNDED"

    sub = db.get(Subscription, payment.subscription_id) if payment.subscription_id else None
    if sub:
        sub.payment_state = PaymentState.REFUNDED.value
        sub.status = SubscriptionStatus.SUSPENDED.value
        sub.revoked_at = now

    log_audit(
        db,
        action="payment_refunded_access_revoked",
        entity_type="payment",
        entity_id=payment.id,
        actor=actor,
        company_id=payment.company_id,
        details={"source": source, "reason": reason[:250]},
    )
    return payment
