"""Idempotent seed script to create the two official PharmaWeb DEMO pharmacy accounts.

Accounts created (real database records with complete tenant isolation):
  1. One-Time Package: Sharma Medical Store (demo.onetime@pharmaweb.in)
  2. Monthly Subscription: Gupta Pharma & General Store (demo.subscription@pharmaweb.in)

SAFETY GUARANTEES:
- Works against both PostgreSQL (via DATABASE_URL) and SQLite.
- Never modifies, deletes, or interferes with existing customer/production records.
- Uses clearly synthetic DEMO drug licences, pharmacist registrations, GSTINs, and customer labels.
- Marks both companies with is_demo=True and payments with provider='demo'.
- Never calls Razorpay APIs or triggers real billing/refunds.
- Idempotent: re-running skips existing demo tenants safely.

Usage:
  backend\\.venv\\Scripts\\python.exe scripts\\seed_demo_accounts.py --confirm
"""
from __future__ import annotations

import argparse
import sys
from datetime import date, datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy.orm import Session  # noqa: E402

from app.core.database import SessionLocal  # noqa: E402
from app.core.security import hash_password, utcnow  # noqa: E402
from app.models import (  # noqa: E402
    AuditLog,
    Company,
    Customer,
    DrugLicence,
    InventoryTransaction,
    Medicine,
    MedicineBatch,
    Payment,
    PaymentState,
    PaymentStatus,
    PharmacyBranch,
    PharmacyWebsite,
    ProductType,
    Purchase,
    PurchaseItem,
    RegisteredPharmacist,
    Role,
    RoleName,
    Sale,
    SaleItem,
    StockPublication,
    Subscription,
    SubscriptionStatus,
    Supplier,
    TenantStatus,
    User,
)
from app.services.bootstrap import ensure_system_defaults  # noqa: E402
from app.services.saas_invoice import generate_saas_invoice_for_payment  # noqa: E402


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


