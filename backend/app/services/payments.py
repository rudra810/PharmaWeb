import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal

from app.core.config import get_settings
from app.services.razorpay_service import create_razorpay_order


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
    """Real Razorpay Orders API provider (delegates to razorpay_service)."""

    def create_intent(self, amount_inr: Decimal, description: str) -> PaymentIntentResult:
        amount_paise = int(Decimal(str(amount_inr)) * 100)
        receipt = f"pw_{uuid.uuid4().hex[:20]}"
        order = create_razorpay_order(
            amount_paise=amount_paise,
            currency="INR",
            receipt=receipt,
            notes={"description": description},
        )
        return PaymentIntentResult(
            provider="razorpay",
            status="order_created",
            amount_inr=amount_inr,
            external_order_id=order["id"],
            instructions="Complete checkout using Razorpay. Access unlocks only after server-side signature verification.",
        )


def get_payment_provider() -> PaymentProvider:
    settings = get_settings()
    if settings.PAYMENT_PROVIDER == "razorpay":
        return RazorpayProvider()
    return ManualUPIProvider()
