import io
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import utcnow
from app.models import Company, Payment, PaymentState, PharmacyBranch, ProductType, SaasInvoice


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _package_description(product_type: str) -> str:
    if product_type == ProductType.ONE_TIME_WEBSITE.value:
        return "PharmaWeb One-Time Package (Pharmacy Details, Stock Management & Static Website Export)"
    if product_type == ProductType.ADDITIONAL_BRANCH.value:
        return "PharmaWeb Additional Licensed Pharmacy Premises Add-on"
    return "PharmaWeb Monthly SaaS Subscription (Full Pharmacy ERP & Managed Website)"


def generate_saas_invoice_for_payment(db: Session, payment: Payment) -> SaasInvoice:
    """
    Idempotently creates a sequential SaasInvoice ONLY for PAYMENT_VERIFIED payments.
    Never fabricates a seller GSTIN: only calculates GST when PLATFORM_GSTIN and
    PLATFORM_GST_RATE > 0 are explicitly configured.
    """
    if payment.payment_state != PaymentState.PAYMENT_VERIFIED.value:
        raise ValueError("Cannot issue a paid invoice before payment is verified.")

    # Idempotency check: reuse existing invoice if already issued for this payment
    existing = db.query(SaasInvoice).filter(SaasInvoice.payment_id == payment.id).first()
    if existing:
        payment.invoice_id = existing.id
        payment.invoice_status = "generated"
        payment.invoice_error = ""
        return existing

    settings = get_settings()
    company = db.get(Company, payment.company_id)
    branch = (
        db.query(PharmacyBranch)
        .filter(PharmacyBranch.company_id == payment.company_id)
        .order_by(PharmacyBranch.is_primary.desc(), PharmacyBranch.created_at.asc())
        .first()
    )
    if not company:
        raise ValueError("Associated pharmacy company not found.")

    addr_parts = (
        [branch.address_line1, branch.address_line2, branch.city, branch.district, branch.state, branch.pincode]
        if branch
        else [company.state]
    )
    buyer_address = ", ".join([p for p in addr_parts if p])
    buyer_state = (branch.state if branch and branch.state else company.state) or ""
    buyer_gstin = (branch.gstin if branch and branch.gstin else company.gstin) or ""

    seller_gstin = settings.PLATFORM_GSTIN.strip()
    seller_state = settings.PLATFORM_STATE.strip()
    total_amount = _q2(Decimal(str(payment.amount_inr)))

    # Tax treatment: ONLY charge/break out GST when seller GSTIN + positive GST rate are genuinely configured
    gst_rate = Decimal(str(settings.PLATFORM_GST_RATE or 0))
    if seller_gstin and gst_rate > 0:
        divisor = Decimal("1") + (gst_rate / Decimal("100"))
        taxable = _q2(total_amount / divisor)
        gst_total = _q2(total_amount - taxable)
        same_state = bool(seller_state and buyer_state and seller_state.strip().lower() == buyer_state.strip().lower())
        if same_state:
            tax_mode = "intra_state"
            cgst = _q2(gst_total / Decimal("2"))
            sgst = _q2(gst_total - cgst)
            igst = Decimal("0.00")
        else:
            tax_mode = "inter_state"
            cgst = Decimal("0.00")
            sgst = Decimal("0.00")
            igst = gst_total
    else:
        tax_mode = "non_gst"
        gst_rate = Decimal("0.00")
        taxable = total_amount
        cgst = Decimal("0.00")
        sgst = Decimal("0.00")
        igst = Decimal("0.00")

    year = utcnow().year
    prefix = (settings.PLATFORM_INVOICE_PREFIX or "PW").strip().upper()

    # Concurrency-safe unique sequential numbering with retry on IntegrityError
    for attempt in range(5):
        max_seq = db.query(func.coalesce(func.max(SaasInvoice.sequence_number), 0)).scalar() or 0
        next_seq = int(max_seq) + 1
        inv_number = f"{prefix}-{year}-{next_seq:05d}"

        inv = SaasInvoice(
            invoice_number=inv_number,
            sequence_number=next_seq,
            company_id=company.id,
            payment_id=payment.id,
            product_type=payment.product_type,
            package_description=_package_description(payment.product_type),
            buyer_name=company.legal_name or company.name,
            buyer_email=company.email,
            buyer_phone=(branch.phone if branch and branch.phone else company.phone) or "",
            buyer_address=buyer_address,
            buyer_state=buyer_state,
            buyer_gstin=buyer_gstin,
            seller_name=settings.PLATFORM_LEGAL_NAME or "PharmaWeb",
            seller_address=settings.PLATFORM_ADDRESS or "",
            seller_state=seller_state,
            seller_gstin=seller_gstin,
            tax_mode=tax_mode,
            gst_rate=gst_rate,
            taxable_amount=taxable,
            cgst_amount=cgst,
            sgst_amount=sgst,
            igst_amount=igst,
            total_amount=total_amount,
            currency=payment.currency or "INR",
            payment_status="PAID",
            payment_provider=payment.provider,
            razorpay_order_id=payment.razorpay_order_id or "",
            razorpay_payment_id=payment.razorpay_payment_id or "",
            payment_reference=payment.razorpay_payment_id or payment.reference_id,
            issued_at=utcnow(),
        )
        try:
            with db.begin_nested():
                db.add(inv)
                db.flush()
            payment.invoice_id = inv.id
            payment.invoice_status = "generated"
            payment.invoice_error = ""
            return inv
        except IntegrityError:
            # Another concurrent worker grabbed this sequence number or already issued for this payment_id
            existing_now = db.query(SaasInvoice).filter(SaasInvoice.payment_id == payment.id).first()
            if existing_now:
                payment.invoice_id = existing_now.id
                payment.invoice_status = "generated"
                payment.invoice_error = ""
                return existing_now
            if attempt == 4:
                raise
    raise RuntimeError("Could not allocate sequential invoice number.")