# (brand, generic, composition, manufacturer, strength, form, pack, hsn, gst, barcode, category, schedule, pp, sp, mrp, qty, min_qty, rack, mfg_days_ago, exp_days_delta)
ONETIME_MEDICINES = [
    ("Dolo-650", "Paracetamol", "Paracetamol 650mg", "Micro Labs", "650mg", "Tablet", "15 tabs", "3004", "12.00", "890100100001", "Fever & Pain", "OTC / Non-Rx", "21.00", "30.00", "33.50", 95, 20, "A1", 120, 420),
    ("Crocin Advance", "Paracetamol", "Paracetamol 500mg Optizorb", "GSK", "500mg", "Tablet", "15 tabs", "3004", "12.00", "890100100002", "Fever & Pain", "OTC / Non-Rx", "14.50", "20.00", "22.00", 60, 15, "A1", 90, 380),
    ("Combiflam", "Ibuprofen + Paracetamol", "Ibuprofen 400mg + Paracetamol 325mg", "Sanofi", "400/325mg", "Tablet", "20 tabs", "3004", "12.00", "890100100003", "Fever & Pain", "Schedule H", "29.00", "42.00", "46.00", 48, 12, "A2", 150, 320),
    ("Azithral 500", "Azithromycin", "Azithromycin 500mg", "Alembic", "500mg", "Tablet", "5 tabs", "3004", "12.00", "890100100004", "Antibiotics", "Schedule H", "78.00", "118.00", "130.00", 18, 10, "B1", 180, 290),
    ("Augmentin 625 Duo", "Amoxicillin + Clavulanic Acid", "Amoxicillin 500mg + Clavulanate 125mg", "GSK", "625mg", "Tablet", "10 tabs", "3004", "12.00", "890100100005", "Antibiotics", "Schedule H", "145.00", "202.00", "223.00", 9, 12, "B1", 210, 210),
    ("Taxim-O 200", "Cefixime", "Cefixime 200mg", "Alkem", "200mg", "Tablet", "10 tabs", "3004", "12.00", "890100100006", "Antibiotics", "Schedule H", "74.00", "108.00", "119.00", 26, 10, "B2", 110, 310),
    ("Pan-D", "Pantoprazole + Domperidone", "Pantoprazole 40mg + Domperidone 30mg", "Alkem", "40/30mg", "Capsule", "15 caps", "3004", "12.00", "890100100007", "Gastro", "Schedule H", "128.00", "188.00", "210.00", 34, 15, "C1", 240, 55),
    ("Omez 20", "Omeprazole", "Omeprazole 20mg", "Dr. Reddy's", "20mg", "Capsule", "20 caps", "3004", "12.00", "890100100008", "Gastro", "Schedule H", "38.00", "56.00", "62.00", 52, 15, "C1", 95, 410),
    ("Gelusil MPS", "Antacid Suspension", "Aluminium + Magnesium Hydroxide + Simethicone", "Pfizer", "200ml", "Syrup", "1 bottle", "3004", "12.00", "890100100009", "Gastro", "OTC / Non-Rx", "84.00", "120.00", "134.00", 22, 8, "C2", 140, 275),
    ("Digene Mint", "Antacid Chewable", "Magaldrate + Simethicone", "Abbott", "15 tabs", "Tablet", "15 tabs", "3004", "12.00", "890100100010", "Gastro", "OTC / Non-Rx", "16.00", "23.00", "25.50", 70, 15, "C2", 65, 450),
    ("Cetirizine 10", "Cetirizine HCl", "Cetirizine 10mg", "Cipla", "10mg", "Tablet", "10 tabs", "3004", "12.00", "890100100011", "Allergy", "Schedule H", "11.00", "18.00", "21.00", 6, 15, "D1", 400, -18),
    ("Montair LC", "Montelukast + Levocetirizine", "Montelukast 10mg + Levocetirizine 5mg", "Cipla", "10/5mg", "Tablet", "10 tabs", "3004", "12.00", "890100100012", "Allergy", "Schedule H", "132.00", "195.00", "215.00", 30, 10, "D1", 100, 360),
    ("Allegra 120", "Fexofenadine", "Fexofenadine 120mg", "Sanofi", "120mg", "Tablet", "10 tabs", "3004", "12.00", "890100100013", "Allergy", "Schedule H", "148.00", "212.00", "234.00", 20, 8, "D2", 130, 305),
    ("Telma 40", "Telmisartan", "Telmisartan 40mg", "Glenmark", "40mg", "Tablet", "15 tabs", "3004", "12.00", "890100100014", "Cardiac", "Schedule H", "142.00", "208.00", "232.00", 40, 10, "E1", 80, 480),
    ("Amlong 5", "Amlodipine", "Amlodipine 5mg", "Micro Labs", "5mg", "Tablet", "15 tabs", "3004", "12.00", "890100100015", "Cardiac", "Schedule H", "24.00", "38.00", "43.00", 55, 12, "E1", 120, 390),
    ("Glycomet 500 SR", "Metformin", "Metformin 500mg SR", "USV", "500mg", "Tablet", "20 tabs", "3004", "12.00", "890100100016", "Diabetes", "Schedule H", "30.00", "44.00", "49.50", 62, 15, "E2", 105, 430),
    ("Shelcal 500", "Calcium + Vitamin D3", "Calcium 500mg + Cholecalciferol 250 IU", "Torrent", "500mg", "Tablet", "15 tabs", "3004", "12.00", "890100100017", "Vitamins", "OTC / Non-Rx", "86.00", "125.00", "139.00", 44, 10, "F1", 160, 340),
    ("Becosules Z", "Vitamin B-Complex + Zinc", "B-Complex + Vitamin C + Zinc", "Pfizer", "20 caps", "Capsule", "20 caps", "3004", "12.00", "890100100018", "Vitamins", "OTC / Non-Rx", "36.00", "51.00", "56.00", 58, 15, "F1", 75, 445),
    ("Limcee 500", "Vitamin C", "Ascorbic Acid 500mg", "Abbott", "500mg", "Chewable", "15 tabs", "3004", "12.00", "890100100019", "Vitamins", "OTC / Non-Rx", "16.00", "23.00", "26.00", 85, 20, "F2", 50, 500),
    ("Benadryl Cough", "Diphenhydramine Syrup", "Diphenhydramine + Ammonium Chloride", "J&J", "100ml", "Syrup", "1 bottle", "3004", "12.00", "890100100020", "Respiratory", "OTC / Non-Rx", "88.00", "128.00", "140.00", 25, 8, "G1", 230, 62),
    ("Asthalin Inhaler", "Salbutamol", "Salbutamol 100mcg HFA", "Cipla", "100mcg", "Inhaler", "200 doses", "3004", "12.00", "890100100021", "Respiratory", "Schedule H", "112.00", "158.00", "174.00", 14, 6, "G1", 140, 330),
    ("Betadine Ointment", "Povidone Iodine", "Povidone Iodine 5% w/w", "Win-Medicare", "20g", "Ointment", "1 tube", "3004", "12.00", "890100100022", "Dermatology", "OTC / Non-Rx", "76.00", "112.00", "125.00", 28, 8, "H1", 125, 395),
    ("ORS Electral", "Oral Rehydration Salts", "WHO Formula ORS 21.8g", "FDC", "21.8g", "Sachet", "1 sachet", "3004", "5.00", "890100100023", "Hydration", "OTC / Non-Rx", "14.50", "22.00", "23.50", 110, 25, "H2", 60, 490),
    ("Refresh Tears", "Carboxymethylcellulose", "CMC 0.5% Eye Drops", "Allergan", "10ml", "Eye Drops", "1 vial", "3004", "12.00", "890100100024", "Eye Care", "OTC / Non-Rx", "106.00", "149.00", "165.00", 19, 8, "I1", 195, 78),
]

