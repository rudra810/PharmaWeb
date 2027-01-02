from datetime import date, datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- Auth ---
class RegisterRequest(BaseModel):
    pharmacy_name: str = Field(..., min_length=2, max_length=160)
    owner_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    phone: str = Field(default="", max_length=24)
    password: str = Field(..., min_length=8, max_length=128)
    city: str = Field(default="", max_length=100)
    state: str = Field(default="Uttar Pradesh", max_length=80)
    product_type: str = Field(default="monthly_subscription")  # monthly_subscription | one_time_website


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8, max_length=128)


# --- Pharmacy ---
class BranchUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=160)
    address_line1: str | None = None
    address_line2: str | None = None
    city: str | None = None
    district: str | None = None
    state: str | None = None
    pincode: str | None = None
    phone: str | None = None
    email: str | None = None
    whatsapp_number: str | None = None
    opening_hours: str | None = None
    map_url: str | None = None
    latitude: str | None = None
    longitude: str | None = None
    gstin: str | None = None
    pan_number: str | None = Field(default=None, max_length=20)
    business_type: str | None = Field(default=None, max_length=60)
    licence_classification: str | None = Field(default=None, max_length=40)
    invoice_prefix: str | None = Field(default=None, max_length=20)
    stock_update_reminder_days: int | None = Field(default=None, ge=1, le=90)


class DrugLicenceIn(BaseModel):
    licence_type: str = Field(default="Retail Drug Licence (Form 20/21)", max_length=80)
    licence_number: str = Field(..., min_length=2, max_length=120)
    holder_name: str = Field(..., min_length=2, max_length=160)
    issuing_authority: str = Field(default="", max_length=160)
    issued_date: date | None = None
    valid_until: date | None = None
    display_on_public_site: bool = True


class PharmacistIn(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=160)
    registration_number: str = Field(..., min_length=2, max_length=100)
    council_name: str = Field(default="State Pharmacy Council", max_length=160)
    qualification: str = Field(default="B.Pharm / D.Pharm", max_length=80)
    valid_until: date | None = None
    is_primary: bool = True
    display_on_public_site: bool = True


class StaffCreateIn(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    phone: str = Field(default="", max_length=24)
    role_name: str = Field(default="pharmacy_staff")  # pharmacist | pharmacy_staff
    password: str = Field(..., min_length=8, max_length=128)


class StaffUpdateIn(BaseModel):
    full_name: str | None = None
    phone: str | None = None
    role_name: str | None = None
    is_active: bool | None = None


# --- Inventory ---
class MedicineIn(BaseModel):
    brand_name: str = Field(..., min_length=1, max_length=180)
    generic_name: str = Field(default="", max_length=180)
    composition: str = Field(default="", max_length=260)
    manufacturer: str = Field(default="", max_length=160)
    strength: str = Field(default="", max_length=80)
    dosage_form: str = Field(default="Tablet", max_length=80)
    pack_size: str = Field(default="10 units", max_length=60)
    hsn_code: str = Field(default="3004", max_length=20)
    gst_rate: Decimal = Field(default=Decimal("12.00"), ge=0, le=28)
    barcode: str = Field(default="", max_length=80)
    category: str = Field(default="General", max_length=80)
    schedule_tag: str = Field(default="OTC / Non-Rx", max_length=40)
    description: str = ""
    show_on_public_site: bool = True


class BatchIn(BaseModel):
    medicine_id: str
    batch_number: str = Field(..., min_length=1, max_length=80)
    manufacturing_date: date | None = None
    expiry_date: date
    purchase_price: Decimal = Field(default=Decimal("0.00"), ge=0)
    selling_price: Decimal = Field(default=Decimal("0.00"), ge=0)
    mrp: Decimal = Field(default=Decimal("0.00"), ge=0)
    available_qty: int = Field(..., ge=0)
    min_stock_threshold: int = Field(default=10, ge=0)
    rack_location: str = Field(default="", max_length=60)
    supplier_name: str = Field(default="", max_length=180)
    supplier_contact: str = Field(default="", max_length=120)


class SimpleStockCreateIn(BaseModel):
    medicine_name: str = Field(..., min_length=1, max_length=180)
    generic_name: str = Field(default="", max_length=180)
    composition: str = Field(default="", max_length=260)
    manufacturer: str = Field(default="", max_length=160)
    batch_number: str = Field(..., min_length=1, max_length=80)
    manufacturing_date: date | None = None
    expiry_date: date
    quantity: int = Field(..., ge=0)
    mrp: Decimal = Field(default=Decimal("0.00"), ge=0)
    purchase_price: Decimal = Field(default=Decimal("0.00"), ge=0)
    min_stock_threshold: int = Field(default=10, ge=0)
    supplier_name: str = Field(default="", max_length=180)
    supplier_contact: str = Field(default="", max_length=120)


class SimpleStockUpdateIn(BaseModel):
    medicine_name: str | None = Field(default=None, min_length=1, max_length=180)
    generic_name: str | None = Field(default=None, max_length=180)
    composition: str | None = Field(default=None, max_length=260)
    manufacturer: str | None = Field(default=None, max_length=160)
    batch_number: str | None = Field(default=None, min_length=1, max_length=80)
    manufacturing_date: date | None = None
    expiry_date: date | None = None
    quantity: int | None = Field(default=None, ge=0)
    mrp: Decimal | None = Field(default=None, ge=0)
    purchase_price: Decimal | None = Field(default=None, ge=0)
    min_stock_threshold: int | None = Field(default=None, ge=0)
    supplier_name: str | None = Field(default=None, max_length=180)
    supplier_contact: str | None = Field(default=None, max_length=120)
    reason: str = Field(default="Stock updated", max_length=255)


class BatchAdjustIn(BaseModel):
    quantity_change: int
    reason: str = Field(default="Manual stock adjustment", max_length=255)


# --- Suppliers / Customers / Purchases ---
class SupplierIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=180)
    contact_person: str = ""
    phone: str = ""
    email: str = ""
    gstin: str = ""
    drug_licence_no: str = ""
    address: str = ""
    notes: str = ""


class CustomerIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=160)
    phone: str = ""
    email: str = ""
    gstin: str = ""
    address: str = ""
    state: str = ""
    notes: str = ""


class PurchaseItemIn(BaseModel):
    medicine_id: str
    batch_number: str = Field(..., min_length=1, max_length=80)
    expiry_date: date
    quantity: int = Field(..., gt=0)
    purchase_price: Decimal = Field(..., ge=0)
    selling_price: Decimal = Field(..., ge=0)
    mrp: Decimal = Field(default=Decimal("0.00"), ge=0)
    gst_rate: Decimal = Field(default=Decimal("12.00"), ge=0, le=28)


class PurchaseIn(BaseModel):
    supplier_id: str | None = None
    supplier_invoice_no: str = ""
    purchase_date: date
    payment_status: str = "paid"
    notes: str = ""
    items: list[PurchaseItemIn] = Field(..., min_length=1)


# --- Billing / Sales ---
class SaleItemIn(BaseModel):
    medicine_id: str
    batch_id: str | None = None  # If omitted, FEFO automatically allocates earliest non-expired batch(es)
    quantity: int = Field(..., gt=0)
    unit_price: Decimal | None = Field(default=None, ge=0)
    discount_percent: Decimal = Field(default=Decimal("0.00"), ge=0, le=100)


class SaleCreateIn(BaseModel):
    customer_id: str | None = None
    customer_name: str = Field(default="Walk-in Customer", max_length=160)
    customer_phone: str = Field(default="", max_length=24)
    customer_gstin: str = Field(default="", max_length=20)
    tax_mode: str = Field(default="intra_state")  # intra_state | inter_state
    pricing_mode: str = Field(default="inclusive")  # inclusive | exclusive
    payment_method: str = Field(default="cash")  # cash | upi | card | credit
    idempotency_key: str | None = Field(default=None, max_length=80)
    notes: str = ""
    items: list[SaleItemIn] = Field(..., min_length=1)


class SaleCancelIn(BaseModel):
    reason: str = Field(default="Cancelled by pharmacy", min_length=2, max_length=255)


class SaleReturnItemIn(BaseModel):
    sale_item_id: str
    quantity: int = Field(..., gt=0)


class SaleReturnIn(BaseModel):
    reason: str = Field(default="Customer return", max_length=255)
    items: list[SaleReturnItemIn] = Field(..., min_length=1)


# --- Website ---
class WebsiteUpdateIn(BaseModel):
    slug: str | None = Field(default=None, min_length=3, max_length=80)
    theme: str | None = None  # emerald_clinical | modern_forest | clean_minimal
    tagline: str | None = Field(default=None, max_length=220)
    about_text: str | None = None
    primary_color: str | None = Field(default=None, max_length=16)
    show_medicines: bool | None = None
    show_prices_public: bool | None = None
    custom_disclaimer: str | None = None
    seo_title: str | None = Field(default=None, max_length=180)
    seo_description: str | None = Field(default=None, max_length=320)
    is_published: bool | None = None


# --- Payments / Support ---
class PaymentSubmitIn(BaseModel):
    product_type: str = Field(default="monthly_subscription")  # monthly_subscription | one_time_website | additional_branch
    reference_id: str = Field(..., min_length=4, max_length=120)
    payer_note: str = Field(default="", max_length=255)


class SupportTicketIn(BaseModel):
    subject: str = Field(..., min_length=3, max_length=180)
    message: str = Field(..., min_length=5, max_length=2000)
    priority: str = Field(default="normal")


# --- Admin ---
class AdminTenantStatusIn(BaseModel):
    status: str  # active | suspended | pending_approval
    notes: str = ""


class AdminLicenceReviewIn(BaseModel):
    verification_status: str  # verified | rejected | pending
    verification_notes: str = ""


class AdminPaymentReviewIn(BaseModel):
    status: str  # verified | rejected
    admin_notes: str = ""
    extend_days: int = Field(default=30, ge=1, le=3650)


class AdminTicketReplyIn(BaseModel):
    status: str = "resolved"
    admin_reply: str = Field(..., min_length=1, max_length=2000)


class AdminSubscriptionUpdateIn(BaseModel):
    status: str | None = None
    staff_limit: int | None = Field(default=None, ge=1, le=100)
    branch_limit: int | None = Field(default=None, ge=1, le=100)
    expires_at: datetime | None = None
    notes: str | None = None


class AdminSettingUpdateIn(BaseModel):
    value_json: dict
    description: str | None = None
