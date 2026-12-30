import io
import os
import zipfile
from datetime import date, timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ["APP_ENV"] = "testing"
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

from app.api.v1.billing import calculate_line_gst  # noqa: E402
from app.core.database import Base, get_db  # noqa: E402
from app.core.rate_limit import reset_rate_limits  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Role, RoleName, User  # noqa: E402
from app.services.bootstrap import ensure_system_defaults  # noqa: E402


@pytest.fixture()
def test_env():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)

    db = TestingSession()
    ensure_system_defaults(db)
    # Create a test-only super admin
    sa_role = db.query(Role).filter(Role.name == RoleName.SUPER_ADMIN.value).first()
    db.add(
        User(
            role_id=sa_role.id,
            role_name=RoleName.SUPER_ADMIN.value,
            full_name="Test Super Admin",
            email="superadmin@test.example.com",
            password_hash=hash_password("SuperAdminTest@123"),
            is_active=True,
        )
    )
    db.commit()
    db.close()

    def override_get_db():
        s = TestingSession()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = override_get_db
    reset_rate_limits()
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def _register_pharmacy(client: TestClient, name: str, email: str, product_type: str = "monthly_subscription"):
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "pharmacy_name": name,
            "owner_name": f"Owner of {name}",
            "email": email,
            "phone": "9876543210",
            "password": "StrongPassword@123",
            "city": "Lucknow",
            "state": "Uttar Pradesh",
            "product_type": product_type,
        },
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    return data["access_token"], data["user"]


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_health_and_public_pricing(test_env: TestClient):
    h = test_env.get("/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"

    p = test_env.get("/api/v1/public/pricing")
    assert p.status_code == 200
    assert p.json()["pricing"]["one_time_website_inr"] == 3000
    assert p.json()["pricing"]["monthly_subscription_inr"] == 499


def test_gst_calculations():
    inc = calculate_line_gst(
        qty=2,
        unit_price=Decimal("112.00"),
        discount_percent=Decimal("0"),
        gst_rate=Decimal("12.00"),
        pricing_mode="inclusive",
        tax_mode="intra_state",
    )
    assert inc["line_total"] == Decimal("224.00")
    assert inc["taxable_amount"] == Decimal("200.00")
    assert inc["cgst_amount"] == Decimal("12.00")
    assert inc["sgst_amount"] == Decimal("12.00")
    assert inc["igst_amount"] == Decimal("0.00")

    exc = calculate_line_gst(
        qty=1,
        unit_price=Decimal("100.00"),
        discount_percent=Decimal("10"),
        gst_rate=Decimal("18.00"),
        pricing_mode="exclusive",
        tax_mode="inter_state",
    )
    assert exc["discount_amount"] == Decimal("10.00")
    assert exc["taxable_amount"] == Decimal("90.00")
    assert exc["igst_amount"] == Decimal("16.20")
    assert exc["line_total"] == Decimal("106.20")


def test_end_to_end_pharmacy_workflow_and_tenant_isolation(test_env: TestClient):
    # Register two separate pharmacies
    token_a, user_a = _register_pharmacy(test_env, "Alpha Care Pharmacy", "alpha@test.example.com")
    token_b, user_b = _register_pharmacy(test_env, "Beta Health Chemist", "beta@test.example.com", "one_time_website")

    # Wrong password rejected
    bad_login = test_env.post("/api/v1/auth/login", json={"email": "alpha@test.example.com", "password": "wrong"})
    assert bad_login.status_code == 401

    # Update profile, add licence & pharmacist for Alpha
    prof = test_env.put(
        "/api/v1/pharmacy/profile",
        headers=_auth(token_a),
        json={"address_line1": "10 Main Road", "city": "Lucknow", "pincode": "226001", "gstin": "09TESTA1234F1Z5"},
    )
    assert prof.status_code == 200

    lic = test_env.post(
        "/api/v1/pharmacy/licences",
        headers=_auth(token_a),
        json={
            "licence_type": "Retail Drug Licence",
            "licence_number": "TEST-LIC-001",
            "holder_name": "Test Holder",
            "display_on_public_site": True,
        },
    )
    assert lic.status_code == 201
    lic_id = lic.json()["id"]

    pharm = test_env.post(
        "/api/v1/pharmacy/pharmacists",
        headers=_auth(token_a),
        json={
            "full_name": "Test Pharmacist",
            "registration_number": "TEST-REG-99",
            "display_on_public_site": True,
        },
    )
    assert pharm.status_code == 201

    # Add medicine & batches (1 expired, 2 valid for FEFO testing)
    med = test_env.post(
        "/api/v1/inventory/medicines",
        headers=_auth(token_a),
        json={
            "brand_name": "ParaTab 650",
            "generic_name": "Paracetamol",
            "strength": "650mg",
            "hsn_code": "3004",
            "gst_rate": 12,
            "barcode": "8909990001",
            "show_on_public_site": True,
        },
    )
    assert med.status_code == 201
    med_id = med.json()["id"]

    expired_batch = test_env.post(
        "/api/v1/inventory/batches",
        headers=_auth(token_a),
        json={
            "medicine_id": med_id,
            "batch_number": "EXP-OLD",
            "expiry_date": (date.today() - timedelta(days=10)).isoformat(),
            "purchase_price": 10,
            "selling_price": 20,
            "available_qty": 10,
        },
    )
    assert expired_batch.status_code == 201
    exp_batch_id = expired_batch.json()["id"]

    early_batch = test_env.post(
        "/api/v1/inventory/batches",
        headers=_auth(token_a),
        json={
            "medicine_id": med_id,
            "batch_number": "FEFO-EARLY",
            "expiry_date": (date.today() + timedelta(days=40)).isoformat(),
            "purchase_price": 12,
            "selling_price": 25,
            "available_qty": 5,
        },
    )
    assert early_batch.status_code == 201

    late_batch = test_env.post(
        "/api/v1/inventory/batches",
        headers=_auth(token_a),
        json={
            "medicine_id": med_id,
            "batch_number": "FEFO-LATE",
            "expiry_date": (date.today() + timedelta(days=200)).isoformat(),
            "purchase_price": 12,
            "selling_price": 25,
            "available_qty": 20,
        },
    )
    assert late_batch.status_code == 201

    # Selling expired batch MUST be blocked
    exp_sale = test_env.post(
        "/api/v1/billing/sales",
        headers=_auth(token_a),
        json={"items": [{"medicine_id": med_id, "batch_id": exp_batch_id, "quantity": 1}]},
    )
    assert exp_sale.status_code == 400
    assert "expired" in exp_sale.json()["detail"].lower()

    # FEFO sale of 7 units should consume ALL 5 from FEFO-EARLY and 2 from FEFO-LATE
    sale_resp = test_env.post(
        "/api/v1/billing/sales",
        headers=_auth(token_a),
        json={
            "customer_name": "Private Customer Secret",
            "tax_mode": "intra_state",
            "pricing_mode": "inclusive",
            "idempotency_key": "uniq-bill-001",
            "items": [{"medicine_id": med_id, "quantity": 7}],
        },
    )
    assert sale_resp.status_code == 201, sale_resp.text
    sale = sale_resp.json()
    assert len(sale["items"]) == 2
    by_batch = {it["batch_number"]: it["quantity"] for it in sale["items"]}
    assert by_batch == {"FEFO-EARLY": 5, "FEFO-LATE": 2}

    # Duplicate submission with same idempotency key returns same invoice without double deduction
    dup = test_env.post(
        "/api/v1/billing/sales",
        headers=_auth(token_a),
        json={"idempotency_key": "uniq-bill-001", "items": [{"medicine_id": med_id, "quantity": 7}]},
    )
    assert dup.status_code == 201
    assert dup.json()["id"] == sale["id"]

    # PDF invoice generation works
    pdf = test_env.get(f"/api/v1/billing/sales/{sale['id']}/pdf", headers=_auth(token_a))
    assert pdf.status_code == 200
    assert pdf.content[:4] == b"%PDF"

    # Sales return restores stock atomically
    ret_item_id = sale["items"][0]["id"]
    ret = test_env.post(
        f"/api/v1/billing/sales/{sale['id']}/returns",
        headers=_auth(token_a),
        json={"reason": "Damaged box", "items": [{"sale_item_id": ret_item_id, "quantity": 2}]},
    )
    assert ret.status_code == 201
    assert ret.json()["sale_status"] == "partially_returned"

    # Cancel invoice restores remaining stock
    cancel = test_env.post(
        f"/api/v1/billing/sales/{sale['id']}/cancel",
        headers=_auth(token_a),
        json={"reason": "Test cancel"},
    )
    assert cancel.status_code == 200
    assert cancel.json()["status"] == "cancelled"

    batches_after = test_env.get(f"/api/v1/inventory/batches?medicine_id={med_id}", headers=_auth(token_a)).json()
    qty_map = {b["batch_number"]: b["available_qty"] for b in batches_after}
    assert qty_map["FEFO-EARLY"] == 5
    assert qty_map["FEFO-LATE"] == 20

    # Publish stock & check public website exposes NO private customer/purchase-cost data
    pub = test_env.post("/api/v1/website/publish-stock", headers=_auth(token_a))
    assert pub.status_code == 200

    slug_a = user_a["branch"]["slug"]
    public_site = test_env.get(f"/api/v1/public/p/{slug_a}")
    assert public_site.status_code == 200
    public_text = public_site.text
    assert "Alpha Care Pharmacy" in public_text
    assert "ParaTab 650" in public_text
    assert "Private Customer Secret" not in public_text
    assert "purchase_price" not in public_text

    # QR PNG & Static Website ZIP export
    qr_png = test_env.get("/api/v1/website/qr.png", headers=_auth(token_a))
    assert qr_png.status_code == 200
    assert qr_png.content[:8] == b"\x89PNG\r\n\x1a\n"

    zip_resp = test_env.get("/api/v1/website/export-zip", headers=_auth(token_a))
    assert zip_resp.status_code == 200
    zf = zipfile.ZipFile(io.BytesIO(zip_resp.content))
    names = set(zf.namelist())
    assert {"index.html", "assets/styles.css", "assets/app.js", "assets/qr-code.svg", "assets/qr-code.png", "data/pharmacy-data.json", "HOSTING_AND_MAINTENANCE.md"}.issubset(names)
    assert "Private Customer Secret" not in zf.read("index.html").decode("utf-8")

    # TENANT ISOLATION CHECKS: Beta CANNOT access Alpha's records
    assert test_env.get("/api/v1/inventory/medicines", headers=_auth(token_b)).json() == []
    assert test_env.delete(f"/api/v1/inventory/medicines/{med_id}", headers=_auth(token_b)).status_code == 404
    assert test_env.get(f"/api/v1/billing/sales/{sale['id']}", headers=_auth(token_b)).status_code == 404
    assert test_env.delete(f"/api/v1/pharmacy/licences/{lic_id}", headers=_auth(token_b)).status_code == 404

    # ROLE PERMISSION CHECK: Pharmacy owner cannot access super-admin endpoints
    assert test_env.get("/api/v1/admin/overview", headers=_auth(token_a)).status_code == 403


def test_staff_limit_and_subscription_payment_flow(test_env: TestClient):
    token_a, _ = _register_pharmacy(test_env, "Staff Test Pharmacy", "stafftest@test.example.com")

    # Base plan includes up to 3 staff accounts
    for i in range(3):
        r = test_env.post(
            "/api/v1/pharmacy/staff",
            headers=_auth(token_a),
            json={"full_name": f"Staff {i}", "email": f"staff{i}@test.example.com", "role_name": "pharmacy_staff", "password": "Password@123"},
        )
        assert r.status_code == 201, r.text

    # 4th staff must be blocked by plan limit
    fourth = test_env.post(
        "/api/v1/pharmacy/staff",
        headers=_auth(token_a),
        json={"full_name": "Staff 4", "email": "staff4@test.example.com", "role_name": "pharmacy_staff", "password": "Password@123"},
    )
    assert fourth.status_code == 400
    assert "limit" in fourth.json()["detail"].lower()

    # Submit manual UPI payment reference
    pay = test_env.post(
        "/api/v1/subscriptions/payments",
        headers=_auth(token_a),
        json={"product_type": "monthly_subscription", "reference_id": "UTR1234567890", "payer_note": "Paid via PhonePe"},
    )
    assert pay.status_code == 201
    pay_id = pay.json()["id"]

    # Super admin verifies payment -> activates subscription
    sa_login = test_env.post("/api/v1/auth/login", json={"email": "superadmin@test.example.com", "password": "SuperAdminTest@123"})
    assert sa_login.status_code == 200
    sa_token = sa_login.json()["access_token"]

    verify = test_env.patch(
        f"/api/v1/admin/payments/{pay_id}",
        headers=_auth(sa_token),
        json={"status": "verified", "extend_days": 30, "admin_notes": "Confirmed"},
    )
    assert verify.status_code == 200

    sub = test_env.get("/api/v1/subscriptions/current", headers=_auth(token_a)).json()["subscription"]
    assert sub["status"] == "active"
    assert sub["expires_at"] is not None