SUBSCRIPTION_MEDICINES = [
    ("Dolo-650", "Paracetamol", "Paracetamol 650mg", "Micro Labs", "650mg", "Tablet", "15 tabs", "3004", "12.00", "890200200001", "Fever & Pain", "OTC / Non-Rx", "20.50", "30.50", "33.50", 140, 25, "R1", 100, 450),
    ("Calpol 500", "Paracetamol", "Paracetamol 500mg", "GSK", "500mg", "Tablet", "15 tabs", "3004", "12.00", "890200200002", "Fever & Pain", "OTC / Non-Rx", "11.00", "16.00", "18.00", 120, 20, "R1", 80, 420),
    ("Zerodol SP", "Aceclofenac + Paracetamol + Serratiopeptidase", "Aceclofenac 100mg + Para 325mg + Serra 15mg", "Ipca", "100/325/15mg", "Tablet", "10 tabs", "3004", "12.00", "890200200003", "Fever & Pain", "Schedule H", "78.00", "116.00", "129.00", 65, 15, "R2", 125, 360),
    ("Brufen 400", "Ibuprofen", "Ibuprofen 400mg", "Abbott", "400mg", "Tablet", "15 tabs", "3004", "12.00", "890200200004", "Fever & Pain", "Schedule H", "15.00", "22.50", "25.00", 54, 15, "R2", 150, 310),
    ("Azee 500", "Azithromycin", "Azithromycin 500mg", "Cipla", "500mg", "Tablet", "5 tabs", "3004", "12.00", "890200200005", "Antibiotics", "Schedule H", "76.00", "116.00", "128.00", 42, 12, "S1", 140, 340),
    ("Moxikind CV 625", "Amoxicillin + Clavulanic Acid", "Amoxicillin 500mg + Clavulanate 125mg", "Mankind", "625mg", "Tablet", "10 tabs", "3004", "12.00", "890200200006", "Antibiotics", "Schedule H", "118.00", "178.00", "198.00", 35, 12, "S1", 110, 375),
    ("Cifran 500", "Ciprofloxacin", "Ciprofloxacin 500mg", "Sun Pharma", "500mg", "Tablet", "10 tabs", "3004", "12.00", "890200200007", "Antibiotics", "Schedule H", "34.00", "51.00", "56.00", 48, 15, "S2", 170, 260),
    ("Pan 40", "Pantoprazole", "Pantoprazole 40mg", "Alkem", "40mg", "Tablet", "15 tabs", "3004", "12.00", "890200200008", "Gastro", "Schedule H", "96.00", "142.00", "158.00", 72, 15, "T1", 90, 410),
    ("Rantac 150", "Ranitidine", "Ranitidine 150mg", "JB Chemicals", "150mg", "Tablet", "30 tabs", "3004", "12.00", "890200200009", "Gastro", "Schedule H", "29.00", "43.00", "48.00", 50, 15, "T1", 130, 315),
    ("Eno Regular", "Sodium Bicarbonate + Citric Acid", "Fruit Salt Antacid", "Haleon", "5g", "Sachet", "6 sachets", "3004", "12.00", "890200200010", "Gastro", "OTC / Non-Rx", "36.00", "51.00", "54.00", 88, 20, "T2", 60, 480),
    ("Econorm 250", "Saccharomyces Boulardii", "Probiotic 250mg", "Dr. Reddy's", "250mg", "Sachet", "10 sachets", "3004", "12.00", "890200200011", "Gastro", "OTC / Non-Rx", "195.00", "268.00", "295.00", 11, 12, "T2", 190, 68),
    ("Okacet 10", "Cetirizine", "Cetirizine 10mg", "Cipla", "10mg", "Tablet", "10 tabs", "3004", "12.00", "890200200012", "Allergy", "Schedule H", "11.50", "18.50", "21.00", 76, 15, "U1", 85, 430),
    ("Levocet M", "Levocetirizine + Montelukast", "Levocetirizine 5mg + Montelukast 10mg", "Hetero", "5/10mg", "Tablet", "10 tabs", "3004", "12.00", "890200200013", "Allergy", "Schedule H", "88.00", "134.00", "148.00", 38, 12, "U1", 145, 295),
    ("Atorva 10", "Atorvastatin", "Atorvastatin 10mg", "Zydus", "10mg", "Tablet", "15 tabs", "3004", "12.00", "890200200014", "Cardiac", "Schedule H", "58.00", "86.00", "96.00", 64, 15, "V1", 95, 460),
    ("Ecosprin 75", "Aspirin", "Aspirin 75mg Gastro-resistant", "USV", "75mg", "Tablet", "14 tabs", "3004", "12.00", "890200200015", "Cardiac", "Schedule H", "4.20", "6.00", "6.80", 180, 30, "V1", 70, 510),
    ("Metolar XR 50", "Metoprolol", "Metoprolol Succinate 50mg XR", "Cipla", "50mg", "Tablet", "15 tabs", "3004", "12.00", "890200200016", "Cardiac", "Schedule H", "74.00", "108.00", "120.00", 40, 12, "V2", 120, 370),
    ("Glimepiride 2", "Glimepiride", "Glimepiride 2mg", "Sun Pharma", "2mg", "Tablet", "15 tabs", "3004", "12.00", "890200200017", "Diabetes", "Schedule H", "48.00", "72.00", "80.00", 52, 15, "V2", 105, 395),
    ("Janumet 50/500", "Sitagliptin + Metformin", "Sitagliptin 50mg + Metformin 500mg", "MSD", "50/500mg", "Tablet", "15 tabs", "3004", "12.00", "890200200018", "Diabetes", "Schedule H", "290.00", "412.00", "455.00", 16, 8, "V3", 130, 305),
    ("Zincovit", "Multivitamin + Zinc", "Multivitamin & Multimineral", "Apex", "15 tabs", "Tablet", "15 tabs", "2106", "18.00", "890200200019", "Vitamins", "OTC / Non-Rx", "72.00", "104.00", "115.00", 84, 20, "W1", 80, 440),
    ("Neurobion Forte", "Vitamin B Complex", "B1+B2+B3+B5+B6+B12", "P&G", "30 tabs", "Tablet", "30 tabs", "3004", "12.00", "890200200020", "Vitamins", "OTC / Non-Rx", "29.00", "42.00", "46.50", 90, 20, "W1", 70, 470),
    ("Uprise D3 60K", "Cholecalciferol", "Vitamin D3 60000 IU", "Alkem", "60K IU", "Capsule", "4 caps", "3004", "12.00", "890200200021", "Vitamins", "OTC / Non-Rx", "92.00", "134.00", "148.00", 46, 12, "W2", 115, 385),
    ("Ascoril LS", "Ambroxol + Levosalbutamol + Guaifenesin", "Expectorant Syrup", "Glenmark", "100ml", "Syrup", "1 bottle", "3004", "12.00", "890200200022", "Respiratory", "Schedule H", "86.00", "126.00", "139.00", 30, 10, "X1", 215, 58),
    ("Budecort 200", "Budesonide", "Budesonide 200mcg Inhaler", "Cipla", "200mcg", "Inhaler", "200 doses", "3004", "12.00", "890200200023", "Respiratory", "Schedule H", "295.00", "405.00", "445.00", 9, 8, "X1", 150, 285),
    ("Volini Gel", "Diclofenac Gel", "Diclofenac + Linseed Oil + Menthol", "Sun Pharma", "30g", "Gel", "1 tube", "3004", "12.00", "890200200024", "Dermatology", "OTC / Non-Rx", "79.00", "114.00", "126.00", 42, 12, "Y1", 95, 420),
    ("Soframycin Cream", "Framycetin Sulphate", "Framycetin 1% w/w", "Sanofi", "30g", "Cream", "1 tube", "3004", "12.00", "890200200025", "Dermatology", "Schedule H", "38.00", "55.00", "61.00", 34, 10, "Y1", 410, -12),
    ("Calpol Paediatric", "Paracetamol Suspension", "Paracetamol 120mg/5ml", "GSK", "60ml", "Syrup", "1 bottle", "3004", "12.00", "890200200026", "Pediatric", "OTC / Non-Rx", "31.00", "44.00", "48.50", 40, 10, "Z1", 100, 395),
]


