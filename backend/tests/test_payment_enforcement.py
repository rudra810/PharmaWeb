import hashlib
import hmac
import json
import os
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ["APP_ENV"] = "testing"
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["RAZORPAY_KEY_ID"] = "rzp_test_key_123"
os.environ["RAZORPAY_KEY_SECRET"] = "rzp_test_secret_456"
os.environ["RAZORPAY_WEBHOOK_SECRET"] = "rzp_webhook_secret_789"

from app.core.config import get_settings  # noqa: E402
from app.core.database import Base, get_db  # noqa: E402
from app.core.rate_limit import reset_rate_limits  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Payment, PaymentState, Role, RoleName, SaasInvoice, User  # noqa: E402
from app.services.bootstrap import ensure_system_defaults  # noqa: E402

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
            full_name="Test SA",
            email="sa-pay@example.com",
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


def _register(client: TestClient, name: str, email: str, product_type: str = "one_time_website"):
    r = client.post(
        "/api/v1/auth/register",
        json={
            "pharmacy_name": name,
            "owner_name": f"Owner {name}",
            "email": email,
            "phone": "9876543210",
            "password": "Password@123",
            "city": "Lucknow",
            "state": "Uttar Pradesh",
            "product_type": product_type,
        },
    )
    assert r.status_code == 201, r.text
    return r.json()["access_token"], r.json()["user"]


def _sign_checkout(order_id: str, payment_id: str, secret: str = "rzp_test_secret_456") -> str:
    msg = f"{order_id}|{payment_id}".encode("utf-8")
    return hmac.new(secret.encode("utf-8"), msg, hashlib.sha256).hexdigest()


def _sign_webhook(raw: bytes, secret: str = "rzp_webhook_secret_789") -> str:
    return hmac.new(secret.encode("utf-8"), raw, hashlib.sha256).hexdigest()


PAID_BASIC_ENDPOINTS = [
    ("GET", "/api/v1/pharmacy/overview"),
    ("GET", "/api/v1/pharmacy/profile"),
    ("GET", "/api/v1/pharmacy/licences"),
    ("GET", "/api/v1/pharmacy/pharmacists"),
    ("GET", "/api/v1/pharmacy/compliance"),
    ("GET", "/api/v1/stock"),
    ("GET", "/api/v1/website"),
    ("GET", "/api/v1/website/export-zip"),
    ("GET", "/api/v1/website/qr.png"),
]

PAID_PRO_ENDPOINTS = [
    ("GET", "/api/v1/billing/sales"),
    ("GET", "/api/v1/inventory/medicines"),
    ("GET", "/api/v1/purchases"),
    ("GET", "/api/v1/suppliers"),
    ("GET", "/api/v1/customers"),
    ("GET", "/api/v1/reports/summary"),
    ("GET", "/api/v1/pharmacy/staff"),
]


def test_unpaid_pending_failed_and_review_states_block_all_paid_features(env):
    client, Session = env
    token, user = _register(client, "Unpaid Store", "unpaid@example.com", "one_time_website")

    # 1. UNPAID immediately after registration
    assert user["entitlements"]["payment_state"] == "UNPAID"
    assert user["entitlements"]["has_verified_payment"] is False
    for method, url in PAID_BASIC_ENDPOINTS + PAID_PRO_ENDPOINTS:
        r = client.request(method, url, headers=_auth(token))
        assert r.status_code == 403, f"Expected 403 on {url} for UNPAID, got {r.status_code}"
        assert r.json()["detail"]["code"] == "PAYMENT_REQUIRED"

    # Auth, billing status, billing history, and support MUST remain accessible
    assert client.get("/api/billing/status", headers=_auth(token)).status_code == 200
    assert client.get("/api/billing/history", headers=_auth(token)).status_code == 200
    assert client.get("/api/v1/subscriptions/tickets", headers=_auth(token)).status_code == 200

    # 2. PAYMENT_PENDING (order created, NOT verified — simulating success redirect without verification)
    with patch(
        "app.api.v1.saas_billing.create_razorpay_order",
        return_value={"id": "order_TEST_001", "amount": 300000, "currency": "INR"},
    ):
        ord_resp = client.post(
            "/api/billing/create-order",
            headers=_auth(token),
            json={"product_type": "one_time_website", "amount": 1},  # Client tamper attempt ignored!
        )
    assert ord_resp.status_code == 201
    assert ord_resp.json()["amount"] == 300000  # Strictly server-determined ₹3,000!
    assert ord_resp.json()["payment_state"] == "PAYMENT_PENDING"

    for _, url in PAID_BASIC_ENDPOINTS:
        assert client.get(url, headers=_auth(token)).status_code == 403

    # 3. INVALID SIGNATURE -> PAYMENT_FAILED, access denied
    bad_verify = client.post(
        "/api/billing/verify-payment",
        headers=_auth(token),
        json={
            "razorpay_order_id": "order_TEST_001",
            "razorpay_payment_id": "pay_FAKE_001",
            "razorpay_signature": "invalid_signature_value",
        },
    )
    assert bad_verify.status_code == 400
    st = client.get("/api/billing/status", headers=_auth(token)).json()
    assert st["entitlements"]["payment_state"] == "PAYMENT_FAILED"
    assert st["entitlements"]["has_verified_payment"] is False
    assert client.get("/api/v1/stock", headers=_auth(token)).status_code == 403


