import uuid
from datetime import date, datetime
from decimal import Decimal
from enum import Enum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.security import utcnow


def new_id() -> str:
    return str(uuid.uuid4())


class RoleName(str, Enum):
    SUPER_ADMIN = "super_admin"
    PHARMACY_OWNER = "pharmacy_owner"
    PHARMACIST = "pharmacist"
    PHARMACY_STAFF = "pharmacy_staff"


class ProductType(str, Enum):
    ONE_TIME_WEBSITE = "one_time_website"
    MONTHLY_SUBSCRIPTION = "monthly_subscription"
    ADDITIONAL_BRANCH = "additional_branch"


class SubscriptionStatus(str, Enum):
    TRIAL = "trial"
    PENDING_PAYMENT = "pending_payment"
    ACTIVE = "active"
    EXPIRED = "expired"
    SUSPENDED = "suspended"


class PaymentStatus(str, Enum):
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"


class PaymentState(str, Enum):
    UNPAID = "UNPAID"
    PAYMENT_PENDING = "PAYMENT_PENDING"
    PAYMENT_VERIFIED = "PAYMENT_VERIFIED"
    PAYMENT_FAILED = "PAYMENT_FAILED"
    REFUNDED = "REFUNDED"
    PAYMENT_REVIEW_REQUIRED = "PAYMENT_REVIEW_REQUIRED"


class TenantStatus(str, Enum):
    PENDING_APPROVAL = "pending_approval"
    ACTIVE = "active"
    SUSPENDED = "suspended"


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    description: Mapped[str] = mapped_column(String(255), default="")


class Company(Base, TimestampMixin):
    __tablename__ = "companies"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    legal_name: Mapped[str] = mapped_column(String(200), default="")
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    owner_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(180), nullable=False, index=True)
    phone: Mapped[str] = mapped_column(String(24), default="")
    gstin: Mapped[str] = mapped_column(String(20), default="")
    state: Mapped[str] = mapped_column(String(80), default="Uttar Pradesh")
    status: Mapped[str] = mapped_column(
        String(30), default=TenantStatus.ACTIVE.value, nullable=False, index=True
    )
    plan_type: Mapped[str] = mapped_column(
        String(40), default=ProductType.MONTHLY_SUBSCRIPTION.value, nullable=False
    )
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    notes: Mapped[str] = mapped_column(Text, default="")

    branches: Mapped[list["PharmacyBranch"]] = relationship(
        back_populates="company", cascade="all, delete-orphan"
    )
    users: Mapped[list["User"]] = relationship(back_populates="company")
    subscriptions: Mapped[list["Subscription"]] = relationship(
        back_populates="company", cascade="all, delete-orphan"
    )


