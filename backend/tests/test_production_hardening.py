import os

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
from app.core.entitlements import get_company_entitlements  # noqa: E402
from app.core.rate_limit import reset_rate_limits  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.main import app  # noqa: E402
from app.models import (  # noqa: E402
    AuditLog,
    Payment,
    PaymentState,
    PaymentStatus,
    ProductType,
    Role,
    RoleName,
    Subscription,
    SubscriptionStatus,
    SupportTicket,
    User,
)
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
            full_name="Hardening SA",
            email="sa-hard@example.com",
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


def _login_sa(client: TestClient) -> str:
    r = client.post("/api/v1/auth/login", json={"email": "sa-hard@example.com", "password": "AdminSecret@123"})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def _register(client: TestClient, name: str, email: str):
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
            "product_type": "one_time_website",
        },
    )
    assert r.status_code == 201, r.text
    return r.json()["access_token"], r.json()["user"]


def test_missing_company_id_returns_locked(env):
    _, Session = env
    db = Session()
    try:
        ent_none = get_company_entitlements(db, None)
        assert ent_none["tier"] == "locked"
        assert ent_none["has_verified_payment"] is False
        assert ent_none["features"]["dashboard"] is False
        assert ent_none["features"]["pos_billing"] is False

        ent_empty = get_company_entitlements(db, "")
        assert ent_empty["tier"] == "locked"
        assert ent_empty["has_verified_payment"] is False
    finally:
        db.close()


def test_logout_revokes_jwt_immediately(env):
    client, _ = env
    token, _ = _register(client, "LogoutRx", "logoutrx@example.com")
    assert client.get("/api/v1/auth/me", headers=_auth(token)).status_code == 200
    out = client.post("/api/v1/auth/logout", headers=_auth(token))
    assert out.status_code == 200
    # Old JWT must be rejected immediately after token_version bump
    assert client.get("/api/v1/auth/me", headers=_auth(token)).status_code == 401


def test_admin_login_logs_audit_and_blocks_non_admin(env):
    client, Session = env
    sa_token = _login_sa(client)
    owner_token, _ = _register(client, "NonAdminRx", "nonadmin@example.com")

    db = Session()
    try:
        log = db.query(AuditLog).filter(AuditLog.action == "admin_login").first()
        assert log is not None
        assert log.actor_email == "sa-hard@example.com"
    finally:
        db.close()

    # Non-admin & unauthenticated must be blocked on all new admin endpoints
    endpoints = [
        ("GET", "/api/v1/admin/overview"),
        ("GET", "/api/v1/admin/subscriptions"),
        ("GET", "/api/v1/admin/payments/export"),
        ("GET", "/api/v1/admin/users"),
        ("GET", "/api/v1/admin/settings"),
        ("GET", "/api/v1/admin/audit-logs"),
    ]
    for method, path in endpoints:
        assert client.request(method, path).status_code == 401, path
        assert client.request(method, path, headers=_auth(owner_token)).status_code == 403, path

    assert client.get("/api/v1/admin/overview?days=30", headers=_auth(sa_token)).status_code == 200


def test_admin_overview_tenant_edit_and_subscription_reason_required(env):
    client, Session = env
    sa_token = _login_sa(client)
    _, owner = _register(client, "TenantEditRx", "tenantedit@example.com")
    cid = owner["company_id"]

    ov = client.get("/api/v1/admin/overview?days=30", headers=_auth(sa_token))
    assert ov.status_code == 200
    body = ov.json()
    assert body["kpis"]["total_pharmacies"] == 1
    assert isinstance(body["trend"], list) and len(body["trend"]) == 14

    detail = client.get(f"/api/v1/admin/tenants/{cid}", headers=_auth(sa_token))
    assert detail.status_code == 200
    assert detail.json()["company"]["name"] == "TenantEditRx"

    edit = client.patch(
        f"/api/v1/admin/tenants/{cid}",
        headers=_auth(sa_token),
        json={"notes": "Reviewed KYC", "reason": "Manual review note"},
    )
    assert edit.status_code == 200
    assert edit.json()["notes"] == "Reviewed KYC"

    sub_id = owner["subscription"]["id"]
    # Missing reason must fail validation (422)
    bad = client.patch(
        f"/api/v1/admin/subscriptions/{sub_id}",
        headers=_auth(sa_token),
        json={"status": "active", "extend_days": 30},
    )
    assert bad.status_code == 422

    ok = client.patch(
        f"/api/v1/admin/subscriptions/{sub_id}",
        headers=_auth(sa_token),
        json={"status": "active", "extend_days": 30, "staff_limit": 5, "reason": "Promotional onboarding grant"},
    )
    assert ok.status_code == 200
    assert ok.json()["staff_limit"] == 5

    db = Session()
    try:
        audit = db.query(AuditLog).filter(AuditLog.action == "admin_subscription_updated").first()
        assert audit is not None
        assert audit.reason == "Promotional onboarding grant"
        assert audit.previous_value["staff_limit"] == 3
        assert audit.new_value["staff_limit"] == 5
    finally:
        db.close()


