"""Development-only seed script for PharmaWeb.

IMPORTANT:
- Only runs when ALLOW_DEMO_SEED=true or --dev-only flag is passed.
- Uses clearly synthetic DEMO identifiers (never real drug licences or registrations).
- Never ships default production super-admin passwords; reads from env vars or prompts interactively.
"""
import argparse
import os
import sys
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(ROOT))

from app.core.config import get_settings  # noqa: E402
from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.core.security import hash_password, utcnow  # noqa: E402
from app.models import (  # noqa: E402
    Company,
    Customer,
    DrugLicence,
    InventoryTransaction,
    Medicine,
    MedicineBatch,
    PharmacyBranch,
    PharmacyWebsite,
    ProductType,
    RegisteredPharmacist,
    Role,
    RoleName,
    StockPublication,
    Subscription,
    SubscriptionStatus,
    Supplier,
    TenantStatus,
    User,
)
from app.services.bootstrap import ensure_system_defaults  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="Seed development-only demo data for PharmaWeb.")
    parser.add_argument("--dev-only", action="store_true", help="Confirm this is a local development database.")
    args = parser.parse_args()

    settings = get_settings()
    if settings.APP_ENV == "production" and not settings.ALLOW_DEMO_SEED:
        print("Refusing to seed demo data in production.")
        sys.exit(1)
    if not args.dev_only and not settings.ALLOW_DEMO_SEED:
        print("Pass --dev-only or set ALLOW_DEMO_SEED=true to seed demo data.")
        sys.exit(1)

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        ensure_system_defaults(db)

        # Optional Super Admin from environment (NO hardcoded default password in prod)
        admin_email = os.getenv("SEED_SUPER_ADMIN_EMAIL") or settings.SEED_SUPER_ADMIN_EMAIL
        admin_pass = os.getenv("SEED_SUPER_ADMIN_PASSWORD") or settings.SEED_SUPER_ADMIN_PASSWORD
        if admin_email and admin_pass:
            if not db.query(User).filter(User.email == admin_email.lower()).first():
                admin_role = db.query(Role).filter(Role.name == RoleName.SUPER_ADMIN.value).first()
                db.add(
                    User(
                        role_id=admin_role.id,
                        role_name=RoleName.SUPER_ADMIN.value,
                        full_name="PharmaWeb Platform Admin",
                        email=admin_email.lower(),
                        password_hash=hash_password(admin_pass),
                        is_active=True,
                    )
                )
                print(f"Created super-admin: {admin_email}")

        # Demo pharmacy tenant (explicitly synthetic)
        demo_email = "owner@demo-pharmaweb.example"
        if (
            db.query(User).filter(User.email == demo_email).first()
            or db.query(Company).filter(Company.slug == "arogya-demo-medical").first()
        ):
            print("Demo pharmacy already exists. Skipping duplicate seed.")
            db.commit()
            return

        owner_role = db.query(Role).filter(Role.name == RoleName.PHARMACY_OWNER.value).first()
        company = Company(
            name="Arogya Demo Medical Store",
            legal_name="Arogya Demo Pharmacy (Synthetic Dev Data)",
            slug="arogya-demo-medical",
            owner_name="Demo Pharmacy Owner",
            email=demo_email,
            phone="+91 90000 00000",
            gstin="09ABCDE1234F1Z5",
            state="Uttar Pradesh",
            status=TenantStatus.ACTIVE.value,
            plan_type=ProductType.MONTHLY_SUBSCRIPTION.value,
        )
        db.add(company)
        db.flush()

        branch = PharmacyBranch(
            company_id=company.id,
            name="Arogya Demo Medical Store",
            code="MAIN",
            slug="arogya-demo-medical",
            address_line1="Shop 12, Demo Market Complex",
            city="Lucknow",
            district="Lucknow",
            state="Uttar Pradesh",
            pincode="226001",
            phone="+91 90000 00000",
            email=demo_email,
            whatsapp_number="+91 90000 00000",
            opening_hours="9:00 AM - 9:30 PM (Mon - Sun)",
            gstin="09ABCDE1234F1Z5",
            is_primary=True,
            is_active=True,
        )
        db.add(branch)
        db.flush()

        db.add(
            DrugLicence(
                company_id=company.id,
                branch_id=branch.id,
                licence_type="Retail Drug Licence (Form 20/21)",
                licence_number="DEMO-LIC-NOT-REAL-001",
                holder_name="Demo Licence Holder",
                issuing_authority="State Drug Licensing Authority (Demo)",
                issued_date=date.today() - timedelta(days=365),
                valid_until=date.today() + timedelta(days=730),
                verification_status="verified",
                display_on_public_site=True,
            )
        )
        db.add(
            RegisteredPharmacist(
                company_id=company.id,
                branch_id=branch.id,
                full_name="Demo Registered Pharmacist",
                registration_number="DEMO-REG-0001",
                council_name="State Pharmacy Council (Demo)",
                qualification="B.Pharm",
                valid_until=date.today() + timedelta(days=500),
                verification_status="verified",
                is_primary=True,
                display_on_public_site=True,
            )
        )
        db.add(
            PharmacyWebsite(
                company_id=company.id,
                branch_id=branch.id,
                slug="arogya-demo-medical",
                theme="emerald_clinical",
                tagline="Genuine medicines & transparent care — Synthetic Demo Store",
                about_text="This is a development-only demo pharmacy storefront powered by PharmaWeb. All licence numbers and pharmacist records shown here are synthetic placeholders.",
                seo_title="Arogya Demo Medical Store | Powered by PharmaWeb",
                seo_description="Demo pharmacy disclosure page and medicine availability catalogue.",
                is_published=True,
                last_published_at=utcnow(),
                last_stock_published_at=utcnow(),
            )
        )
        db.add(
            Subscription(
                company_id=company.id,
                product_type=ProductType.MONTHLY_SUBSCRIPTION.value,
                status=SubscriptionStatus.ACTIVE.value,
                price_inr=Decimal("499.00"),
                staff_limit=3,
                branch_limit=1,
                starts_at=utcnow(),
                expires_at=utcnow() + timedelta(days=30),
                notes="Development seed active subscription",
            )
        )

        demo_pass = os.getenv("DEMO_OWNER_PASSWORD", "DemoPass@2026")
        owner = User(
            company_id=company.id,
            branch_id=branch.id,
            role_id=owner_role.id,
            role_name=RoleName.PHARMACY_OWNER.value,
            full_name="Demo Pharmacy Owner",
            email=demo_email,
            phone="+91 90000 00000",
            password_hash=hash_password(demo_pass),
            is_active=True,
        )
        db.add(owner)
        db.flush()

        db.add(
            Supplier(
                company_id=company.id,
                name="Sample Pharma Distributors (Demo)",
                contact_person="Demo Manager",
                phone="+91 90000 00001",
                email="supplier@demo.local",
                gstin="09SUPPL1234F1Z2",
                address="Industrial Area, Lucknow",
            )
        )
        db.add(
            Customer(
                company_id=company.id,
                name="Sample Retail Customer",
                phone="+91 90000 00002",
                state="Uttar Pradesh",
            )
        )

        sample_meds = [
            ("Dolo-650", "Paracetamol", "Paracetamol 650mg", "Micro Labs", "650mg", "Tablet", "3004", "12.00", "890123456001", "Fever & Pain", "BATCH-D26A", date.today() + timedelta(days=300), "22.00", "32.00", "34.00", 80),
            ("Pan-D", "Pantoprazole + Domperidone", "Pantoprazole 40mg + Domperidone 30mg", "Alkem", "40mg/30mg", "Capsule", "3004", "12.00", "890123456002", "Gastro", "BATCH-PD44", date.today() + timedelta(days=45), "128.00", "195.00", "210.00", 24),
            ("Azithral 500", "Azithromycin", "Azithromycin 500mg", "Alembic", "500mg", "Tablet", "3004", "12.00", "890123456003", "Antibiotic", "BATCH-AZ11", date.today() + timedelta(days=220), "78.00", "122.00", "130.00", 8),
            ("ORS Electral", "Oral Rehydration Salts", "WHO Formula ORS", "FDC", "21.8g", "Sachet", "3004", "5.00", "890123456004", "Hydration", "BATCH-OR09", date.today() + timedelta(days=400), "14.00", "22.00", "23.00", 60),
            ("Cetirizine 10", "Cetirizine HCl", "Cetirizine 10mg", "Cipla", "10mg", "Tablet", "3004", "12.00", "890123456005", "Allergy", "BATCH-CT02", date.today() - timedelta(days=15), "12.00", "20.00", "22.00", 5),
        ]
        for brand, generic, comp, mfg, strength, form, hsn, gst, bc, cat, bno, exp, pp, sp, mrp, qty in sample_meds:
            med = Medicine(
                company_id=company.id,
                brand_name=brand,
                generic_name=generic,
                composition=comp,
                manufacturer=mfg,
                strength=strength,
                dosage_form=form,
                hsn_code=hsn,
                gst_rate=Decimal(gst),
                barcode=bc,
                category=cat,
                show_on_public_site=True,
            )
            db.add(med)
            db.flush()
            batch = MedicineBatch(
                company_id=company.id,
                branch_id=branch.id,
                medicine_id=med.id,
                batch_number=bno,
                expiry_date=exp,
                purchase_price=Decimal(pp),
                selling_price=Decimal(sp),
                mrp=Decimal(mrp),
                available_qty=qty,
                min_stock_threshold=15,
            )
            db.add(batch)
            db.flush()
            db.add(
                InventoryTransaction(
                    company_id=company.id,
                    branch_id=branch.id,
                    medicine_id=med.id,
                    batch_id=batch.id,
                    tx_type="opening_stock",
                    quantity_change=qty,
                    balance_after=qty,
                    reference_type="seed",
                    notes="Development seed opening stock",
                    created_by_id=owner.id,
                )
            )

        db.add(
            StockPublication(
                company_id=company.id,
                branch_id=branch.id,
                medicine_count=5,
                in_stock_count=4,
                published_by_id=owner.id,
                notes="Initial demo publication",
            )
        )
        db.commit()
        print("Seeded development demo pharmacy successfully!")
        print(f"  Demo owner email: {demo_email}")
        print(f"  Demo password:    {demo_pass}")
        print("  Public URL slug:  /p/arogya-demo-medical")
        if not admin_email:
            print("  Tip: Set SEED_SUPER_ADMIN_EMAIL and SEED_SUPER_ADMIN_PASSWORD to create a local super-admin.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