class PharmacyBranch(Base, TimestampMixin):
    __tablename__ = "pharmacy_branches"
    __table_args__ = (
        UniqueConstraint("company_id", "code", name="uq_branch_company_code"),
        Index("ix_branch_company", "company_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    code: Mapped[str] = mapped_column(String(32), default="MAIN", nullable=False)
    slug: Mapped[str] = mapped_column(String(110), unique=True, nullable=False, index=True)
    address_line1: Mapped[str] = mapped_column(String(240), default="")
    address_line2: Mapped[str] = mapped_column(String(240), default="")
    city: Mapped[str] = mapped_column(String(100), default="")
    district: Mapped[str] = mapped_column(String(100), default="")
    state: Mapped[str] = mapped_column(String(80), default="")
    pincode: Mapped[str] = mapped_column(String(12), default="")
    phone: Mapped[str] = mapped_column(String(24), default="")
    email: Mapped[str] = mapped_column(String(180), default="")
    whatsapp_number: Mapped[str] = mapped_column(String(24), default="")
    opening_hours: Mapped[str] = mapped_column(String(160), default="9:00 AM - 9:30 PM (Daily)")
    map_url: Mapped[str] = mapped_column(String(500), default="")
    latitude: Mapped[str] = mapped_column(String(32), default="")
    longitude: Mapped[str] = mapped_column(String(32), default="")
    gstin: Mapped[str] = mapped_column(String(20), default="")
    pan_number: Mapped[str] = mapped_column(String(20), default="")
    business_type: Mapped[str] = mapped_column(String(60), default="proprietorship")
    licence_classification: Mapped[str] = mapped_column(String(40), default="retail")
    invoice_prefix: Mapped[str] = mapped_column(String(20), default="INV")
    next_invoice_seq: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    compliance_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    disclosure_checklist: Mapped[dict] = mapped_column(JSON, default=dict)
    stock_update_reminder_days: Mapped[int] = mapped_column(Integer, default=7, nullable=False)

    company: Mapped["Company"] = relationship(back_populates="branches")
    licences: Mapped[list["DrugLicence"]] = relationship(
        back_populates="branch", cascade="all, delete-orphan"
    )
    pharmacists: Mapped[list["RegisteredPharmacist"]] = relationship(
        back_populates="branch", cascade="all, delete-orphan"
    )
    website: Mapped["PharmacyWebsite | None"] = relationship(
        back_populates="branch", uselist=False, cascade="all, delete-orphan"
    )


class User(Base, TimestampMixin):
    __tablename__ = "users"
    __table_args__ = (Index("ix_user_company_role", "company_id", "role_name"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    company_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=True
    )
    branch_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("pharmacy_branches.id", ondelete="SET NULL"), nullable=True
    )
    role_id: Mapped[str] = mapped_column(String(36), ForeignKey("roles.id"), nullable=False)
    role_name: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(180), unique=True, nullable=False, index=True)
    phone: Mapped[str] = mapped_column(String(24), default="")
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    token_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    company: Mapped["Company | None"] = relationship(back_populates="users")
    role: Mapped["Role"] = relationship()


class DrugLicence(Base, TimestampMixin):
    __tablename__ = "drug_licences"
    __table_args__ = (Index("ix_licence_company_branch", "company_id", "branch_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    branch_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("pharmacy_branches.id", ondelete="CASCADE"), nullable=False
    )
    licence_type: Mapped[str] = mapped_column(String(80), default="Retail Drug Licence (Form 20/21)")
    licence_number: Mapped[str] = mapped_column(String(120), nullable=False)
    holder_name: Mapped[str] = mapped_column(String(160), nullable=False)
    issuing_authority: Mapped[str] = mapped_column(String(160), default="")
    issued_date: Mapped[date | None] = mapped_column(Date)
    valid_until: Mapped[date | None] = mapped_column(Date)
    document_key: Mapped[str] = mapped_column(String(400), default="")
    document_filename: Mapped[str] = mapped_column(String(200), default="")
    verification_status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False)
    verification_notes: Mapped[str] = mapped_column(Text, default="")
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verified_by_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"))
    display_on_public_site: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    branch: Mapped["PharmacyBranch"] = relationship(back_populates="licences")


class RegisteredPharmacist(Base, TimestampMixin):
    __tablename__ = "registered_pharmacists"
    __table_args__ = (Index("ix_pharmacist_company_branch", "company_id", "branch_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    branch_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("pharmacy_branches.id", ondelete="CASCADE"), nullable=False
    )
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    registration_number: Mapped[str] = mapped_column(String(100), nullable=False)
    council_name: Mapped[str] = mapped_column(String(160), default="State Pharmacy Council")
    qualification: Mapped[str] = mapped_column(String(80), default="B.Pharm / D.Pharm")
    valid_until: Mapped[date | None] = mapped_column(Date)
    photo_url: Mapped[str] = mapped_column(String(500), default="")
    document_key: Mapped[str] = mapped_column(String(400), default="")
    verification_status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    display_on_public_site: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    branch: Mapped["PharmacyBranch"] = relationship(back_populates="pharmacists")


class Medicine(Base, TimestampMixin):
    __tablename__ = "medicines"
    __table_args__ = (
        Index("ix_medicine_company_brand", "company_id", "brand_name"),
        Index("ix_medicine_company_barcode", "company_id", "barcode"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    brand_name: Mapped[str] = mapped_column(String(180), nullable=False)
    generic_name: Mapped[str] = mapped_column(String(180), default="")
    composition: Mapped[str] = mapped_column(String(260), default="")
    manufacturer: Mapped[str] = mapped_column(String(160), default="")
    strength: Mapped[str] = mapped_column(String(80), default="")
    dosage_form: Mapped[str] = mapped_column(String(80), default="Tablet")
    pack_size: Mapped[str] = mapped_column(String(60), default="10 units")
    hsn_code: Mapped[str] = mapped_column(String(20), default="3004")
    gst_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("12.00"), nullable=False)
    barcode: Mapped[str] = mapped_column(String(80), default="")
    category: Mapped[str] = mapped_column(String(80), default="General")
    schedule_tag: Mapped[str] = mapped_column(String(40), default="OTC / Non-Rx")
    description: Mapped[str] = mapped_column(Text, default="")
    show_on_public_site: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    batches: Mapped[list["MedicineBatch"]] = relationship(
        back_populates="medicine", cascade="all, delete-orphan"
    )


class MedicineBatch(Base, TimestampMixin):
    __tablename__ = "medicine_batches"
    __table_args__ = (
        UniqueConstraint("branch_id", "medicine_id", "batch_number", name="uq_batch_branch_med_num"),
        CheckConstraint("available_qty >= 0", name="ck_batch_qty_non_negative"),
        Index("ix_batch_company_branch_exp", "company_id", "branch_id", "expiry_date"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    branch_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("pharmacy_branches.id", ondelete="CASCADE"), nullable=False
    )
    medicine_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("medicines.id", ondelete="CASCADE"), nullable=False
    )
    batch_number: Mapped[str] = mapped_column(String(80), nullable=False)
    manufacturing_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    expiry_date: Mapped[date] = mapped_column(Date, nullable=False)
    purchase_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("0.00"), nullable=False
    )
    selling_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("0.00"), nullable=False
    )
    mrp: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    available_qty: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    min_stock_threshold: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    rack_location: Mapped[str] = mapped_column(String(60), default="")
    supplier_name: Mapped[str] = mapped_column(String(180), default="")
    supplier_contact: Mapped[str] = mapped_column(String(120), default="")
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    medicine: Mapped["Medicine"] = relationship(back_populates="batches")


class InventoryTransaction(Base):
    __tablename__ = "inventory_transactions"
    __table_args__ = (Index("ix_invtx_company_branch", "company_id", "branch_id", "created_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    branch_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("pharmacy_branches.id", ondelete="CASCADE"), nullable=False
    )
    medicine_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("medicines.id", ondelete="CASCADE"), nullable=False
    )
    batch_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("medicine_batches.id", ondelete="CASCADE"), nullable=False
    )
    tx_type: Mapped[str] = mapped_column(String(40), nullable=False)
    quantity_change: Mapped[int] = mapped_column(Integer, nullable=False)
    balance_after: Mapped[int] = mapped_column(Integer, nullable=False)
    reference_type: Mapped[str] = mapped_column(String(40), default="")
    reference_id: Mapped[str] = mapped_column(String(36), default="")
    notes: Mapped[str] = mapped_column(String(255), default="")
    created_by_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class Supplier(Base, TimestampMixin):
    __tablename__ = "suppliers"
    __table_args__ = (Index("ix_supplier_company", "company_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    contact_person: Mapped[str] = mapped_column(String(120), default="")
    phone: Mapped[str] = mapped_column(String(24), default="")
    email: Mapped[str] = mapped_column(String(180), default="")
    gstin: Mapped[str] = mapped_column(String(20), default="")
    drug_licence_no: Mapped[str] = mapped_column(String(100), default="")
    address: Mapped[str] = mapped_column(Text, default="")
    notes: Mapped[str] = mapped_column(Text, default="")


class Customer(Base, TimestampMixin):
    __tablename__ = "customers"
    __table_args__ = (Index("ix_customer_company", "company_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    phone: Mapped[str] = mapped_column(String(24), default="", index=True)
    email: Mapped[str] = mapped_column(String(180), default="")
    gstin: Mapped[str] = mapped_column(String(20), default="")
    address: Mapped[str] = mapped_column(Text, default="")
    state: Mapped[str] = mapped_column(String(80), default="")
    notes: Mapped[str] = mapped_column(Text, default="")


class Purchase(Base, TimestampMixin):
    __tablename__ = "purchases"
    __table_args__ = (Index("ix_purchase_company_branch", "company_id", "branch_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    branch_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("pharmacy_branches.id", ondelete="CASCADE"), nullable=False
    )
    supplier_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("suppliers.id"))
    supplier_invoice_no: Mapped[str] = mapped_column(String(80), default="")
    purchase_date: Mapped[date] = mapped_column(Date, nullable=False)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"))
    gst_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"))
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"))
    payment_status: Mapped[str] = mapped_column(String(30), default="paid")
    notes: Mapped[str] = mapped_column(Text, default="")
    created_by_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"))

    items: Mapped[list["PurchaseItem"]] = relationship(
        back_populates="purchase", cascade="all, delete-orphan"
    )
    supplier: Mapped["Supplier | None"] = relationship()


class PurchaseItem(Base):
    __tablename__ = "purchase_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    purchase_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("purchases.id", ondelete="CASCADE"), nullable=False
    )
    medicine_id: Mapped[str] = mapped_column(String(36), ForeignKey("medicines.id"), nullable=False)
    batch_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("medicine_batches.id"), nullable=False
    )
    batch_number: Mapped[str] = mapped_column(String(80), nullable=False)
    expiry_date: Mapped[date] = mapped_column(Date, nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    purchase_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    selling_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    mrp: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"))
    gst_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("12.00"))
    gst_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"))
    line_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    purchase: Mapped["Purchase"] = relationship(back_populates="items")
    medicine: Mapped["Medicine"] = relationship()


class Sale(Base, TimestampMixin):
    __tablename__ = "sales"
    __table_args__ = (
        UniqueConstraint("branch_id", "invoice_number", name="uq_sale_branch_invoice"),
        UniqueConstraint("company_id", "idempotency_key", name="uq_sale_company_idempotency"),
        Index("ix_sale_company_branch_date", "company_id", "branch_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    branch_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("pharmacy_branches.id", ondelete="CASCADE"), nullable=False
    )
    customer_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("customers.id"))
    customer_name: Mapped[str] = mapped_column(String(160), default="Walk-in Customer")
    customer_phone: Mapped[str] = mapped_column(String(24), default="")
    customer_gstin: Mapped[str] = mapped_column(String(20), default="")
    invoice_number: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(80), nullable=True)
    tax_mode: Mapped[str] = mapped_column(String(20), default="intra_state")  # intra_state | inter_state
    pricing_mode: Mapped[str] = mapped_column(String(20), default="inclusive")  # inclusive | exclusive
    payment_method: Mapped[str] = mapped_column(String(30), default="cash")  # cash | upi | card | credit
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"))
    discount_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"))
    taxable_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"))
    cgst_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"))
    sgst_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"))
    igst_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"))
    round_off: Mapped[Decimal] = mapped_column(Numeric(6, 2), default=Decimal("0.00"))
    grand_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"))
    status: Mapped[str] = mapped_column(String(24), default="completed", index=True)  # completed | cancelled | partially_returned | returned
    cancelled_reason: Mapped[str] = mapped_column(String(255), default="")
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str] = mapped_column(Text, default="")
    created_by_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"))

    items: Mapped[list["SaleItem"]] = relationship(
        back_populates="sale", cascade="all, delete-orphan"
    )
    returns: Mapped[list["SalesReturn"]] = relationship(back_populates="sale")


