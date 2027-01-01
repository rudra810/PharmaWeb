from collections.abc import Callable
from datetime import timezone
from decimal import Decimal

from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import TenantContext, require_tenant_user
from app.core.security import utcnow
from app.models import Payment, PaymentState, PlatformSetting, ProductType, Subscription, SubscriptionStatus

# Always available to authenticated tenants (even before payment)
FREE_FEATURES = {
    "subscription_payments": True,
    "support": True,
    "settings": True,
}

# Unlocked ONLY when payment_state == PAYMENT_VERIFIED
BASIC_PAID_FEATURES = {
    "dashboard": True,
    "pharmacy_details": True,
    "stock_management": True,
    "website_export": True,
}

# Unlocked ONLY when payment_state == PAYMENT_VERIFIED on monthly_subscription (non-expired)
PRO_PAID_FEATURES = {
    "website_management": True,
    "inventory_erp": True,
    "pos_billing": True,
    "sales": True,
    "purchases": True,
    "suppliers": True,
    "customers": True,
    "reports": True,
    "staff_management": True,
}

FEATURE_LABELS = {
    "dashboard": "Pharmacy Dashboard",
    "pharmacy_details": "Pharmacy Details & Compliance",
    "stock_management": "Stock Management",
    "website_export": "Static Website Export & QR",
    "website_management": "Managed Public Website",
    "inventory_erp": "Inventory ERP & Bulk Tools",
    "pos_billing": "GST Billing / POS",
    "sales": "Sales & Invoice History",
    "purchases": "Purchase Orders & Inward Stock",
    "suppliers": "Supplier Records",
    "customers": "Customer Directory",
    "reports": "Sales, Purchase & GST Reports",
    "staff_management": "Staff Accounts & Permissions",
}

NO_ACCESS_STATES = {
    PaymentState.UNPAID.value,
    PaymentState.PAYMENT_PENDING.value,
    PaymentState.PAYMENT_FAILED.value,
    PaymentState.REFUNDED.value,
    PaymentState.PAYMENT_REVIEW_REQUIRED.value,
}


def get_pricing_config(db: Session) -> dict:
    settings = get_settings()
    setting = db.get(PlatformSetting, "pricing")
    data = setting.value_json if setting and setting.value_json else {}
    return {
        "one_time_website_inr": int(Decimal(str(data.get("one_time_website_inr", settings.ONE_TIME_WEBSITE_PRICE_INR)))),
        "monthly_subscription_inr": int(Decimal(str(data.get("monthly_subscription_inr", settings.MONTHLY_SUBSCRIPTION_PRICE_INR)))),
        "additional_branch_inr": int(Decimal(str(data.get("additional_branch_inr", settings.ADDITIONAL_BRANCH_PRICE_INR)))),
        "default_staff_limit": int(data.get("default_staff_limit", settings.DEFAULT_STAFF_LIMIT)),
    }


