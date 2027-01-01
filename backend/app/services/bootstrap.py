from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import PlatformSetting, Role, RoleName

DEFAULT_ROLES = [
    (RoleName.SUPER_ADMIN.value, "Platform super administrator with cross-tenant access"),
    (RoleName.PHARMACY_OWNER.value, "Pharmacy tenant owner with full pharmacy permissions"),
    (RoleName.PHARMACIST.value, "Registered pharmacist managing medicines, batches, and billing"),
    (RoleName.PHARMACY_STAFF.value, "Pharmacy staff handling POS billing and stock lookups"),
]

DEFAULT_DISCLOSURE_FIELDS = {
    "items": [
        {
            "key": "pharmacy_identity",
            "label": "Pharmacy name & licensed premises address",
            "description": "Display the exact trade name and full physical address matching your drug licence.",
            "required": True,
        },
        {
            "key": "contact_info",
            "label": "Public contact phone & email",
            "description": "Provide a reachable contact number and email for customer queries.",
            "required": True,
        },
        {
            "key": "drug_licence",
            "label": "Drug licence number & holder details",
            "description": "Enter valid retail drug licence details (e.g., Form 20/21 or applicable state licence) and upload proof for private review.",
            "required": True,
        },
        {
            "key": "registered_pharmacist",
            "label": "Registered pharmacist name & registration number",
            "description": "Maintain current State Pharmacy Council registration details for the responsible pharmacist.",
            "required": True,
        },
        {
            "key": "pharmacist_photo",
            "label": "Registered pharmacist photograph (optional/configurable)",
            "description": "Upload a clear photograph if required by your local regulatory authority or store policy.",
            "required": False,
        },
        {
            "key": "stock_publication",
            "label": "Recent medicine availability publication",
            "description": "Regularly publish updated stock availability so customers see a fresh timestamp.",
            "required": True,
        },
    ],
    "regulatory_note": (
        "Regulatory fields are configurable. Always verify current disclosure requirements against "
        "signed government orders, applicable state drug control notifications, and the Drugs and "
        "Cosmetics Rules. PharmaWeb does not claim government approval or automatic legal compliance."
    ),
}


def ensure_system_defaults(db: Session) -> None:
    for role_name, desc in DEFAULT_ROLES:
        existing = db.query(Role).filter(Role.name == role_name).first()
        if not existing:
            db.add(Role(name=role_name, description=desc))

    settings = get_settings()
    defaults = [
        (
            "pricing",
            {
                "one_time_website_inr": settings.ONE_TIME_WEBSITE_PRICE_INR,
                "monthly_subscription_inr": settings.MONTHLY_SUBSCRIPTION_PRICE_INR,
                "additional_branch_inr": settings.ADDITIONAL_BRANCH_PRICE_INR,
                "annual_subscription_inr": None,
                "annual_subscription_active": False,
                "default_staff_limit": settings.DEFAULT_STAFF_LIMIT,
                "default_branch_limit": 1,
            },
            "Product pricing configuration in INR (annual plan remains inactive until approved)",
        ),
        (
            "subscription_policies",
            {
                "allow_trial": False,
                "grace_period_days": 0,
                "require_pharmacy_approval": False,
                "maintenance_mode": False,
            },
            "Subscription lifecycle and platform access policies",
        ),
        (
            "tax_config",
            {
                "platform_legal_name": settings.PLATFORM_LEGAL_NAME,
                "platform_address": settings.PLATFORM_ADDRESS,
                "platform_state": settings.PLATFORM_STATE,
                "platform_gstin": settings.PLATFORM_GSTIN,
                "platform_gst_rate": settings.PLATFORM_GST_RATE,
            },
            "PharmaWeb seller tax/invoice configuration (never invent GSTIN)",
        ),
        (
            "payment_instructions",
            {
                "provider": settings.PAYMENT_PROVIDER,
                "upi_id": settings.MANUAL_UPI_ID,
                "payee_name": settings.MANUAL_UPI_PAYEE_NAME,
                "instructions": (
                    "Complete the UPI transfer using the ID above, then submit the 12-digit UTR / "
                    "transaction reference ID below for manual verification by the PharmaWeb team."
                ),
            },
            "Manual UPI payment instructions",
        ),
        (
            "disclosure_checklist",
            DEFAULT_DISCLOSURE_FIELDS,
            "Configurable pharmacy public disclosure checklist",
        ),
    ]
    for key, val, desc in defaults:
        if not db.get(PlatformSetting, key):
            db.add(PlatformSetting(key=key, value_json=val, description=desc))
    db.commit()