class SaleItem(Base):
    __tablename__ = "sale_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    sale_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("sales.id", ondelete="CASCADE"), nullable=False
    )
    medicine_id: Mapped[str] = mapped_column(String(36), ForeignKey("medicines.id"), nullable=False)
    batch_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("medicine_batches.id"), nullable=False
    )
    medicine_name: Mapped[str] = mapped_column(String(180), nullable=False)
    hsn_code: Mapped[str] = mapped_column(String(20), default="3004")
    batch_number: Mapped[str] = mapped_column(String(80), nullable=False)
    expiry_date: Mapped[date] = mapped_column(Date, nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    returned_qty: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    discount_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("0.00"))
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"))
    gst_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("12.00"))
    taxable_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"))
    cgst_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"))
    sgst_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"))
    igst_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"))
    line_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    sale: Mapped["Sale"] = relationship(back_populates="items")


class SalesReturn(Base, TimestampMixin):
    __tablename__ = "sales_returns"
    __table_args__ = (Index("ix_return_company_branch", "company_id", "branch_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    branch_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("pharmacy_branches.id", ondelete="CASCADE"), nullable=False
    )
    sale_id: Mapped[str] = mapped_column(String(36), ForeignKey("sales.id"), nullable=False)
    return_number: Mapped[str] = mapped_column(String(40), nullable=False)
    reason: Mapped[str] = mapped_column(String(255), default="")
    refund_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"))
    created_by_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"))

    sale: Mapped["Sale"] = relationship(back_populates="returns")
    items: Mapped[list["SalesReturnItem"]] = relationship(
        back_populates="sales_return", cascade="all, delete-orphan"
    )


class SalesReturnItem(Base):
    __tablename__ = "sales_return_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    sales_return_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("sales_returns.id", ondelete="CASCADE"), nullable=False
    )
    sale_item_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("sale_items.id"), nullable=False
    )
    batch_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("medicine_batches.id"), nullable=False
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    refund_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    sales_return: Mapped["SalesReturn"] = relationship(back_populates="items")