def _seed_one_time_demo(db: Session, owner_role: Role, summary: dict) -> None:
    email = "demo.onetime@pharmaweb.in"
    slug = "sharma-medical-store-demo"
    if db.query(User).filter(User.email == email).first() or db.query(Company).filter(Company.slug == slug).first():
        summary["one_time"] = {"status": "already_exists", "email": email}
        return

    now = utcnow()
    purchased_at = now - timedelta(days=15)
    today = date.today()

    company = Company(
        name="Sharma Medical Store",
        legal_name="Sharma Medical Store",
        slug=slug,
        owner_name="Rahul Sharma",
        email=email,
        phone="9876543210",
        gstin="09DEMO0001A1Z5",
        state="Uttar Pradesh",
        status=TenantStatus.ACTIVE.value,
        plan_type=ProductType.ONE_TIME_WEBSITE.value,
        is_demo=True,
        notes="DEMO ACCOUNT — One-Time Package (Synthetic Data; No Real Razorpay Billing)",
    )
    db.add(company)
    db.flush()

    branch = PharmacyBranch(
        company_id=company.id,
        name="Sharma Medical Store",
        code="MAIN",
        slug=slug,
        address_line1="Shop No. 14, Sample Market Road",
        address_line2="Gomti Nagar",
        city="Lucknow",
        district="Lucknow",
        state="Uttar Pradesh",
        pincode="226010",
        phone="9876543210",
        email=email,
        whatsapp_number="9876543210",
        opening_hours="8:30 AM - 10:00 PM (Daily)",
        gstin="09DEMO0001A1Z5",
        pan_number="DEMOP0001A",
        business_type="proprietorship",
        licence_classification="retail",
        invoice_prefix="SMS",
        is_primary=True,
        is_active=True,
        compliance_verified_at=purchased_at,
    )
    db.add(branch)
    db.flush()

    owner = User(
        company_id=company.id,
        branch_id=branch.id,
        role_id=owner_role.id,
        role_name=RoleName.PHARMACY_OWNER.value,
        full_name="Rahul Sharma",
        email=email,
        phone="9876543210",
        password_hash=hash_password("Demo@12345"),
        is_active=True,
    )
    db.add(owner)
    db.flush()

    db.add_all([
        DrugLicence(
            company_id=company.id,
            branch_id=branch.id,
            licence_type="Retail Drug Licence (Form 20)",
            licence_number="DEMO-UP-LKO-20-00101",
            holder_name="Rahul Sharma",
            issuing_authority="State Drug Licensing Authority, Lucknow (DEMO)",
            issued_date=today - timedelta(days=400),
            valid_until=today + timedelta(days=1060),
            verification_status="verified",
            verification_notes="Synthetic demo record",
            verified_at=purchased_at,
            display_on_public_site=True,
        ),
        DrugLicence(
            company_id=company.id,
            branch_id=branch.id,
            licence_type="Retail Drug Licence (Form 21)",
            licence_number="DEMO-UP-LKO-21-00102",
            holder_name="Rahul Sharma",
            issuing_authority="State Drug Licensing Authority, Lucknow (DEMO)",
            issued_date=today - timedelta(days=400),
            valid_until=today + timedelta(days=1060),
            verification_status="verified",
            verification_notes="Synthetic demo record",
            verified_at=purchased_at,
            display_on_public_site=True,
        ),
    ])

    db.add(
        RegisteredPharmacist(
            company_id=company.id,
            branch_id=branch.id,
            full_name="Rahul Sharma",
            registration_number="DEMO-UPPC-10421",
            council_name="Uttar Pradesh Pharmacy Council (DEMO)",
            qualification="B.Pharm",
            valid_until=today + timedelta(days=900),
            verification_status="verified",
            is_primary=True,
            display_on_public_site=True,
        )
    )

    db.add(
        PharmacyWebsite(
            company_id=company.id,
            branch_id=branch.id,
            slug=slug,
            theme="emerald_clinical",
            tagline="Your trusted neighbourhood pharmacy in Gomti Nagar, Lucknow (Demo)",
            about_text="Sharma Medical Store is a PharmaWeb One-Time Package demo pharmacy showcasing compliance disclosures, medicine stock tracking, and static website export. All licence numbers and records are synthetic.",
            seo_title="Sharma Medical Store | Demo Pharmacy",
            seo_description="Demo pharmacy disclosure page powered by PharmaWeb One-Time Package.",
            is_published=True,
            last_published_at=purchased_at,
            last_stock_published_at=now - timedelta(days=1),
        )
    )

    sub = Subscription(
        company_id=company.id,
        product_type=ProductType.ONE_TIME_WEBSITE.value,
        status=SubscriptionStatus.ACTIVE.value,
        payment_state=PaymentState.PAYMENT_VERIFIED.value,
        price_inr=Decimal("3000.00"),
        staff_limit=1,
        branch_limit=1,
        starts_at=purchased_at,
        activated_at=purchased_at,
        expires_at=None,
        auto_renew=False,
        notes="One-Time Package — PAID (Demo Transaction). Active permanently with no subscription expiry.",
    )
    db.add(sub)
    db.flush()

    payment = Payment(
        company_id=company.id,
        subscription_id=sub.id,
        product_type=ProductType.ONE_TIME_WEBSITE.value,
        provider="demo",
        amount_inr=Decimal("3000.00"),
        amount_paise=300000,
        currency="INR",
        reference_id="DEMO-TXN-ONETIME-001",
        payer_note="Demo Transaction — No actual Razorpay charge",
        status=PaymentStatus.VERIFIED.value,
        payment_state=PaymentState.PAYMENT_VERIFIED.value,
        verified_at=purchased_at,
        activated_at=purchased_at,
        admin_notes="PAID (Demo Transaction) — One-Time Package",
    )
    db.add(payment)
    db.flush()
    sub.active_payment_id = payment.id

    invoice = generate_saas_invoice_for_payment(db, payment)

    tx_count = 0
    for idx, item in enumerate(ONETIME_MEDICINES, start=1):
        (brand, generic, comp, mfg, strength, form, pack, hsn, gst, bc, cat, sched, pp, sp, mrp, qty, min_qty, rack, mfg_ago, exp_delta) = item
        med = Medicine(
            company_id=company.id,
            brand_name=brand,
            generic_name=generic,
            composition=comp,
            manufacturer=mfg,
            strength=strength,
            dosage_form=form,
            pack_size=pack,
            hsn_code=hsn,
            gst_rate=Decimal(gst),
            barcode=bc,
            category=cat,
            schedule_tag=sched,
            show_on_public_site=True,
        )
        db.add(med)
        db.flush()
        batch = MedicineBatch(
            company_id=company.id,
            branch_id=branch.id,
            medicine_id=med.id,
            batch_number=f"SMS-26{idx:02d}A",
            manufacturing_date=today - timedelta(days=mfg_ago),
            expiry_date=today + timedelta(days=exp_delta),
            purchase_price=Decimal(pp),
            selling_price=Decimal(sp),
            mrp=Decimal(mrp),
            available_qty=qty,
            min_stock_threshold=min_qty,
            rack_location=rack,
            supplier_name="Awadh Demo Pharma Distributors",
            supplier_contact="9000000101",
        )
        db.add(batch)
        db.flush()

        # Opening stock transaction + sample adjustment for first 6 medicines
        if idx <= 6:
            initial = qty - 10 if qty > 10 else qty + 5
            db.add(
                InventoryTransaction(
                    company_id=company.id,
                    branch_id=branch.id,
                    medicine_id=med.id,
                    batch_id=batch.id,
                    tx_type="opening_stock",
                    quantity_change=initial,
                    balance_after=initial,
                    reference_type="demo_seed",
                    notes="Initial demo stock count",
                    created_by_id=owner.id,
                    created_at=now - timedelta(days=14),
                )
            )
            diff = qty - initial
            db.add(
                InventoryTransaction(
                    company_id=company.id,
                    branch_id=branch.id,
                    medicine_id=med.id,
                    batch_id=batch.id,
                    tx_type="manual_adjustment",
                    quantity_change=diff,
                    balance_after=qty,
                    reference_type="simple_stock",
                    reference_id=batch.id,
                    notes="Routine restock / counter update (Demo)",
                    created_by_id=owner.id,
                    created_at=now - timedelta(days=3),
                )
            )
            tx_count += 2
        else:
            db.add(
                InventoryTransaction(
                    company_id=company.id,
                    branch_id=branch.id,
                    medicine_id=med.id,
                    batch_id=batch.id,
                    tx_type="opening_stock",
                    quantity_change=qty,
                    balance_after=qty,
                    reference_type="demo_seed",
                    notes="Initial demo stock count",
                    created_by_id=owner.id,
                    created_at=now - timedelta(days=14),
                )
            )
            tx_count += 1

    in_stock = sum(1 for item in ONETIME_MEDICINES if item[19] >= 0 and item[15] > 0)
    db.add(
        StockPublication(
            company_id=company.id,
            branch_id=branch.id,
            medicine_count=len(ONETIME_MEDICINES),
            in_stock_count=in_stock,
            published_by_id=owner.id,
            notes="Initial demo stock publication",
            published_at=now - timedelta(days=1),
        )
    )
    db.add(
        AuditLog(
            company_id=company.id,
            branch_id=branch.id,
            actor_email="system@pharmaweb.local",
            actor_role="system",
            action="demo_account_seeded",
            entity_type="company",
            entity_id=company.id,
            reason="Seeded One-Time Package demo account",
            details={"email": email, "plan_type": company.plan_type, "payment_ref": payment.reference_id},
        )
    )
    summary["one_time"] = {
        "status": "created",
        "company_id": company.id,
        "branch_id": branch.id,
        "user_id": owner.id,
        "email": email,
        "slug": slug,
        "payment_reference": payment.reference_id,
        "invoice_number": invoice.invoice_number if invoice else None,
        "medicines": len(ONETIME_MEDICINES),
        "inventory_transactions": tx_count,
    }