def test_admin_payment_guard_refund_and_csv_export(env):
    client, Session = env
    sa_token = _login_sa(client)
    _, owner = _register(client, "PayGuardRx", "payguard@example.com")
    cid = owner["company_id"]

    db = Session()
    rzp_pay = Payment(
        company_id=cid,
        subscription_id=owner["subscription"]["id"],
        product_type=ProductType.ONE_TIME_WEBSITE.value,
        provider="razorpay",
        amount_inr=3000,
        amount_paise=300000,
        currency="INR",
        reference_id="order_unverified_1",
        razorpay_order_id="order_unverified_1",
        razorpay_payment_id=None,
        status=PaymentStatus.PENDING.value,
        payment_state=PaymentState.PAYMENT_PENDING.value,
    )
    upi_pay = Payment(
        company_id=cid,
        subscription_id=owner["subscription"]["id"],
        product_type=ProductType.ONE_TIME_WEBSITE.value,
        provider="manual_upi",
        amount_inr=3000,
        amount_paise=300000,
        currency="INR",
        reference_id="UTR9988776655",
        status=PaymentStatus.PENDING.value,
        payment_state=PaymentState.PAYMENT_PENDING.value,
    )
    db.add_all([rzp_pay, upi_pay])
    db.commit()
    rzp_id, upi_id = rzp_pay.id, upi_pay.id
    db.close()

    # Blind manual approval of Razorpay order without payment_id must be rejected (400)
    blocked = client.patch(
        f"/api/v1/admin/payments/{rzp_id}",
        headers=_auth(sa_token),
        json={"status": "verified", "admin_notes": "looks good"},
    )
    assert blocked.status_code == 400

    # Verify manual UPI payment -> succeeds
    ok = client.patch(
        f"/api/v1/admin/payments/{upi_id}",
        headers=_auth(sa_token),
        json={"status": "verified", "admin_notes": "Bank statement matched"},
    )
    assert ok.status_code == 200
    assert ok.json()["payment_state"] == "PAYMENT_VERIFIED"

    # CSV export works
    csv_res = client.get("/api/v1/admin/payments/export", headers=_auth(sa_token))
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "UTR9988776655" in csv_res.text

    # Refund revokes payment state & logs audit
    ref = client.post(
        f"/api/v1/admin/payments/{upi_id}/refund",
        headers=_auth(sa_token),
        json={"reason": "Customer requested cancellation"},
    )
    assert ref.status_code == 200
    assert ref.json()["payment_state"] == "REFUNDED"


def test_admin_users_no_hash_password_reset_revokes_jwt_and_settings_blocks_secrets(env):
    client, Session = env
    sa_token = _login_sa(client)
    owner_token, owner = _register(client, "UsersRx", "usersrx@example.com")

    users_res = client.get("/api/v1/admin/users?search=usersrx", headers=_auth(sa_token))
    assert users_res.status_code == 200
    rows = users_res.json()
    assert len(rows) == 1
    assert "password_hash" not in rows[0]

    # Reset password -> revokes old JWT immediately
    rp = client.post(
        f"/api/v1/admin/users/{owner['id']}/reset-password",
        headers=_auth(sa_token),
        json={"new_password": "NewPassword@456", "reason": "Owner lockout recovery"},
    )
    assert rp.status_code == 200
    assert client.get("/api/v1/auth/me", headers=_auth(owner_token)).status_code == 401

    # Settings must reject forbidden secret keys
    bad_set = client.put(
        "/api/v1/admin/settings/pricing",
        headers=_auth(sa_token),
        json={"value_json": {"razorpay_key_secret": "should_never_persist"}},
    )
    assert bad_set.status_code == 400

    # Support ticket management
    db = Session()
    t = SupportTicket(company_id=owner["company_id"], subject="Need help", message="Help with GST", status="open", priority="normal")
    db.add(t)
    db.commit()
    tid = t.id
    db.close()

    tk_res = client.patch(
        f"/api/v1/admin/tickets/{tid}",
        headers=_auth(sa_token),
        json={"status": "pending", "priority": "high", "internal_notes": "Escalated", "admin_reply": "Looking into it"},
    )
    assert tk_res.status_code == 200
    assert tk_res.json()["priority"] == "high"
    assert tk_res.json()["status"] == "pending"
