from collections.abc import Callable
from datetime import timezone

from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import TenantContext, require_tenant_user
from app.core.security import utcnow
from app.models import ProductType, Subscription, SubscriptionStatus

BASIC_FEATURES = {
    "dashboard": True,
    "pharmacy_details": True,
    "stock_management": True,
    "subscription_payments": True,
    "support": True,
    "settings": True,
    "website_export": True,
}

PRO_FEATURES = {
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


def get_company_entitlements(db: Session, company_id: str | None) -> dict:
    settings = get_settings()
    if not company_id:
        all_features = {**BASIC_FEATURES, **PRO_FEATURES}
        return {
            "tier": "pro",
            "product_type": ProductType.MONTHLY_SUBSCRIPTION.value,
            "status": SubscriptionStatus.ACTIVE.value,
            "is_expired": False,
            "expires_at": None,
            "upgrade_price_inr": settings.MONTHLY_SUBSCRIPTION_PRICE_INR,
            "one_time_price_inr": settings.ONE_TIME_WEBSITE_PRICE_INR,
            "features": all_features,
        }

    sub = (
        db.query(Subscription)
        .filter(Subscription.company_id == company_id)
        .order_by(Subscription.created_at.desc())
        .first()
    )
    now = utcnow()
    expires_at = sub.expires_at if sub else None
    if expires_at and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    is_expired = bool(expires_at and expires_at < now)
    product_type = sub.product_type if sub else ProductType.ONE_TIME_WEBSITE.value
    sub_status = sub.status if sub else SubscriptionStatus.PENDING_PAYMENT.value

    is_pro = (
        product_type == ProductType.MONTHLY_SUBSCRIPTION.value
        and sub_status in {SubscriptionStatus.ACTIVE.value, SubscriptionStatus.TRIAL.value}
        and not is_expired
    )

    features = {**BASIC_FEATURES}
    for key in PRO_FEATURES:
        features[key] = is_pro

    return {
        "tier": "pro" if is_pro else "basic",
        "product_type": product_type,
        "status": "expired" if (is_expired and sub_status == SubscriptionStatus.ACTIVE.value) else sub_status,
        "is_expired": is_expired,
        "expires_at": expires_at.isoformat() if expires_at else None,
        "upgrade_price_inr": settings.MONTHLY_SUBSCRIPTION_PRICE_INR,
        "one_time_price_inr": settings.ONE_TIME_WEBSITE_PRICE_INR,
        "features": features,
    }


def require_entitlement(feature_key: str) -> Callable:
    """Server-side subscription entitlement guard. Super admins bypass tenant feature gates."""

    def dependency(
        ctx: TenantContext = Depends(require_tenant_user),
        db: Session = Depends(get_db),
    ) -> TenantContext:
        if ctx.is_super_admin:
            return ctx
        entitlements = get_company_entitlements(db, ctx.company_id)
        if not entitlements["features"].get(feature_key, False):
            label = FEATURE_LABELS.get(feature_key, feature_key.replace("_", " ").title())
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "code": "UPGRADE_REQUIRED",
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
        return ctx

    return dependency
