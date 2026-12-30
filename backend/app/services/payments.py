from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal

from app.core.config import get_settings


@dataclass
class PaymentIntentResult:
    provider: str
    status: str
    amount_inr: Decimal
    instructions: str
    upi_id: str | None = None
    payee_name: str | None = None
    external_order_id: str | None = None


class PaymentProvider(ABC):
    @abstractmethod
    def create_intent(self, amount_inr: Decimal, description: str) -> PaymentIntentResult:
        """Create a payment instruction or gateway order."""


class ManualUPIProvider(PaymentProvider):
    def create_intent(self, amount_inr: Decimal, description: str) -> PaymentIntentResult:
        settings = get_settings()
        return PaymentIntentResult(
            provider="manual_upi",
            status="awaiting_reference",
            amount_inr=amount_inr,
            upi_id=settings.MANUAL_UPI_ID,
            payee_name=settings.MANUAL_UPI_PAYEE_NAME,
            instructions=(
                f"Pay ₹{amount_inr:,.2f} to UPI ID '{settings.MANUAL_UPI_ID}' "
                f"({settings.MANUAL_UPI_PAYEE_NAME}) for {description}. "
                "Then submit your 12-digit UTR / transaction reference ID for admin verification."
            ),
        )


class RazorpayProvider(PaymentProvider):
    """Interface placeholder for future Razorpay integration. Never fakes live payments."""

    def create_intent(self, amount_inr: Decimal, description: str) -> PaymentIntentResult:
        settings = get_settings()
        if not settings.RAZORPAY_KEY_ID or not settings.RAZORPAY_KEY_SECRET:
            raise RuntimeError(
                "Razorpay credentials are not configured. Set RAZORPAY_KEY_ID and "
                "RAZORPAY_KEY_SECRET or switch PAYMENT_PROVIDER=manual_upi."
            )
        raise NotImplementedError(
            "Live Razorpay order creation requires server credentials and webhook setup. "
            "Use manual_upi for local and initial production billing."
        )


def get_payment_provider() -> PaymentProvider:
    settings = get_settings()
    if settings.PAYMENT_PROVIDER == "razorpay":
        return RazorpayProvider()
    return ManualUPIProvider()