def _fmt(val: Decimal | float | None) -> str:
    return f"Rs. {Decimal(str(val or 0)):,.2f}"


def render_saas_invoice_pdf(invoice: SaasInvoice) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
        title=f"PharmaWeb Invoice {invoice.invoice_number}",
    )
    styles = getSampleStyleSheet()
    emerald = colors.HexColor("#064E3B")
    accent = colors.HexColor("#059669")
    soft = colors.HexColor("#ECFDF5")
    border = colors.HexColor("#CBD5E1")
    muted = colors.HexColor("#475569")

    h1 = ParagraphStyle("PWSInvTitle", parent=styles["Heading1"], fontSize=18, textColor=emerald, spaceAfter=2)
    h2r = ParagraphStyle("PWSInvTag", parent=styles["Heading2"], fontSize=13, alignment=2, textColor=accent)
    sub = ParagraphStyle("PWSInvSub", parent=styles["Normal"], fontSize=8.5, textColor=muted, leading=12)
    sub_r = ParagraphStyle("PWSInvSubR", parent=sub, alignment=2)
    lbl = ParagraphStyle("PWSInvLbl", parent=styles["Normal"], fontSize=8, textColor=emerald, fontName="Helvetica-Bold")
    small = ParagraphStyle("PWSInvSmall", parent=styles["Normal"], fontSize=7.5, textColor=muted, leading=10)

    is_gst = invoice.tax_mode in {"intra_state", "inter_state"} and bool(invoice.seller_gstin)
    doc_label = "TAX INVOICE" if is_gst else "PAYMENT INVOICE / RECEIPT"
    issued = invoice.issued_at
    if issued and issued.tzinfo is None:
        issued = issued.replace(tzinfo=timezone.utc)
    issued_str = issued.strftime("%d %b %Y, %I:%M %p UTC") if issued else ""

    elements = []
    elements.append(
        Table(
            [
                [Paragraph(f"<b>{invoice.seller_name}</b>", h1), Paragraph(f"<b>{doc_label}</b>", h2r)],
                [
                    Paragraph(
                        (f"{invoice.seller_address}<br/>" if invoice.seller_address else "")
                        + (f"State: {invoice.seller_state}<br/>" if invoice.seller_state else "")
                        + (f"GSTIN: {invoice.seller_gstin}" if invoice.seller_gstin else "Non-GST Receipt (GSTIN not configured)"),
                        sub,
                    ),
                    Paragraph(
                        f"<b>Invoice No:</b> {invoice.invoice_number}<br/>"
                        f"<b>Issued:</b> {issued_str}<br/>"
                        f"<b>Status:</b> {invoice.payment_status}<br/>"
                        f"<b>Payment Ref:</b> {invoice.payment_reference or '-'}",
                        sub_r,
                    ),
                ],
            ],
            colWidths=[105 * mm, 75 * mm],
            style=TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]),
        )
    )
    elements.append(Spacer(1, 6 * mm))

    elements.append(
        Table(
            [
                [Paragraph("BILLED TO (PHARMACY)", lbl), Paragraph("PAYMENT DETAILS", lbl)],
                [
                    Paragraph(
                        f"<b>{invoice.buyer_name}</b><br/>"
                        + (f"{invoice.buyer_address}<br/>" if invoice.buyer_address else "")
                        + f"State: {invoice.buyer_state or '-'}<br/>"
                        + f"Email: {invoice.buyer_email or '-'} | Phone: {invoice.buyer_phone or '-'}"
                        + (f"<br/>GSTIN: {invoice.buyer_gstin}" if invoice.buyer_gstin else ""),
                        sub,
                    ),
                    Paragraph(
                        f"Provider: {invoice.payment_provider.upper()}<br/>"
                        + (f"Order ID: {invoice.razorpay_order_id}<br/>" if invoice.razorpay_order_id else "")
                        + (f"Payment ID: {invoice.razorpay_payment_id}<br/>" if invoice.razorpay_payment_id else "")
                        + f"Currency: {invoice.currency}",
                        sub,
                    ),
                ],
            ],
            colWidths=[105 * mm, 75 * mm],
            style=TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), soft),
                    ("BOX", (0, 0), (-1, -1), 0.5, border),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            ),
        )
    )
    elements.append(Spacer(1, 6 * mm))

    item_rows = [
        ["Description", "Taxable", "GST Rate", "Total"],
        [
            invoice.package_description,
            _fmt(invoice.taxable_amount),
            f"{Decimal(str(invoice.gst_rate)):.0f}%" if is_gst else "N/A",
            _fmt(invoice.total_amount),
        ],
    ]
    elements.append(
        Table(
            item_rows,
            colWidths=[104 * mm, 26 * mm, 22 * mm, 28 * mm],
            style=TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), emerald),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                    ("GRID", (0, 0), (-1, -1), 0.4, border),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            ),
        )
    )
    elements.append(Spacer(1, 5 * mm))

    summary_rows = [["Taxable Amount", _fmt(invoice.taxable_amount)]]
    if invoice.tax_mode == "intra_state" and is_gst:
        summary_rows.append(["CGST", _fmt(invoice.cgst_amount)])
        summary_rows.append(["SGST", _fmt(invoice.sgst_amount)])
    elif invoice.tax_mode == "inter_state" and is_gst:
        summary_rows.append(["IGST", _fmt(invoice.igst_amount)])
    summary_rows.append(["Total Paid", _fmt(invoice.total_amount)])

    elements.append(
        Table(
            summary_rows,
            colWidths=[42 * mm, 34 * mm],
            hAlign="RIGHT",
            style=TableStyle(
                [
                    ("FONTSIZE", (0, 0), (-1, -2), 8.5),
                    ("FONTSIZE", (0, -1), (-1, -1), 10),
                    ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                    ("BACKGROUND", (0, -1), (-1, -1), soft),
                    ("TEXTCOLOR", (0, -1), (-1, -1), emerald),
                    ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                    ("LINEABOVE", (0, -1), (-1, -1), 1, accent),
                    ("GRID", (0, 0), (-1, -1), 0.4, border),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            ),
        )
    )
    elements.append(Spacer(1, 8 * mm))

    footer_note = (
        "This is a computer-generated invoice issued strictly after verified payment confirmation. "
        + (
            "GST breakdown reflects seller configuration; consult a qualified Indian GST professional for tax compliance review."
            if is_gst
            else "Seller GSTIN is not configured; this document serves as a payment receipt rather than a GST tax invoice."
        )
    )
    elements.append(Paragraph(footer_note, small))
    doc.build(elements)
    return buf.getvalue()
