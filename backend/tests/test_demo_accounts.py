import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ["APP_ENV"] = "testing"
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["RAZORPAY_KEY_ID"] = "rzp_test_demo_guard"
os.environ["RAZORPAY_KEY_SECRET"] = "rzp_test_demo_secret"
os.environ["RAZORPAY_WEBHOOK_SECRET"] = "rzp_test_demo_webhook"

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.core.config import get_settings  # noqa: E402
from app.core.database import Base, get_db  # noqa: E402
from app.core.rate_limit import reset_rate_limits  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.main import app  # noqa: E402
from app.models import (  # noqa: E402
    Company,
    Payment,
    PaymentState,
    ProductType,
    Role,
    RoleName,
    SaasInvoice,
    Subscription,
    User,
)
from app.services.bootstrap import ensure_system_defaults  # noqa: E402
from scripts.seed_demo_accounts import seed_two_demo_accounts  # noqa: E402

get_settings.cache_clear()


@pytest.fixture()
def env():
    get_settings.cache_clear()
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
    sa_role = db.query(Role).filter(Role.name == RoleName.SUPER_ADMIN.value).first()
    db.add(
        User(
            role_id=sa_role.id,
            role_name=RoleName.SUPER_ADMIN.value,
            full_name="Test Super Admin",
            email="sa-demo-test@example.com",
            password_hash=hash_password("AdminSecret@123"),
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
        yield client, TestingSession
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _login(client: TestClient, email: str, password: str) -> dict:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()


def test_seed_idempotency_and_existing_customer_safety(env):
    client, TestingSession = env
    # Create an existing customer BEFORE seeding demo accounts
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "pharmacy_name": "Real Existing Pharmacy",
            "owner_name": "Existing Owner",
            "email": "existing@realpharmacy.in",
            "phone": "9999988888",
            "password": "RealPassword@123",
            "city": "Kanpur",
            "state": "Uttar Pradesh",
            "product_type": "monthly_subscription",
        },
    )
    assert reg.status_code == 201

    db = TestingSession()
    try:
        first = seed_two_demo_accounts(db)
        assert first["one_time"]["status"] == "created"
        assert first["subscription"]["status"] == "created"
        assert first["one_time"]["medicines"] == 24
        assert first["subscription"]["medicines"] == 26

        # Run a second time: must be strictly idempotent
        second = seed_two_demo_accounts(db)
        assert second["one_time"]["status"] == "already_exists"
        assert second["subscription"]["status"] == "already_exists"

        # Existing customer completely untouched
        existing = db.query(Company).filter(Company.email == "existing@realpharmacy.in").first()
        assert existing is not None
        assert existing.is_demo is False
        assert existing.name == "Real Existing Pharmacy"

        # Exact counts: 3 companies total (1 existing + 2 demo)
        assert db.query(Company).count() == 3
        demo_payments = db.query(Payment).filter(Payment.provider == "demo").all()
        assert len(demo_payments) == 2
        assert all(p.payment_state == PaymentState.PAYMENT_VERIFIED.value for p in demo_payments)
        assert db.query(SaasInvoice).count() == 2
    finally:
        db.close()