def test_razorpay_verify_invoice_duplicate_webhook_isolation_and_refund(env):
    client, Session = env
    token_a, user_a = _register(client, "Verified Care", "verifieda@example.com", "one_time_website")
    token_b, _ = _register(client, "Other Store", "otherb@example.com", "one_time_website")

    with patch(
        "app.api.v1.saas_billing.create_razorpay_order",
        return_value={"id": "order_VALID_001", "amount": 300000, "currency": "INR"},
    ):
        ord_a = client.post(
            "/api/billing/create-order",
            headers=_auth(token_a),
            json={"product_type": "one_time_website"},
        )
    assert ord_a.status_code == 201

    # Valid signature verifies payment -> activates basic package -> generates invoice
    sig = _sign_checkout("order_VALID_001", "pay_VALID_001")
    ver = client.post(
        "/api/billing/verify-payment",
        headers=_auth(token_a),
        json={
            "razorpay_order_id": "order_VALID_001",
            "razorpay_payment_id": "pay_VALID_001",
            "razorpay_signature": sig,
        },
    )
    assert ver.status_code == 200, ver.text
    assert ver.json()["entitlements"]["payment_state"] == "PAYMENT_VERIFIED"
    assert ver.json()["entitlements"]["tier"] == "basic"
    inv = ver.json()["invoice"]
    assert inv is not None
    assert inv["invoice_number"].startswith("PW-")
    assert inv["total_amount"] == 3000.0
    assert inv["razorpay_payment_id"] == "pay_VALID_001"
    inv_id = inv["id"]

    # Paid basic features are now accessible; Pro ERP remains blocked
    for _, url in PAID_BASIC_ENDPOINTS:
        assert client.get(url, headers=_auth(token_a)).status_code == 200, f"Expected 200 on {url}"
    assert client.get("/api/v1/billing/sales", headers=_auth(token_a)).status_code == 403

    # Invoice PDF downloads cleanly
    pdf = client.get(f"/api/billing/invoices/{inv_id}/pdf", headers=_auth(token_a))
    assert pdf.status_code == 200
    assert pdf.content[:4] == b"%PDF"

    # Cross-tenant isolation: Store B CANNOT download Store A's invoice
    assert client.get(f"/api/billing/invoices/{inv_id}/pdf", headers=_auth(token_b)).status_code == 404

    # Duplicate webhook event -> ignored idempotently, NO duplicate invoice
    webhook_payload = json.dumps(
        {
            "event": "payment.captured",
            "payload": {
                "payment": {
                    "entity": {"id": "pay_VALID_001", "order_id": "order_VALID_001", "amount": 300000}
                }
            },
        }
    ).encode("utf-8")
    wh_headers = {
        "X-Razorpay-Signature": _sign_webhook(webhook_payload),
        "X-Razorpay-Event-Id": "evt_dup_001",
    }
    wh1 = client.post("/api/billing/webhook", content=webhook_payload, headers=wh_headers)
    assert wh1.status_code == 200
    wh2 = client.post("/api/billing/webhook", content=webhook_payload, headers=wh_headers)
    assert wh2.status_code == 200
    assert wh2.json()["status"] == "duplicate_ignored"

    # Invalid webhook signature rejected
    wh_bad = client.post("/api/billing/webhook", content=webhook_payload, headers={"X-Razorpay-Signature": "bad"})
    assert wh_bad.status_code == 400

    db = Session()
    assert db.query(SaasInvoice).filter(SaasInvoice.company_id == user_a["company_id"]).count() == 1
    db.close()

    # Refund webhook -> revokes access immediately!
    refund_payload = json.dumps(
        {
            "event": "refund.processed",
            "payload": {
                "refund": {"entity": {"payment_id": "pay_VALID_001"}}
            },
        }
    ).encode("utf-8")
    rf = client.post(
        "/api/billing/webhook",
        content=refund_payload,
        headers={
            "X-Razorpay-Signature": _sign_webhook(refund_payload),
            "X-Razorpay-Event-Id": "evt_refund_001",
        },
    )
    assert rf.status_code == 200
    assert client.get("/api/v1/stock", headers=_auth(token_a)).status_code == 403
    assert client.get("/api/billing/status", headers=_auth(token_a)).json()["entitlements"]["payment_state"] == "REFUNDED"