class PharmacyWebsite(Base, TimestampMixin):
    __tablename__ = "pharmacy_websites"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True
    )
    branch_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("pharmacy_branches.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    slug: Mapped[str] = mapped_column(String(110), unique=True, nullable=False, index=True)
    theme: Mapped[str] = mapped_column(String(40), default="emerald_clinical")  # emerald_clinical | modern_forest | clean_minimal
    tagline: Mapped[str] = mapped_column(String(220), default="Trusted neighborhood pharmacy")
    about_text: Mapped[str] = mapped_column(Text, default="")
    primary_color: Mapped[str] = mapped_column(String(16), default="#059669")
    show_medicines: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    show_prices_public: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    custom_disclaimer: Mapped[str] = mapped_column(Text, default="")
    seo_title: Mapped[str] = mapped_column(String(180), default="")
    seo_description: Mapped[str] = mapped_column(String(320), default="")
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_stock_published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    static_export_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    extra_config: Mapped[dict] = mapped_column(JSON, default=dict)

    branch: Mapped["PharmacyBranch"] = relationship(back_populates="website")


class StockPublication(Base):
    __tablename__ = "stock_publications"
    __table_args__ = (Index("ix_stockpub_company_branch", "company_id", "branch_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    branch_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("pharmacy_branches.id", ondelete="CASCADE"), nullable=False
    )
    medicine_count: Mapped[int] = mapped_column(Integer, default=0)
    in_stock_count: Mapped[int] = mapped_column(Integer, default=0)
    published_by_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"))
    notes: Mapped[str] = mapped_column(String(255), default="")
    published_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class QRCodeRecord(Base, TimestampMixin):
    __tablename__ = "qr_codes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True
    )
    branch_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("pharmacy_branches.id", ondelete="CASCADE"), nullable=False
    )
    label: Mapped[str] = mapped_column(String(120), default="Public Pharmacy Website")
    target_url: Mapped[str] = mapped_column(String(500), nullable=False)
    svg_data: Mapped[str] = mapped_column(Text, default="")
    download_count: Mapped[int] = mapped_column(Integer, default=0)


