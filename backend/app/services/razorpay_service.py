import hashlib
import hmac

import httpx

from app.core.config import get_settings

RAZORPAY_API_BASE = "https://api.razorpay.com/v1"


class RazorpayNotConfiguredError(RuntimeError):
    """Raised when Razorpay API credentials are missing."""


class RazorpayGatewayError(RuntimeError):
    """Raised when Razorpay API returns an error or network failure."""


def is_razorpay_configured() -> bool:
    s = get_settings()
    return bool(s.RAZORPAY_KEY_ID and s.RAZORPAY_KEY_SECRET)


def is_webhook_configured() -> bool:
    s = get_settings()
    return bool(s.RAZORPAY_WEBHOOK_SECRET)


def create_razorpay_order(*, amount_paise: int, currency: str, receipt: str, notes: dict | None = None) -> dict:
    s = get_settings()
    if not is_razorpay_configured():
        raise RazorpayNotConfiguredError(
            "Razorpay credentials are not configured on the server. "
            "Set RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET to accept online Razorpay payments."
        )
    if amount_paise <= 0:
        raise ValueError("Order amount must be greater than zero.")

    payload = {
        "amount": amount_paise,
        "currency": currency,
        "receipt": receipt[:40],
        "notes": notes or {},
    }
    try:
        with httpx.Client(timeout=20.0) as client:
            resp = client.post(
                f"{RAZORPAY_API_BASE}/orders",
                auth=(s.RAZORPAY_KEY_ID, s.RAZORPAY_KEY_SECRET),
                json=payload,
            )
    except httpx.HTTPError as exc:
        raise RazorpayGatewayError(f"Unable to reach Razorpay API: {exc}") from exc

    if resp.status_code >= 400:
        detail = resp.text[:250]
        try:
            detail = resp.json().get("error", {}).get("description", detail)
        except Exception:
            pass
        raise RazorpayGatewayError(f"Razorpay order creation failed: {detail}")

    return resp.json()


def fetch_razorpay_payment(payment_id: str) -> dict:
    s = get_settings()
    if not is_razorpay_configured():
        raise RazorpayNotConfiguredError("Razorpay credentials are not configured on the server.")
    try:
        with httpx.Client(timeout=20.0) as client:
            resp = client.get(
                f"{RAZORPAY_API_BASE}/payments/{payment_id}",
                auth=(s.RAZORPAY_KEY_ID, s.RAZORPAY_KEY_SECRET),
            )
    except httpx.HTTPError as exc:
        raise RazorpayGatewayError(f"Unable to reach Razorpay API: {exc}") from exc
    if resp.status_code >= 400:
        raise RazorpayGatewayError(f"Razorpay payment lookup failed ({resp.status_code}).")
    return resp.json()


def fetch_razorpay_order_payments(order_id: str) -> list[dict]:
    s = get_settings()
    if not is_razorpay_configured():
        raise RazorpayNotConfiguredError("Razorpay credentials are not configured on the server.")
    try:
        with httpx.Client(timeout=20.0) as client:
            resp = client.get(
                f"{RAZORPAY_API_BASE}/orders/{order_id}/payments",
                auth=(s.RAZORPAY_KEY_ID, s.RAZORPAY_KEY_SECRET),
            )
    except httpx.HTTPError as exc:
        raise RazorpayGatewayError(f"Unable to reach Razorpay API: {exc}") from exc
    if resp.status_code >= 400:
        raise RazorpayGatewayError(f"Razorpay order payments lookup failed ({resp.status_code}).")
    return resp.json().get("items", [])


def verify_checkout_signature(*, order_id: str, payment_id: str, signature: str) -> bool:
    """Server-side HMAC-SHA256 verification of Razorpay checkout signature."""
    s = get_settings()
    if not s.RAZORPAY_KEY_SECRET or not order_id or not payment_id or not signature:
        return False
    message = f"{order_id}|{payment_id}".encode("utf-8")
    expected = hmac.new(s.RAZORPAY_KEY_SECRET.encode("utf-8"), message, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature.strip())


def verify_webhook_signature(*, raw_body: bytes, signature: str) -> bool:
    """Server-side HMAC-SHA256 verification of Razorpay webhook raw body."""
    s = get_settings()
    if not s.RAZORPAY_WEBHOOK_SECRET or not raw_body or not signature:
        return False
    expected = hmac.new(s.RAZORPAY_WEBHOOK_SECRET.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature.strip())


def initiate_razorpay_refund(*, payment_id: str, amount_paise: int | None = None, notes: dict | None = None) -> dict:
    """Initiate a full or partial refund through Razorpay Refunds API."""
    s = get_settings()
    if not is_razorpay_configured():
        raise RazorpayNotConfiguredError(
            "Razorpay credentials are not configured on the server. Cannot initiate online refund."
        )
    payload: dict = {"notes": notes or {}}
    if amount_paise is not None:
        payload["amount"] = int(amount_paise)
    try:
        with httpx.Client(timeout=20.0) as client:
            resp = client.post(
                f"{RAZORPAY_API_BASE}/payments/{payment_id}/refund",
                auth=(s.RAZORPAY_KEY_ID, s.RAZORPAY_KEY_SECRET),
                json=payload,
            )
    except httpx.HTTPError as exc:
        raise RazorpayGatewayError(f"Unable to reach Razorpay Refunds API: {exc}") from exc
    if resp.status_code >= 400:
        detail = resp.text[:250]
        try:
            detail = resp.json().get("error", {}).get("description", detail)
        except Exception:
            pass
        raise RazorpayGatewayError(f"Razorpay refund failed: {detail}")
    return resp.json()