def test_invoice_generation_failure_keeps_payment_verified_and_allows_retry(env):
    client, Session = env
    token, _ = _register(client, "Retry Store", "retry@example.com", "one_time_website")

    with patch(
        "app.api.v1.saas_billing.create_razorpay_order",
        return_value={"id": "order_RETRY_001", "amount": 300000, "currency": "INR"},
    ):
        ord_r = client.post("/api/billing/create-order", headers=_auth(token), json={"product_type": "one_time_website"})
    pay_id = ord_r.json()["payment_id"]

    # Force invoice generation to fail during verification
    with patch("app.services.activation.generate_saas_invoice_for_payment", side_effect=RuntimeError("PDF store hiccup")):
        ver = client.post(
            "/api/billing/verify-payment",
            headers=_auth(token),
            json={
                "razorpay_order_id": "order_RETRY_001",
                "razorpay_payment_id": "pay_RETRY_001",
                "razorpay_signature": _sign_checkout("order_RETRY_001", "pay_RETRY_001"),
            },
        )
    assert ver.status_code == 200
    assert ver.json()["entitlements"]["payment_state"] == "PAYMENT_VERIFIED"
    assert ver.json()["payment"]["invoice_status"] == "failed"
    assert client.get("/api/v1/stock", headers=_auth(token)).status_code == 200  # Payment stays verified!

    # Retry succeeds and produces downloadable PDF
    retry = client.post(f"/api/billing/invoices/{pay_id}/retry", headers=_auth(token))
    assert retry.status_code == 200
    assert retry.json()["invoice_number"].startswith("PW-")
    pdf = client.get(f"/api/billing/invoices/{retry.json()['id']}/pdf", headers=_auth(token))
    assert pdf.status_code == 200
    assert pdf.content[:4] == b"%PDF"


def test_webhook_amount_mismatch_sets_payment_review_required(env):
    client, _ = env
    token, _ = _register(client, "Mismatch Store", "mismatch@example.com", "one_time_website")

    with patch(
        "app.api.v1.saas_billing.create_razorpay_order",
        return_value={"id": "order_MIS_001", "amount": 300000, "currency": "INR"},
    ):
        client.post("/api/billing/create-order", headers=_auth(token), json={"product_type": "one_time_website"})

    bad_amount = json.dumps(
        {
            "event": "payment.captured",
            "payload": {"payment": {"entity": {"id": "pay_MIS_001", "order_id": "order_MIS_001", "amount": 100}}},
        }
    ).encode("utf-8")
    r = client.post(
        "/api/billing/webhook",
        content=bad_amount,
        headers={
            "X-Razorpay-Signature": _sign_webhook(bad_amount),
            "X-Razorpay-Event-Id": "evt_mis_001",
        },
    )
    assert r.status_code == 200
    assert r.json()["status"] == "review_required"
    assert client.get("/api/billing/status", headers=_auth(token)).json()["entitlements"]["payment_state"] == "PAYMENT_REVIEW_REQUIRED"
    assert client.get("/api/v1/stock", headers=_auth(token)).status_code == 403