def _seed_subscription_demo(db: Session, owner_role: Role, summary: dict) -> None:
    email = "demo.subscription@pharmaweb.in"
    slug = "gupta-pharma-general-store-demo"
    if db.query(User).filter(User.email == email).first() or db.query(Company).filter(Company.slug == slug).first():
        summary["subscription"] = {"status": "already_exists", "email": email}
        return

    now = utcnow()
    starts_at = now - timedelta(days=10)
    expires_at = now + timedelta(days=20)
    today = date.today()

    company = Company(
        name="Gupta Pharma & General Store",
        legal_name="Gupta Pharma & General Store",
        slug=slug,
        owner_name="Amit Gupta",
        email=email,
        phone="9876543211",
        gstin="08DEMO0002B1Z6",
        state="Rajasthan",
        status=TenantStatus.ACTIVE.value,
        plan_type=ProductType.MONTHLY_SUBSCRIPTION.value,
        is_demo=True,
        notes="DEMO ACCOUNT — Active Monthly Subscription (Synthetic Data; No Real Razorpay Billing)",
    )
    db.add(company)
    db.flush()

    branch = PharmacyBranch(
        company_id=company.id,
        name="Gupta Pharma & General Store",
        code="MAIN",
        slug=slug,
        address_line1="Plot 27, Demo Central Avenue",
        address_line2="Vaishali Nagar",
        city="Jaipur",
        district="Jaipur",
        state="Rajasthan",
        pincode="302021",
        phone="9876543211",
        email=email,
        whatsapp_number="9876543211",
        opening_hours="8:00 AM - 10:30 PM (Daily)",
        gstin="08DEMO0002B1Z6",
        pan_number="DEMOP0002B",
        business_type="proprietorship",
        licence_classification="retail",
        invoice_prefix="GP",
        next_invoice_seq=1,
        is_primary=True,
        is_active=True,
        compliance_verified_at=starts_at,
    )
    db.add(branch)
    db.flush()

    owner = User(
        company_id=company.id,
        branch_id=branch.id,
        role_id=owner_role.id,
        role_name=RoleName.PHARMACY_OWNER.value,
        full_name="Amit Gupta",
        email=email,
        phone="9876543211",
        password_hash=hash_password("Demo@12345"),
        is_active=True,
    )
    db.add(owner)
    db.flush()

    db.add_all([
        DrugLicence(
            company_id=company.id,
            branch_id=branch.id,
            licence_type="Retail Drug Licence (Form 20)",
            licence_number="DEMO-RJ-JPR-20-00201",
            holder_name="Amit Gupta",
            issuing_authority="State Drug Control Organisation, Jaipur (DEMO)",
            issued_date=today - timedelta(days=500),
            valid_until=today + timedelta(days=960),
            verification_status="verified",
            verification_notes="Synthetic demo record",
            verified_at=starts_at,
            display_on_public_site=True,
        ),
        DrugLicence(
            company_id=company.id,
            branch_id=branch.id,
            licence_type="Retail Drug Licence (Form 21)",
            licence_number="DEMO-RJ-JPR-21-00202",
            holder_name="Amit Gupta",
            issuing_authority="State Drug Control Organisation, Jaipur (DEMO)",
            issued_date=today - timedelta(days=500),
            valid_until=today + timedelta(days=960),
            verification_status="verified",
            verification_notes="Synthetic demo record",
            verified_at=starts_at,
            display_on_public_site=True,
        ),
    ])

    db.add(
        RegisteredPharmacist(
            company_id=company.id,
            branch_id=branch.id,
            full_name="Amit Gupta",
            registration_number="DEMO-RSPC-20854",
            council_name="Rajasthan State Pharmacy Council (DEMO)",
            qualification="M.Pharm",
            valid_until=today + timedelta(days=820),
            verification_status="verified",
            is_primary=True,
            display_on_public_site=True,
        )
    )

    db.add(
        PharmacyWebsite(
            company_id=company.id,
            branch_id=branch.id,
            slug=slug,
            theme="modern_forest",
            tagline="Full-service pharmacy & wellness store in Vaishali Nagar, Jaipur (Demo)",
            about_text="Gupta Pharma & General Store is a PharmaWeb Monthly Subscription demo pharmacy demonstrating full ERP inventory, GST billing, purchases, suppliers, customers, reports, and managed public website sync. All records are synthetic.",
            seo_title="Gupta Pharma & General Store | Demo Pharmacy",
            seo_description="Demo pharmacy page powered by PharmaWeb Subscription (Full ERP).",
            is_published=True,
            last_published_at=starts_at,
            last_stock_published_at=now - timedelta(hours=12),
        )
    )

    sub = Subscription(
        company_id=company.id,
        product_type=ProductType.MONTHLY_SUBSCRIPTION.value,
        status=SubscriptionStatus.ACTIVE.value,
        payment_state=PaymentState.PAYMENT_VERIFIED.value,
        price_inr=Decimal("499.00"),
        staff_limit=3,
        branch_limit=1,
        starts_at=starts_at,
        activated_at=starts_at,
        expires_at=expires_at,
        auto_renew=False,
        notes="Monthly Subscription — PAID (Demo Transaction). Simulated renewal; no live Razorpay charges.",
    )
    db.add(sub)
    db.flush()

    payment = Payment(
        company_id=company.id,
        subscription_id=sub.id,
        product_type=ProductType.MONTHLY_SUBSCRIPTION.value,
        provider="demo",
        amount_inr=Decimal("499.00"),
        amount_paise=49900,
        currency="INR",
        reference_id="DEMO-TXN-SUB-001",
        payer_note="Demo Transaction — No actual Razorpay charge",
        status=PaymentStatus.VERIFIED.value,
        payment_state=PaymentState.PAYMENT_VERIFIED.value,
        verified_at=starts_at,
        activated_at=starts_at,
        admin_notes="PAID (Demo Transaction) — Monthly Subscription",
    )
    db.add(payment)
    db.flush()
    sub.active_payment_id = payment.id

    invoice = generate_saas_invoice_for_payment(db, payment)

    # Synthetic Suppliers (no real business credentials)
    sup1 = Supplier(
        company_id=company.id,
        name="PinkCity Demo Pharma Distributors",
        contact_person="Demo Account Manager A",
        phone="9000000201",
        email="dist.a@demo.local",
        gstin="08DEMOS001A1Z1",
        drug_licence_no="DEMO-WH-RJ-001",
        address="Transport Nagar, Jaipur (Synthetic Address)",
    )
    sup2 = Supplier(
        company_id=company.id,
        name="Aravalli Healthcare Supply (Demo)",
        contact_person="Demo Account Manager B",
        phone="9000000202",
        email="dist.b@demo.local",
        gstin="08DEMOS002B1Z2",
        drug_licence_no="DEMO-WH-RJ-002",
        address="MI Road Industrial Block, Jaipur (Synthetic Address)",
    )
    sup3 = Supplier(
        company_id=company.id,
        name="Apex Wellness Wholesale (Demo)",
        contact_person="Demo Account Manager C",
        phone="9000000203",
        email="dist.c@demo.local",
        gstin="08DEMOS003C1Z3",
        drug_licence_no="DEMO-WH-RJ-003",
        address="Sitapura Demo Zone, Jaipur (Synthetic Address)",
    )
    db.add_all([sup1, sup2, sup3])
    db.flush()

    # Synthetic Customers (no real patient information)
    cust1 = Customer(company_id=company.id, name="Demo Retail Customer A", phone="9000000301", state="Rajasthan", notes="Synthetic sample account")
    cust2 = Customer(company_id=company.id, name="Demo Retail Customer B", phone="9000000302", state="Rajasthan", notes="Synthetic sample account")
    cust3 = Customer(company_id=company.id, name="Sample Wellness Clinic (Demo)", phone="9000000303", state="Rajasthan", notes="Synthetic institutional account")
    db.add_all([cust1, cust2, cust3])
    db.flush()

    med_batch_pairs: list[tuple[Medicine, MedicineBatch]] = []
    tx_count = 0
    for idx, item in enumerate(SUBSCRIPTION_MEDICINES, start=1):
        (brand, generic, comp, mfg, strength, form, pack, hsn, gst, bc, cat, sched, pp, sp, mrp, qty, min_qty, rack, mfg_ago, exp_delta) = item
        med = Medicine(
            company_id=company.id,
            brand_name=brand,
            generic_name=generic,
            composition=comp,
            manufacturer=mfg,
            strength=strength,
            dosage_form=form,
            pack_size=pack,
            hsn_code=hsn,
            gst_rate=Decimal(gst),
            barcode=bc,
            category=cat,
            schedule_tag=sched,
            show_on_public_site=True,
        )
        db.add(med)
        db.flush()
        supplier_name = [sup1.name, sup2.name, sup3.name][(idx - 1) % 3]
        batch = MedicineBatch(
            company_id=company.id,
            branch_id=branch.id,
            medicine_id=med.id,
            batch_number=f"GP-26{idx:02d}B",
            manufacturing_date=today - timedelta(days=mfg_ago),
            expiry_date=today + timedelta(days=exp_delta),
            purchase_price=Decimal(pp),
            selling_price=Decimal(sp),
            mrp=Decimal(mrp),
            available_qty=qty,
            min_stock_threshold=min_qty,
            rack_location=rack,
            supplier_name=supplier_name,
            supplier_contact="9000000201",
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
                reference_type="demo_seed",
                notes="Initial demo stock count",
                created_by_id=owner.id,
                created_at=now - timedelta(days=10),
            )
        )
        tx_count += 1
        med_batch_pairs.append((med, batch))

    # 2 Sample Purchases (recorded with inward inventory transactions)
    for p_idx, (sup, inv_no, days_ago, indices) in enumerate([
        (sup1, "DEMO-PUR-1001", 8, [0, 4, 7]),
        (sup2, "DEMO-PUR-1002", 4, [13, 18, 21]),
    ], start=1):
        subtotal = Decimal("0.00")
        gst_total = Decimal("0.00")
        pur = Purchase(
            company_id=company.id,
            branch_id=branch.id,
            supplier_id=sup.id,
            supplier_invoice_no=inv_no,
            purchase_date=today - timedelta(days=days_ago),
            payment_status="paid",
            notes=f"Sample demo purchase order #{p_idx}",
            created_by_id=owner.id,
        )
        db.add(pur)
        db.flush()
        for m_i in indices:
            med, batch = med_batch_pairs[m_i]
            qty_p = 10
            line_base = _q2(batch.purchase_price * qty_p)
            line_gst = _q2(line_base * med.gst_rate / Decimal("100"))
            subtotal += line_base
            gst_total += line_gst
            db.add(
                PurchaseItem(
                    purchase_id=pur.id,
                    medicine_id=med.id,
                    batch_id=batch.id,
                    batch_number=batch.batch_number,
                    expiry_date=batch.expiry_date,
                    quantity=qty_p,
                    purchase_price=batch.purchase_price,
                    selling_price=batch.selling_price,
                    mrp=batch.mrp,
                    gst_rate=med.gst_rate,
                    gst_amount=line_gst,
                    line_total=_q2(line_base + line_gst),
                )
            )
            db.add(
                InventoryTransaction(
                    company_id=company.id,
                    branch_id=branch.id,
                    medicine_id=med.id,
                    batch_id=batch.id,
                    tx_type="purchase",
                    quantity_change=qty_p,
                    balance_after=batch.available_qty,
                    reference_type="purchase",
                    reference_id=pur.id,
                    notes=f"Purchase {inv_no} (Demo)",
                    created_by_id=owner.id,
                    created_at=now - timedelta(days=days_ago),
                )
            )
            tx_count += 1
        pur.subtotal = _q2(subtotal)
        pur.gst_total = _q2(gst_total)
        pur.total_amount = _q2(subtotal + gst_total)

    # 6 Sample GST Sales spread across the last 6 days (so Reports & 7-Day Sales chart populate richly)
    sale_specs = [
        (6, cust1, "upi", [(0, 3), (7, 2), (18, 1)]),
        (5, cust2, "cash", [(2, 2), (13, 1)]),
        (4, cust3, "card", [(4, 4), (5, 2), (19, 3)]),
        (2, cust1, "upi", [(14, 2), (16, 2), (23, 1)]),
        (1, cust2, "cash", [(1, 4), (9, 3), (20, 2)]),
        (0, cust1, "upi", [(0, 2), (11, 2), (25, 1)]),
    ]
    for s_seq, (days_ago, cust, method, line_specs) in enumerate(sale_specs, start=1):
        sale_dt = datetime(
            (today - timedelta(days=days_ago)).year,
            (today - timedelta(days=days_ago)).month,
            (today - timedelta(days=days_ago)).day,
            11 + s_seq,
            15,
            tzinfo=timezone.utc,
        )
        inv_num = f"GP-{s_seq:04d}"
        sale = Sale(
            company_id=company.id,
            branch_id=branch.id,
            customer_id=cust.id,
            customer_name=cust.name,
            customer_phone=cust.phone,
            invoice_number=inv_num,
            tax_mode="intra_state",
            pricing_mode="inclusive",
            payment_method=method,
            status="completed",
            notes="Sample demo GST invoice",
            created_by_id=owner.id,
            created_at=sale_dt,
            updated_at=sale_dt,
        )
        db.add(sale)
        db.flush()
        subtotal = Decimal("0.00")
        taxable_sum = Decimal("0.00")
        cgst_sum = Decimal("0.00")
        sgst_sum = Decimal("0.00")
        for m_i, qty_s in line_specs:
            med, batch = med_batch_pairs[m_i]
            line_total = _q2(batch.selling_price * qty_s)
            divisor = Decimal("1") + (med.gst_rate / Decimal("100"))
            taxable = _q2(line_total / divisor)
            gst_amt = _q2(line_total - taxable)
            cgst = _q2(gst_amt / Decimal("2"))
            sgst = _q2(gst_amt - cgst)
            subtotal += line_total
            taxable_sum += taxable
            cgst_sum += cgst
            sgst_sum += sgst
            db.add(
                SaleItem(
                    sale_id=sale.id,
                    medicine_id=med.id,
                    batch_id=batch.id,
                    medicine_name=med.brand_name,
                    hsn_code=med.hsn_code,
                    batch_number=batch.batch_number,
                    expiry_date=batch.expiry_date,
                    quantity=qty_s,
                    unit_price=batch.selling_price,
                    gst_rate=med.gst_rate,
                    taxable_amount=taxable,
                    cgst_amount=cgst,
                    sgst_amount=sgst,
                    igst_amount=Decimal("0.00"),
                    line_total=line_total,
                )
            )
            db.add(
                InventoryTransaction(
                    company_id=company.id,
                    branch_id=branch.id,
                    medicine_id=med.id,
                    batch_id=batch.id,
                    tx_type="sale",
                    quantity_change=-qty_s,
                    balance_after=batch.available_qty,
                    reference_type="sale",
                    reference_id=sale.id,
                    notes=f"Demo invoice {inv_num}",
                    created_by_id=owner.id,
                    created_at=sale_dt,
                )
            )
            tx_count += 1
        sale.subtotal = _q2(subtotal)
        sale.taxable_amount = _q2(taxable_sum)
        sale.cgst_total = _q2(cgst_sum)
        sale.sgst_total = _q2(sgst_sum)
        sale.grand_total = _q2(subtotal)
    branch.next_invoice_seq = len(sale_specs) + 1

    in_stock = sum(1 for item in SUBSCRIPTION_MEDICINES if item[19] >= 0 and item[15] > 0)
    db.add(
        StockPublication(
            company_id=company.id,
            branch_id=branch.id,
            medicine_count=len(SUBSCRIPTION_MEDICINES),
            in_stock_count=in_stock,
            published_by_id=owner.id,
            notes="Initial demo stock publication",
            published_at=now - timedelta(hours=12),
        )
    )
    db.add(
        AuditLog(
            company_id=company.id,
            branch_id=branch.id,
            actor_email="system@pharmaweb.local",
            actor_role="system",
            action="demo_account_seeded",
            entity_type="company",
            entity_id=company.id,
            reason="Seeded Monthly Subscription demo account",
            details={"email": email, "plan_type": company.plan_type, "payment_ref": payment.reference_id},
        )
    )
    summary["subscription"] = {
        "status": "created",
        "company_id": company.id,
        "branch_id": branch.id,
        "user_id": owner.id,
        "email": email,
        "slug": slug,
        "payment_reference": payment.reference_id,
        "invoice_number": invoice.invoice_number if invoice else None,
        "medicines": len(SUBSCRIPTION_MEDICINES),
        "suppliers": 3,
        "customers": 3,
        "purchases": 2,
        "sales": len(sale_specs),
        "inventory_transactions": tx_count,
    }


def seed_two_demo_accounts(db: Session) -> dict:
    """Create both demo pharmacy accounts idempotently without touching existing tenants."""
    ensure_system_defaults(db)
    owner_role = db.query(Role).filter(Role.name == RoleName.PHARMACY_OWNER.value).first()
    if not owner_role:
        raise RuntimeError("System role pharmacy_owner is missing.")

    summary: dict = {}
    _seed_one_time_demo(db, owner_role, summary)
    _seed_subscription_demo(db, owner_role, summary)
    db.commit()
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed the two official PharmaWeb DEMO pharmacy accounts.")
    parser.add_argument(
        "--confirm",
        action="store_true",
        help="Confirm creation of the two isolated demo accounts (never touches existing customers).",
    )
    args = parser.parse_args()
    if not args.confirm:
        print("Pass --confirm to run the idempotent demo account seed script.")
        sys.exit(1)

    db = SessionLocal()
    try:
        result = seed_two_demo_accounts(db)
        print("Demo account seed completed:")
        for key, info in result.items():
            print(f"  [{key}] {info}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
