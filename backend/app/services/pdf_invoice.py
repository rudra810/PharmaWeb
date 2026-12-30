import io
from datetime import timezone
from decimal import Decimal

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models import Company, DrugLicence, PharmacyBranch, Sale


def _fmt(val: Decimal | float | None) -> str:
    return f"Rs. {Decimal(str(val or 0)):,.2f}"


def generate_invoice_pdf(
    sale: Sale,
    company: Company,
    branch: PharmacyBranch,
    licences: list[DrugLicence],
) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=f"Invoice {sale.invoice_number}",
    )
    styles = getSampleStyleSheet()
    emerald = colors.HexColor("#064E3B")
    accent = colors.HexColor("#059669")
    light_mint = colors.HexColor("#ECFDF5")
    border_grey = colors.HexColor("#CBD5E1")
    muted = colors.HexColor("#475569")

    title_style = ParagraphStyle(
        "PWTitle", parent=styles["Heading1"], fontSize=18, textColor=emerald, spaceAfter=2
    )
    sub_style = ParagraphStyle(
        "PWSub", parent=styles["Normal"], fontSize=8.5, textColor=muted, leading=12
    )
    label_style = ParagraphStyle(
        "PWLabel", parent=styles["Normal"], fontSize=8, textColor=emerald, fontName="Helvetica-Bold"
    )
    small_style = ParagraphStyle(
        "PWSmall", parent=styles["Normal"], fontSize=7.5, textColor=muted, leading=10
    )

    elements = []

    address_parts = [branch.address_line1, branch.address_line2, branch.city, branch.state, branch.pincode]
    full_addr = ", ".join([p for p in address_parts if p])
    dl_text = " | ".join([f"{l.licence_type}: {l.licence_number}" for l in licences[:2]])

    created_local = sale.created_at
    if created_local and created_local.tzinfo is None:
        created_local = created_local.replace(tzinfo=timezone.utc)
    inv_date = created_local.strftime("%d %b %Y, %I:%M %p UTC") if created_local else ""

    header_data = [
        [
            Paragraph(f"<b>{branch.name or company.name}</b>", title_style),
            Paragraph("<b>TAX INVOICE</b>", ParagraphStyle("InvTag", parent=styles["Heading2"], alignment=2, textColor=accent, fontSize=15)),
        ],
        [
            Paragraph(
                f"{full_addr or 'Address not configured'}<br/>"
                f"Phone: {branch.phone or company.phone or '-'} | Email: {branch.email or company.email or '-'}<br/>"
                f"GSTIN: {branch.gstin or company.gstin or 'Not Provided'}"
                + (f"<br/>{dl_text}" if dl_text else ""),
                sub_style,
            ),
            Paragraph(
                f"<b>Invoice No:</b> {sale.invoice_number}<br/>"
                f"<b>Date:</b> {inv_date}<br/>"
                f"<b>Payment:</b> {sale.payment_method.upper()}<br/>"
                f"<b>Status:</b> {sale.status.replace('_', ' ').upper()}",
                ParagraphStyle("InvMeta", parent=sub_style, alignment=2),
            ),
        ],
    ]
    header_tbl = Table(header_data, colWidths=[115 * mm, 67 * mm])
    header_tbl.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOTTOMPADDING", (0, 0), (-1, 0), 4)]))
    elements.append(header_tbl)
    elements.append(Spacer(1, 5 * mm))

    cust_box = Table(
        [
            [
                Paragraph("BILL TO", label_style),
                Paragraph("TAX DETAILS", label_style),
            ],
            [
                Paragraph(
                    f"<b>{sale.customer_name or 'Walk-in Customer'}</b><br/>"
                    f"Phone: {sale.customer_phone or '-'}<br/>"
                    f"Customer GSTIN: {sale.customer_gstin or '-'}",
                    sub_style,
                ),
                Paragraph(
                    f"Pricing Mode: {sale.pricing_mode.title()} GST<br/>"
                    f"Supply Type: {'Intra-State (CGST + SGST)' if sale.tax_mode == 'intra_state' else 'Inter-State (IGST)'}",
                    sub_style,
                ),
            ],
        ],
        colWidths=[110 * mm, 72 * mm],
    )
    cust_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), light_mint),
                ("BOX", (0, 0), (-1, -1), 0.5, border_grey),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    elements.append(cust_box)
    elements.append(Spacer(1, 5 * mm))

    headers = ["#", "Medicine", "HSN", "Batch / Exp", "Qty", "Rate", "Disc", "GST%", "Taxable", "Total"]
    rows = [headers]
    for idx, item in enumerate(sale.items, start=1):
        exp_str = item.expiry_date.strftime("%m/%Y") if item.expiry_date else "-"
        rows.append(
            [
                str(idx),
                item.medicine_name[:28],
                item.hsn_code or "3004",
                f"{item.batch_number}\n{exp_str}",
                str(item.quantity),
                f"{Decimal(str(item.unit_price)):,.2f}",
                f"{Decimal(str(item.discount_percent)):,.1f}%",
                f"{Decimal(str(item.gst_rate)):,.0f}%",
                f"{Decimal(str(item.taxable_amount)):,.2f}",
                f"{Decimal(str(item.line_total)):,.2f}",
            ]
        )

    items_tbl = Table(
        rows,
        colWidths=[8 * mm, 44 * mm, 14 * mm, 24 * mm, 10 * mm, 16 * mm, 14 * mm, 12 * mm, 19 * mm, 21 * mm],
        repeatRows=1,
    )
    items_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), emerald),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 7.5),
                ("FONTSIZE", (0, 1), (-1, -1), 7.5),
                ("ALIGN", (4, 0), (-1, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.4, border_grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(items_tbl)
    elements.append(Spacer(1, 5 * mm))

    summary_rows = [
        ["Subtotal", _fmt(sale.subtotal)],
        ["Discount", f"- {_fmt(sale.discount_total)}"],
        ["Taxable Value", _fmt(sale.taxable_amount)],
    ]
    if sale.tax_mode == "intra_state":
        summary_rows.append(["CGST", _fmt(sale.cgst_total)])
        summary_rows.append(["SGST", _fmt(sale.sgst_total)])
    else:
        summary_rows.append(["IGST", _fmt(sale.igst_total)])
    summary_rows.append(["Round Off", _fmt(sale.round_off)])
    summary_rows.append(["Grand Total", _fmt(sale.grand_total)])

    summary_tbl = Table(summary_rows, colWidths=[38 * mm, 34 * mm], hAlign="RIGHT")
    summary_tbl.setStyle(
        TableStyle(
            [
                ("FONTSIZE", (0, 0), (-1, -2), 8.5),
                ("FONTSIZE", (0, -1), (-1, -1), 10),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("BACKGROUND", (0, -1), (-1, -1), light_mint),
                ("TEXTCOLOR", (0, -1), (-1, -1), emerald),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("LINEABOVE", (0, -1), (-1, -1), 1, accent),
                ("GRID", (0, 0), (-1, -1), 0.4, border_grey),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(summary_tbl)
    elements.append(Spacer(1, 8 * mm))

    disclaimer = (
        "Generated via PharmaWeb. Invoice format and GST tax rates are configurable and should be "
        "reviewed by a qualified Indian GST professional before relying on them for statutory filings. "
        "Goods once sold will be taken back only with original invoice and subject to pharmacy policy."
    )
    elements.append(Paragraph(disclaimer, small_style))
    if sale.notes:
        elements.append(Spacer(1, 2 * mm))
        elements.append(Paragraph(f"<b>Notes:</b> {sale.notes}", small_style))

    doc.build(elements)
    return buf.getvalue()