class Subscription(Base, TimestampMixin):
    __tablename__ = "subscriptions"
    __table_args__ = (Index("ix_sub_company_status", "company_id", "status"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    product_type: Mapped[str] = mapped_column(
        String(40), default=ProductType.MONTHLY_SUBSCRIPTION.value, nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(30), default=SubscriptionStatus.PENDING_PAYMENT.value, nullable=False
    )
    payment_state: Mapped[str] = mapped_column(
        String(32), default=PaymentState.UNPAID.value, nullable=False, index=True
    )
    price_inr: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("499.00"))
    staff_limit: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    branch_limit: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    activated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    active_payment_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    auto_renew: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str] = mapped_column(Text, default="")

    company: Mapped["Company"] = relationship(back_populates="subscriptions")


class Payment(Base, TimestampMixin):
    __tablename__ = "payments"
    __table_args__ = (Index("ix_payment_company_status", "company_id", "status"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    subscription_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("subscriptions.id", ondelete="SET NULL")
    )
    product_type: Mapped[str] = mapped_column(String(40), nullable=False)
    provider: Mapped[str] = mapped_column(String(30), default="manual_upi", nullable=False)
    amount_inr: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="INR")
    reference_id: Mapped[str] = mapped_column(String(120), nullable=False)
    payer_note: Mapped[str] = mapped_column(String(255), default="")
    status: Mapped[str] = mapped_column(
        String(24), default=PaymentStatus.PENDING.value, nullable=False, index=True
    )
    payment_state: Mapped[str] = mapped_column(
        String(32), default=PaymentState.PAYMENT_PENDING.value, nullable=False, index=True
    )
    razorpay_order_id: Mapped[str | None] = mapped_column(String(100), unique=True, nullable=True, index=True)
    razorpay_payment_id: Mapped[str | None] = mapped_column(String(100), unique=True, nullable=True, index=True)
    razorpay_signature: Mapped[str] = mapped_column(String(255), default="")
    amount_paise: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    failure_reason: Mapped[str] = mapped_column(String(255), default="")
    activated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    refunded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    invoice_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    invoice_status: Mapped[str] = mapped_column(String(32), default="not_generated", nullable=False)
    invoice_error: Mapped[str] = mapped_column(String(255), default="")
    raw_metadata: Mapped[dict] = mapped_column(JSON, default=dict)
    verified_by_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    admin_notes: Mapped[str] = mapped_column(Text, default="")