def get_company_entitlements(db: Session, company_id: str | None) -> dict:
    pricing = get_pricing_config(db)
    # SECURITY: A missing company_id MUST NEVER automatically grant Pro access.
    if not company_id:
        return {
            "tier": "locked",
            "product_type": ProductType.ONE_TIME_WEBSITE.value,
            "status": SubscriptionStatus.PENDING_PAYMENT.value,
            "payment_state": PaymentState.UNPAID.value,
            "has_verified_payment": False,
            "is_expired": False,
            "expires_at": None,
            "activated_at": None,
            "upgrade_price_inr": pricing["monthly_subscription_inr"],
            "one_time_price_inr": pricing["one_time_website_inr"],
            "features": {**FREE_FEATURES, **{k: False for k in BASIC_PAID_FEATURES}, **{k: False for k in PRO_PAID_FEATURES}},
        }

    policy_setting = db.get(PlatformSetting, "subscription_policies")
    policy = policy_setting.value_json if policy_setting and policy_setting.value_json else {}
    grace_days = int(policy.get("grace_period_days", 0) or 0)
    allow_trial = bool(policy.get("allow_trial", False))

    sub = (
        db.query(Subscription)
        .filter(Subscription.company_id == company_id)
        .order_by(Subscription.created_at.desc())
        .first()
    )
    latest_payment = (
        db.query(Payment)
        .filter(Payment.company_id == company_id)
        .order_by(Payment.created_at.desc())
        .first()
    )

    now = utcnow()
    expires_at = sub.expires_at if sub else None
    if expires_at and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    from datetime import timedelta
    effective_expiry = expires_at + timedelta(days=grace_days) if (expires_at and grace_days > 0) else expires_at
    is_expired = bool(effective_expiry and effective_expiry < now)
    product_type = sub.product_type if sub else ProductType.ONE_TIME_WEBSITE.value
    sub_status = sub.status if sub else SubscriptionStatus.PENDING_PAYMENT.value
    payment_state = (
        sub.payment_state
        if sub and sub.payment_state
        else (latest_payment.payment_state if latest_payment else PaymentState.UNPAID.value)
    )

    # STRICT BUSINESS RULE: NO CONFIRMED PAYMENT = NO ACCESS (unless explicit trial policy enabled).
    trial_active = (
        allow_trial
        and sub is not None
        and sub_status == SubscriptionStatus.TRIAL.value
        and not is_expired
    )
    has_verified_payment = (
        payment_state == PaymentState.PAYMENT_VERIFIED.value
        and sub is not None
        and sub_status == SubscriptionStatus.ACTIVE.value
    )
    is_basic_unlocked = (has_verified_payment or trial_active) and (
        product_type == ProductType.ONE_TIME_WEBSITE.value or not is_expired
    )
    is_pro_unlocked = (
        (has_verified_payment or trial_active)
        and product_type == ProductType.MONTHLY_SUBSCRIPTION.value
        and not is_expired
    )

    features = {**FREE_FEATURES}
    for key in BASIC_PAID_FEATURES:
        features[key] = is_basic_unlocked
    for key in PRO_PAID_FEATURES:
        features[key] = is_pro_unlocked

    if is_pro_unlocked:
        tier = "pro"
    elif is_basic_unlocked:
        tier = "basic"
    else:
        tier = "locked"

    effective_status = sub_status
    if is_expired and sub_status == SubscriptionStatus.ACTIVE.value:
        effective_status = "expired"

    return {
        "tier": tier,
        "product_type": product_type,
        "status": effective_status,
        "payment_state": payment_state,
        "has_verified_payment": has_verified_payment,
        "is_expired": is_expired,
        "expires_at": expires_at.isoformat() if expires_at else None,
        "activated_at": sub.activated_at.isoformat() if sub and sub.activated_at else None,
        "upgrade_price_inr": pricing["monthly_subscription_inr"],
        "one_time_price_inr": pricing["one_time_website_inr"],
        "features": features,
    }


def require_entitlement(feature_key: str) -> Callable:
    """Centralized server-side payment & package entitlement guard."""

    def dependency(
        ctx: TenantContext = Depends(require_tenant_user),
        db: Session = Depends(get_db),
    ) -> TenantContext:
        if ctx.is_super_admin:
            return ctx
        entitlements = get_company_entitlements(db, ctx.company_id)
        if entitlements["features"].get(feature_key, False):
            return ctx

        label = FEATURE_LABELS.get(feature_key, feature_key.replace("_", " ").title())
        state = entitlements["payment_state"]

        # Case 1: No verified payment at all (UNPAID / PENDING / FAILED / REFUNDED / REVIEW_REQUIRED)
        if not entitlements["has_verified_payment"] or entitlements["tier"] == "locked":
            state_msgs = {
                PaymentState.UNPAID.value: "Complete payment verification to unlock your pharmacy package.",
                PaymentState.PAYMENT_PENDING.value: "Your payment is pending verification. Access unlocks once confirmed.",
                PaymentState.PAYMENT_FAILED.value: "Your last payment failed. Please complete a verified payment to unlock access.",
                PaymentState.REFUNDED.value: "This package has been refunded and access has been revoked.",
                PaymentState.PAYMENT_REVIEW_REQUIRED.value: "Your payment requires manual review before access can be granted.",
            }
            msg = state_msgs.get(state, "Verified payment is required to access this feature.")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "code": "PAYMENT_REQUIRED",
                    "payment_state": state,
                    "feature": feature_key,
                    "feature_label": label,
                    "required_plan": entitlements["product_type"],
                    "price_inr": (
                        entitlements["one_time_price_inr"]
                        if entitlements["product_type"] == ProductType.ONE_TIME_WEBSITE.value
                        else entitlements["upgrade_price_inr"]
                    ),
                    "message": msg,
                },
            )

        # Case 2: Paid Basic trying to access Pro ERP module
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "UPGRADE_REQUIRED",
                "payment_state": state,
                "feature": feature_key,
                "feature_label": label,
                "required_plan": ProductType.MONTHLY_SUBSCRIPTION.value,
                "price_inr": entitlements["upgrade_price_inr"],
                "message": (
                    f"{label} is included in the PharmaWeb Subscription "
                    f"(₹{entitlements['upgrade_price_inr']}/month). Upgrade from Subscription & Payments to unlock it."
                ),
            },
        )

    return dependency
