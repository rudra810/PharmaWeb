from datetime import date, datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models import DrugLicence, PharmacyBranch, PharmacyWebsite, PlatformSetting, RegisteredPharmacist
from app.services.bootstrap import DEFAULT_DISCLOSURE_FIELDS


def evaluate_compliance(db: Session, branch: PharmacyBranch) -> dict:
    setting = db.get(PlatformSetting, "disclosure_checklist")
    schema = setting.value_json if setting and setting.value_json else DEFAULT_DISCLOSURE_FIELDS
    configured_items = schema.get("items", DEFAULT_DISCLOSURE_FIELDS["items"])

    licences = db.query(DrugLicence).filter(DrugLicence.branch_id == branch.id).all()
    pharmacists = db.query(RegisteredPharmacist).filter(RegisteredPharmacist.branch_id == branch.id).all()
    website = db.query(PharmacyWebsite).filter(PharmacyWebsite.branch_id == branch.id).first()

    today = date.today()
    expiring_licences = []
    expired_licences = []
    for l in licences:
        if l.valid_until:
            days_left = (l.valid_until - today).days
            if days_left < 0:
                expired_licences.append(
                    {"id": l.id, "licence_number": l.licence_number, "licence_type": l.licence_type, "valid_until": l.valid_until.isoformat(), "days_left": days_left}
                )
            elif days_left <= 60:
                expiring_licences.append(
                    {"id": l.id, "licence_number": l.licence_number, "licence_type": l.licence_type, "valid_until": l.valid_until.isoformat(), "days_left": days_left}
                )

    has_identity = bool(branch.name and branch.address_line1 and branch.city and branch.state and branch.pincode)
    has_contact = bool(branch.phone and branch.email)
    has_licence = any(bool(l.licence_number and l.holder_name) for l in licences)
    licence_pending = any(l.verification_status == "pending" for l in licences) or (not licences)
    licence_verified = any(l.verification_status == "verified" for l in licences)
    has_pharmacist = any(bool(p.full_name and p.registration_number) for p in pharmacists)
    has_photo = any(bool(p.photo_url) for p in pharmacists)

    last_pub = website.last_stock_published_at if website else None
    if last_pub and last_pub.tzinfo is None:
        last_pub = last_pub.replace(tzinfo=timezone.utc)
    overdue_cutoff = datetime.now(timezone.utc) - timedelta(days=branch.stock_update_reminder_days or 7)
    stock_overdue = last_pub is None or last_pub < overdue_cutoff

    # Adjust requirement hint based on retail/wholesale classification (configurable — never hardcodes legal rules)
    classification = (branch.licence_classification or "retail").lower()
    pharmacist_required = classification in {"retail", "retail_and_wholesale"}

    checks_map = {
        "pharmacy_identity": ("complete" if has_identity else "missing"),
        "contact_info": ("complete" if has_contact else "missing"),
        "drug_licence": (
            "expired"
            if (expired_licences and not any(not l.valid_until or l.valid_until >= today for l in licences))
            else ("complete" if (has_licence and licence_verified) else ("pending_verification" if has_licence else "missing"))
        ),
        "registered_pharmacist": ("complete" if has_pharmacist else ("missing" if pharmacist_required else "optional_missing")),
        "pharmacist_photo": ("complete" if has_photo else "optional_missing"),
        "stock_publication": ("overdue" if stock_overdue else "complete"),
    }

    checklist = []
    missing_count = 0
    pending_count = 0
    complete_required = 0
    required_total = 0

    for item in configured_items:
        key = item["key"]
        required = bool(item.get("required", True))
        if key == "registered_pharmacist":
            required = pharmacist_required
        status_val = checks_map.get(key, "missing")
        if required:
            required_total += 1
            if status_val == "complete":
                complete_required += 1
            elif status_val == "pending_verification":
                pending_count += 1
            else:
                missing_count += 1
        checklist.append(
            {
                "key": key,
                "label": item["label"],
                "description": item.get("description", ""),
                "required": required,
                "status": status_val,
            }
        )

    if missing_count == 0 and pending_count == 0 and not stock_overdue and not expired_licences:
        overall = "complete"
    elif expired_licences:
        overall = "incomplete"
    elif stock_overdue and missing_count == 0:
        overall = "stock_update_overdue"
    elif pending_count > 0 and missing_count == 0:
        overall = "pending_verification"
    else:
        overall = "incomplete"

    return {
        "overall_status": overall,
        "licence_classification": classification,
        "score_percent": int(round((complete_required / required_total) * 100)) if required_total else 100,
        "information_complete": missing_count == 0 and not stock_overdue and not expired_licences,
        "information_missing_count": missing_count,
        "documents_pending_verification": licence_pending,
        "expiring_licences": expiring_licences,
        "expired_licences": expired_licences,
        "stock_update_overdue": stock_overdue,
        "last_stock_published_at": last_pub.isoformat() if last_pub else None,
        "last_verification_date": branch.compliance_verified_at.isoformat() if branch.compliance_verified_at else None,
        "checklist": checklist,
        "regulatory_note": schema.get("regulatory_note", DEFAULT_DISCLOSURE_FIELDS["regulatory_note"]),
    }