class PaymentWebhookEvent(Base):
    __tablename__ = "payment_webhook_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    event_id: Mapped[str] = mapped_column(String(140), unique=True, nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(80), nullable=False)
    razorpay_order_id: Mapped[str] = mapped_column(String(100), default="", index=True)
    razorpay_payment_id: Mapped[str] = mapped_column(String(100), default="")
    payload_json: Mapped[dict] = mapped_column(JSON, default=dict)
    processing_status: Mapped[str] = mapped_column(String(32), default="processed", nullable=False)
    error_message: Mapped[str] = mapped_column(String(255), default="")
    processed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class SaasInvoice(Base, TimestampMixin):
    __tablename__ = "saas_invoices"
    __table_args__ = (
        Index("ix_saas_inv_company", "company_id", "issued_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    invoice_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    sequence_number: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )
    payment_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("payments.id", ondelete="RESTRICT"), unique=True, nullable=False
    )
    product_type: Mapped[str] = mapped_column(String(40), nullable=False)
    package_description: Mapped[str] = mapped_column(String(240), nullable=False)

    # Buyer (pharmacy) snapshot captured at issuance
    buyer_name: Mapped[str] = mapped_column(String(200), nullable=False)
    buyer_email: Mapped[str] = mapped_column(String(180), default="")
    buyer_phone: Mapped[str] = mapped_column(String(30), default="")
    buyer_address: Mapped[str] = mapped_column(Text, default="")
    buyer_state: Mapped[str] = mapped_column(String(80), default="")
    buyer_gstin: Mapped[str] = mapped_column(String(20), default="")

    # Seller (PharmaWeb) snapshot — blank GSTIN if unconfigured; NEVER fabricated
    seller_name: Mapped[str] = mapped_column(String(200), default="PharmaWeb")
    seller_address: Mapped[str] = mapped_column(Text, default="")
    seller_state: Mapped[str] = mapped_column(String(80), default="")
    seller_gstin: Mapped[str] = mapped_column(String(20), default="")

    tax_mode: Mapped[str] = mapped_column(String(20), default="non_gst", nullable=False)  # non_gst | intra_state | inter_state
    gst_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("0.00"), nullable=False)
    taxable_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    cgst_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    sgst_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    igst_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(8), default="INR", nullable=False)

    payment_status: Mapped[str] = mapped_column(String(32), default="PAID", nullable=False)
    payment_provider: Mapped[str] = mapped_column(String(30), default="razorpay", nullable=False)
    razorpay_order_id: Mapped[str] = mapped_column(String(100), default="")
    razorpay_payment_id: Mapped[str] = mapped_column(String(100), default="")
    payment_reference: Mapped[str] = mapped_column(String(120), default="")
    issued_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class SupportTicket(Base, TimestampMixin):
    __tablename__ = "support_tickets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_by_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"))
    subject: Mapped[str] = mapped_column(String(180), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default="normal")
    status: Mapped[str] = mapped_column(String(24), default="open")  # open | pending | resolved | closed
    assigned_to_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    internal_notes: Mapped[str] = mapped_column(Text, default="")
    admin_reply: Mapped[str] = mapped_column(Text, default="")


class PlatformSetting(Base, TimestampMixin):
    __tablename__ = "platform_settings"

    key: Mapped[str] = mapped_column(String(80), primary_key=True)
    value_json: Mapped[dict] = mapped_column(JSON, default=dict)
    description: Mapped[str] = mapped_column(String(255), default="")


class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (Index("ix_audit_company_created", "company_id", "created_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    company_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("companies.id", ondelete="SET NULL"), nullable=True
    )
    branch_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    actor_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"))
    actor_email: Mapped[str] = mapped_column(String(180), default="")
    actor_role: Mapped[str] = mapped_column(String(40), default="")
    action: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(60), default="")
    entity_id: Mapped[str] = mapped_column(String(60), default="")
    reason: Mapped[str] = mapped_column(String(255), default="")
    ip_address: Mapped[str] = mapped_column(String(64), default="")
    previous_value: Mapped[dict] = mapped_column(JSON, default=dict)
    new_value: Mapped[dict] = mapped_column(JSON, default=dict)
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