def test_demo_accounts_login_entitlements_isolation_and_admin(env):
    client, TestingSession = env
    db = TestingSession()
    try:
        seed_two_demo_accounts(db)
    finally:
        db.close()

    # 1. Both demo accounts log in independently
    ot = _login(client, "demo.onetime@pharmaweb.in", "Demo@12345")
    sb = _login(client, "demo.subscription@pharmaweb.in", "Demo@12345")
    sa = _login(client, "sa-demo-test@example.com", "AdminSecret@123")

    ot_token, ot_user = ot["access_token"], ot["user"]
    sb_token, sb_user = sb["access_token"], sb["user"]
    sa_token = sa["access_token"]

    # 2. Correct company/plan/entitlement state
    assert ot_user["company"]["name"] == "Sharma Medical Store"
    assert ot_user["company"]["plan_type"] == ProductType.ONE_TIME_WEBSITE.value
    assert ot_user["company"]["is_demo"] is True
    assert ot_user["entitlements"]["tier"] == "basic"
    assert ot_user["entitlements"]["has_verified_payment"] is True
    assert ot_user["entitlements"]["expires_at"] is None

    assert sb_user["company"]["name"] == "Gupta Pharma & General Store"
    assert sb_user["company"]["plan_type"] == ProductType.MONTHLY_SUBSCRIPTION.value
    assert sb_user["company"]["is_demo"] is True
    assert sb_user["entitlements"]["tier"] == "pro"
    assert sb_user["entitlements"]["has_verified_payment"] is True
    assert sb_user["entitlements"]["expires_at"] is not None

    # 3. One-Time Package: compliance + stock work, subscription-only ERP blocked
    assert client.get("/api/v1/pharmacy/overview", headers=_auth(ot_token)).status_code == 200
    assert client.get("/api/v1/pharmacy/profile", headers=_auth(ot_token)).status_code == 200
    assert len(client.get("/api/v1/pharmacy/licences", headers=_auth(ot_token)).json()) == 2
    assert len(client.get("/api/v1/pharmacy/pharmacists", headers=_auth(ot_token)).json()) == 1

    ot_stock = client.get("/api/v1/stock", headers=_auth(ot_token))
    assert ot_stock.status_code == 200
    ot_items = ot_stock.json()["items"]
    assert len(ot_items) == 24
    assert all(it["manufacturing_date"] is not None for it in ot_items)
    assert all(it["batch_number"].startswith("SMS-") for it in ot_items)

    # Can edit own stock item
    first_ot_batch = ot_items[0]
    upd = client.put(
        f"/api/v1/stock/{first_ot_batch['id']}",
        headers=_auth(ot_token),
        json={"quantity": first_ot_batch["quantity"] + 1, "reason": "Demo test edit"},
    )
    assert upd.status_code == 200

    # Strictly blocked from subscription-only features
    for ep in [
        "/api/v1/inventory/medicines",
        "/api/v1/billing/sales",
        "/api/v1/purchases",
        "/api/v1/suppliers",
        "/api/v1/customers",
        "/api/v1/reports/summary",
        "/api/v1/pharmacy/staff",
    ]:
        resp = client.get(ep, headers=_auth(ot_token))
        assert resp.status_code == 403, f"Expected 403 for One-Time on {ep}, got {resp.status_code}"
        assert resp.json()["detail"]["code"] == "UPGRADE_REQUIRED"

    # Managed website mutations blocked, static website export allowed
    assert client.get("/api/v1/website", headers=_auth(ot_token)).status_code == 200
    pub_resp = client.post("/api/v1/website/publish-stock", headers=_auth(ot_token))
    assert pub_resp.status_code == 403
    assert pub_resp.json()["detail"]["code"] == "UPGRADE_REQUIRED"

    # 4. Subscription Package: full ERP works
    sb_ov = client.get("/api/v1/pharmacy/overview", headers=_auth(sb_token))
    assert sb_ov.status_code == 200
    assert sb_ov.json()["kpis"]["total_products"] == 26
    assert sb_ov.json()["subscription"]["starts_at"] is not None
    assert sb_ov.json()["subscription"]["expires_at"] is not None

    sb_batches = client.get("/api/v1/inventory/batches", headers=_auth(sb_token))
    assert sb_batches.status_code == 200
    assert len(sb_batches.json()) == 26
    assert all(b["manufacturing_date"] is not None for b in sb_batches.json())
    assert all(b["batch_number"].startswith("GP-") for b in sb_batches.json())

    assert len(client.get("/api/v1/suppliers", headers=_auth(sb_token)).json()) == 3
    assert len(client.get("/api/v1/customers", headers=_auth(sb_token)).json()) == 3
    assert len(client.get("/api/v1/purchases", headers=_auth(sb_token)).json()) == 2
    assert len(client.get("/api/v1/billing/sales", headers=_auth(sb_token)).json()) == 6
    assert client.get("/api/v1/reports/summary", headers=_auth(sb_token)).status_code == 200
    assert client.get("/api/v1/website", headers=_auth(sb_token)).status_code == 200

    # Invoice PDF download works for both demo accounts
    ot_invs = client.get("/api/billing/invoices", headers=_auth(ot_token)).json()
    sb_invs = client.get("/api/billing/invoices", headers=_auth(sb_token)).json()
    assert len(ot_invs) == 1
    assert len(sb_invs) == 1
    assert client.get(f"/api/billing/invoices/{ot_invs[0]['id']}/pdf", headers=_auth(ot_token)).status_code == 200
    assert client.get(f"/api/billing/invoices/{sb_invs[0]['id']}/pdf", headers=_auth(sb_token)).status_code == 200

    # 5. Strict cross-account tenant isolation
    sb_batch_id = sb_batches.json()[0]["id"]
    assert client.put(f"/api/v1/stock/{sb_batch_id}", headers=_auth(ot_token), json={"quantity": 999}).status_code == 404
    assert client.put(f"/api/v1/stock/{first_ot_batch['id']}", headers=_auth(sb_token), json={"quantity": 999}).status_code == 404
    assert client.get(f"/api/billing/invoices/{sb_invs[0]['id']}/pdf", headers=_auth(ot_token)).status_code == 404
    assert client.get(f"/api/billing/invoices/{ot_invs[0]['id']}/pdf", headers=_auth(sb_token)).status_code == 404

    # 6. Super Admin sees both accounts clearly and can filter by package
    all_tenants = client.get("/api/v1/admin/tenants", headers=_auth(sa_token))
    assert all_tenants.status_code == 200
    by_email = {t["email"]: t for t in all_tenants.json()}
    assert "demo.onetime@pharmaweb.in" in by_email
    assert "demo.subscription@pharmaweb.in" in by_email
    assert by_email["demo.onetime@pharmaweb.in"]["payment_status_label"] == "PAID (Demo Transaction)"
    assert by_email["demo.onetime@pharmaweb.in"]["last_login_at"] is not None
    assert by_email["demo.subscription@pharmaweb.in"]["payment_status_label"] == "PAID (Demo Transaction)"
    assert by_email["demo.subscription@pharmaweb.in"]["last_login_at"] is not None

    ot_only = client.get("/api/v1/admin/tenants?plan_filter=one_time_website", headers=_auth(sa_token)).json()
    assert [t["email"] for t in ot_only] == ["demo.onetime@pharmaweb.in"]
    sb_only = client.get("/api/v1/admin/tenants?plan_filter=monthly_subscription", headers=_auth(sa_token)).json()
    assert [t["email"] for t in sb_only] == ["demo.subscription@pharmaweb.in"]

    # 7. Demo accounts NEVER trigger real Razorpay orders, payments, or refunds
    assert client.get("/api/billing/status", headers=_auth(ot_token)).json()["razorpay_configured"] is False
    assert client.get("/api/billing/status", headers=_auth(sb_token)).json()["razorpay_configured"] is False
    assert client.post("/api/billing/create-order", headers=_auth(ot_token), json={"product_type": "monthly_subscription"}).status_code == 403
    assert client.post("/api/billing/create-order", headers=_auth(sb_token), json={"product_type": "monthly_subscription"}).status_code == 403
    assert client.post("/api/billing/verify-payment", headers=_auth(sb_token), json={"razorpay_order_id": "ord_x", "razorpay_payment_id": "pay_x", "razorpay_signature": "sig_12345678"}).status_code == 403
    assert client.post("/api/v1/subscriptions/payments", headers=_auth(ot_token), json={"product_type": "monthly_subscription", "reference_id": "UTR123456789"}).status_code == 403
    assert client.post("/api/v1/subscriptions/payment-intent?product_type=monthly_subscription", headers=_auth(sb_token)).status_code == 403

    db = TestingSession()
    try:
        demo_payment_ids = [p.id for p in db.query(Payment).filter(Payment.provider == "demo").all()]
    finally:
        db.close()
    for pid in demo_payment_ids:
        assert client.post(f"/api/v1/admin/payments/{pid}/refund", headers=_auth(sa_token), json={"reason": "Attempted demo refund"}).status_code == 400
        assert client.patch(f"/api/v1/admin/payments/{pid}", headers=_auth(sa_token), json={"status": "refunded", "admin_notes": "Attempt"}).status_code == 400
