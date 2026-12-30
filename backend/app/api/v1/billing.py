from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import TenantContext, require_roles, require_tenant_user
from app.core.entitlements import require_entitlement
from app.core.security import utcnow
from app.models import (
    Company,
    Customer,
    DrugLicence,
    InventoryTransaction,
    Medicine,
    MedicineBatch,
    PharmacyBranch,
    RoleName,
    Sale,
    SaleItem,
    SalesReturn,
    SalesReturnItem,
)
from app.schemas.common import SaleCancelIn, SaleCreateIn, SaleReturnIn
from app.services.audit import log_audit
from app.services.pdf_invoice import generate_invoice_pdf

router = APIRouter(
    prefix="/billing",
    tags=["GST Billing & POS"],
    dependencies=[Depends(require_entitlement("pos_billing"))],
)


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calculate_line_gst(
    qty: int,
    unit_price: Decimal,
    discount_percent: Decimal,
    gst_rate: Decimal,
    pricing_mode: str,
    tax_mode: str,
) -> dict:
    gross = _q2(unit_price * qty)
    discount_amount = _q2(gross * (discount_percent / Decimal("100")))
    after_discount = _q2(gross - discount_amount)

    divisor = Decimal("1") + (gst_rate / Decimal("100"))
    if pricing_mode == "inclusive":
        taxable = _q2(after_discount / divisor) if gst_rate > 0 else after_discount
        gst_amount = _q2(after_discount - taxable)
        line_total = after_discount
    else:
        taxable = after_discount
        gst_amount = _q2(taxable * (gst_rate / Decimal("100")))
        line_total = _q2(taxable + gst_amount)

    if tax_mode == "inter_state":
        cgst = Decimal("0.00")
        sgst = Decimal("0.00")
        igst = gst_amount
    else:
        cgst = _q2(gst_amount / Decimal("2"))
        sgst = _q2(gst_amount - cgst)
        igst = Decimal("0.00")

    return {
        "gross": gross,
        "discount_amount": discount_amount,
        "taxable_amount": taxable,
        "cgst_amount": cgst,
        "sgst_amount": sgst,
        "igst_amount": igst,
        "line_total": line_total,
    }


def _serialize_sale(s: Sale) -> dict:
    return {
        "id": s.id,
        "invoice_number": s.invoice_number,
        "customer_id": s.customer_id,
        "customer_name": s.customer_name,
        "customer_phone": s.customer_phone,
        "customer_gstin": s.customer_gstin,
        "tax_mode": s.tax_mode,
        "pricing_mode": s.pricing_mode,
        "payment_method": s.payment_method,
        "subtotal": float(s.subtotal),
        "discount_total": float(s.discount_total),
        "taxable_amount": float(s.taxable_amount),
        "cgst_total": float(s.cgst_total),
        "sgst_total": float(s.sgst_total),
        "igst_total": float(s.igst_total),
        "round_off": float(s.round_off),
        "grand_total": float(s.grand_total),
        "status": s.status,
        "cancelled_reason": s.cancelled_reason,
        "notes": s.notes,
        "created_at": s.created_at.isoformat(),
        "items": [
            {
                "id": it.id,
                "medicine_id": it.medicine_id,
                "batch_id": it.batch_id,
                "medicine_name": it.medicine_name,
                "hsn_code": it.hsn_code,
                "batch_number": it.batch_number,
                "expiry_date": it.expiry_date.isoformat(),
                "quantity": it.quantity,
                "returned_qty": it.returned_qty,
                "unit_price": float(it.unit_price),
                "discount_percent": float(it.discount_percent),
                "discount_amount": float(it.discount_amount),
                "gst_rate": float(it.gst_rate),
                "taxable_amount": float(it.taxable_amount),
                "cgst_amount": float(it.cgst_amount),
                "sgst_amount": float(it.sgst_amount),
                "igst_amount": float(it.igst_amount),
                "line_total": float(it.line_total),
            }
            for it in s.items
        ],
    }


@router.get("/pos/search")
def pos_search_medicines(
    q: str = Query(default=""),
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    """Search medicines with available non-expired batches sorted FEFO (first-expiry-first-out)."""
    today = date.today()
    query = db.query(Medicine).filter(
        Medicine.company_id == ctx.company_id,
        Medicine.is_archived.is_(False),
    )
    if q.strip():
        like = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Medicine.brand_name.ilike(like),
                Medicine.generic_name.ilike(like),
                Medicine.barcode == q.strip(),
                Medicine.composition.ilike(like),
            )
        )
    meds = query.order_by(Medicine.brand_name.asc()).limit(25).all()
    result = []
    for m in meds:
        batches = (
            db.query(MedicineBatch)
            .filter(
                MedicineBatch.company_id == ctx.company_id,
                MedicineBatch.branch_id == ctx.branch_id,
                MedicineBatch.medicine_id == m.id,
                MedicineBatch.is_archived.is_(False),
                MedicineBatch.expiry_date >= today,
                MedicineBatch.available_qty > 0,
            )
            .order_by(MedicineBatch.expiry_date.asc(), MedicineBatch.created_at.asc())
            .all()
        )
        result.append(
            {
                "id": m.id,
                "brand_name": m.brand_name,
                "generic_name": m.generic_name,
                "strength": m.strength,
                "dosage_form": m.dosage_form,
                "hsn_code": m.hsn_code,
                "gst_rate": float(m.gst_rate),
                "barcode": m.barcode,
                "available_qty": sum(b.available_qty for b in batches),
                "batches": [
                    {
                        "id": b.id,
                        "batch_number": b.batch_number,
                        "expiry_date": b.expiry_date.isoformat(),
                        "selling_price": float(b.selling_price),
                        "mrp": float(b.mrp),
                        "available_qty": b.available_qty,
                    }
                    for b in batches
                ],
            }
        )
    return result


@router.post("/sales", status_code=status.HTTP_201_CREATED)
def create_sale(
    payload: SaleCreateIn,
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    if payload.tax_mode not in {"intra_state", "inter_state"}:
        raise HTTPException(status_code=400, detail="tax_mode must be intra_state or inter_state.")
    if payload.pricing_mode not in {"inclusive", "exclusive"}:
        raise HTTPException(status_code=400, detail="pricing_mode must be inclusive or exclusive.")

    # Duplicate submission protection
    if payload.idempotency_key:
        existing_sale = (
            db.query(Sale)
            .filter(
                Sale.company_id == ctx.company_id,
                Sale.idempotency_key == payload.idempotency_key,
            )
            .first()
        )
        if existing_sale:
            return _serialize_sale(existing_sale)

    today = date.today()
    branch = (
        db.query(PharmacyBranch)
        .filter(PharmacyBranch.id == ctx.branch_id, PharmacyBranch.company_id == ctx.company_id)
        .with_for_update()
        .first()
    )
    if not branch:
        raise HTTPException(status_code=404, detail="Pharmacy branch not found.")

    if payload.customer_id:
        cust = (
            db.query(Customer)
            .filter(Customer.id == payload.customer_id, Customer.company_id == ctx.company_id)
            .first()
        )
        if not cust:
            raise HTTPException(status_code=404, detail="Customer not found.")
        customer_name = payload.customer_name or cust.name
        customer_phone = payload.customer_phone or cust.phone
        customer_gstin = payload.customer_gstin or cust.gstin
    else:
        customer_name = payload.customer_name.strip() or "Walk-in Customer"
        customer_phone = payload.customer_phone.strip()
        customer_gstin = payload.customer_gstin.strip()

    try:
        seq = branch.next_invoice_seq
        branch.next_invoice_seq = seq + 1
        invoice_number = f"{branch.invoice_prefix or 'INV'}-{date.today().year}-{seq:05d}"

        sale = Sale(
            company_id=ctx.company_id,
            branch_id=branch.id,
            customer_id=payload.customer_id,
            customer_name=customer_name,
            customer_phone=customer_phone,
            customer_gstin=customer_gstin,
            invoice_number=invoice_number,
            idempotency_key=payload.idempotency_key,
            tax_mode=payload.tax_mode,
            pricing_mode=payload.pricing_mode,
            payment_method=payload.payment_method,
            notes=payload.notes.strip(),
            status="completed",
            created_by_id=ctx.user.id,
        )
        db.add(sale)
        db.flush()

        subtotal = Decimal("0.00")
        discount_total = Decimal("0.00")
        taxable_total = Decimal("0.00")
        cgst_total = Decimal("0.00")
        sgst_total = Decimal("0.00")
        igst_total = Decimal("0.00")
        raw_total = Decimal("0.00")

        for req_item in payload.items:
            med = (
                db.query(Medicine)
                .filter(Medicine.id == req_item.medicine_id, Medicine.company_id == ctx.company_id)
                .first()
            )
            if not med:
                raise HTTPException(status_code=404, detail="One or more medicines were not found.")

            allocations: list[tuple[MedicineBatch, int]] = []
            if req_item.batch_id:
                batch = (
                    db.query(MedicineBatch)
                    .filter(
                        MedicineBatch.id == req_item.batch_id,
                        MedicineBatch.company_id == ctx.company_id,
                        MedicineBatch.branch_id == branch.id,
                        MedicineBatch.medicine_id == med.id,
                    )
                    .with_for_update()
                    .first()
                )
                if not batch:
                    raise HTTPException(status_code=404, detail=f"Batch not found for {med.brand_name}.")
                if batch.expiry_date < today:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Batch {batch.batch_number} of {med.brand_name} is expired and cannot be sold.",
                    )
                if batch.available_qty < req_item.quantity:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Insufficient stock in batch {batch.batch_number} for {med.brand_name} (available: {batch.available_qty}).",
                    )
                allocations.append((batch, req_item.quantity))
            else:
                # FEFO allocation across non-expired available batches
                candidate_batches = (
                    db.query(MedicineBatch)
                    .filter(
                        MedicineBatch.company_id == ctx.company_id,
                        MedicineBatch.branch_id == branch.id,
                        MedicineBatch.medicine_id == med.id,
                        MedicineBatch.is_archived.is_(False),
                        MedicineBatch.expiry_date >= today,
                        MedicineBatch.available_qty > 0,
                    )
                    .order_by(MedicineBatch.expiry_date.asc(), MedicineBatch.created_at.asc())
                    .with_for_update()
                    .all()
                )
                remaining = req_item.quantity
                for b in candidate_batches:
                    if remaining <= 0:
                        break
                    take = min(b.available_qty, remaining)
                    allocations.append((b, take))
                    remaining -= take
                if remaining > 0:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Insufficient non-expired stock for {med.brand_name}. Short by {remaining} unit(s).",
                    )

            for batch, take_qty in allocations:
                unit_price = (
                    Decimal(str(req_item.unit_price))
                    if req_item.unit_price is not None
                    else Decimal(str(batch.selling_price))
                )
                calc = calculate_line_gst(
                    qty=take_qty,
                    unit_price=unit_price,
                    discount_percent=Decimal(str(req_item.discount_percent)),
                    gst_rate=Decimal(str(med.gst_rate)),
                    pricing_mode=payload.pricing_mode,
                    tax_mode=payload.tax_mode,
                )

                batch.available_qty -= take_qty
                db.add(
                    InventoryTransaction(
                        company_id=ctx.company_id,
                        branch_id=branch.id,
                        medicine_id=med.id,
                        batch_id=batch.id,
                        tx_type="sale",
                        quantity_change=-take_qty,
                        balance_after=batch.available_qty,
                        reference_type="sale",
                        reference_id=sale.id,
                        notes=f"Invoice {invoice_number}",
                        created_by_id=ctx.user.id,
                    )
                )

                db.add(
                    SaleItem(
                        sale_id=sale.id,
                        medicine_id=med.id,
                        batch_id=batch.id,
                        medicine_name=med.brand_name,
                        hsn_code=med.hsn_code or "3004",
                        batch_number=batch.batch_number,
                        expiry_date=batch.expiry_date,
                        quantity=take_qty,
                        unit_price=unit_price,
                        discount_percent=Decimal(str(req_item.discount_percent)),
                        discount_amount=calc["discount_amount"],
                        gst_rate=Decimal(str(med.gst_rate)),
                        taxable_amount=calc["taxable_amount"],
                        cgst_amount=calc["cgst_amount"],
                        sgst_amount=calc["sgst_amount"],
                        igst_amount=calc["igst_amount"],
                        line_total=calc["line_total"],
                    )
                )

                subtotal += calc["gross"]
                discount_total += calc["discount_amount"]
                taxable_total += calc["taxable_amount"]
                cgst_total += calc["cgst_amount"]
                sgst_total += calc["sgst_amount"]
                igst_total += calc["igst_amount"]
                raw_total += calc["line_total"]

        rounded_grand = raw_total.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        sale.subtotal = _q2(subtotal)
        sale.discount_total = _q2(discount_total)
        sale.taxable_amount = _q2(taxable_total)
        sale.cgst_total = _q2(cgst_total)
        sale.sgst_total = _q2(sgst_total)
        sale.igst_total = _q2(igst_total)
        sale.round_off = _q2(rounded_grand - raw_total)
        sale.grand_total = _q2(rounded_grand)

        log_audit(
            db,
            action="sale_completed",
            entity_type="sale",
            entity_id=sale.id,
            actor=ctx.user,
            details={"invoice_number": invoice_number, "grand_total": float(sale.grand_total)},
        )
        db.commit()
        db.refresh(sale)
        return _serialize_sale(sale)
    except HTTPException:
        db.rollback()
        raise
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to complete sale: {exc}")


@router.get("/sales")
def list_sales(
    search: str = Query(default=""),
    status_filter: str = Query(default=""),
    limit: int = 100,
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    q = db.query(Sale).filter(Sale.company_id == ctx.company_id, Sale.branch_id == ctx.branch_id)
    if status_filter:
        q = q.filter(Sale.status == status_filter)
    if search.strip():
        like = f"%{search.strip()}%"
        q = q.filter(
            or_(
                Sale.invoice_number.ilike(like),
                Sale.customer_name.ilike(like),
                Sale.customer_phone.ilike(like),
            )
        )
    sales = q.order_by(Sale.created_at.desc()).limit(min(limit, 300)).all()
    return [_serialize_sale(s) for s in sales]


@router.get("/sales/{sale_id}")
def get_sale(
    sale_id: str,
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    sale = (
        db.query(Sale)
        .filter(Sale.id == sale_id, Sale.company_id == ctx.company_id)
        .first()
    )
    if not sale:
        raise HTTPException(status_code=404, detail="Invoice not found.")
    return _serialize_sale(sale)


@router.get("/sales/{sale_id}/pdf")
def download_invoice_pdf(
    sale_id: str,
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    sale = (
        db.query(Sale)
        .filter(Sale.id == sale_id, Sale.company_id == ctx.company_id)
        .first()
    )
    if not sale:
        raise HTTPException(status_code=404, detail="Invoice not found.")
    company = db.get(Company, ctx.company_id)
    branch = db.get(PharmacyBranch, sale.branch_id)
    licences = db.query(DrugLicence).filter(DrugLicence.branch_id == branch.id).all()
    pdf_bytes = generate_invoice_pdf(sale, company, branch, licences)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{sale.invoice_number}.pdf"'},
    )


@router.post("/sales/{sale_id}/cancel")
def cancel_sale(
    sale_id: str,
    payload: SaleCancelIn,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER, RoleName.PHARMACIST)),
    db: Session = Depends(get_db),
):
    sale = (
        db.query(Sale)
        .filter(Sale.id == sale_id, Sale.company_id == ctx.company_id)
        .first()
    )
    if not sale:
        raise HTTPException(status_code=404, detail="Invoice not found.")
    if sale.status == "cancelled":
        raise HTTPException(status_code=400, detail="Invoice is already cancelled.")

    for it in sale.items:
        qty_to_restore = it.quantity - it.returned_qty
        if qty_to_restore > 0:
            batch = db.get(MedicineBatch, it.batch_id)
            if batch:
                batch.available_qty += qty_to_restore
                db.add(
                    InventoryTransaction(
                        company_id=ctx.company_id,
                        branch_id=sale.branch_id,
                        medicine_id=it.medicine_id,
                        batch_id=batch.id,
                        tx_type="cancel_restore",
                        quantity_change=qty_to_restore,
                        balance_after=batch.available_qty,
                        reference_type="sale_cancel",
                        reference_id=sale.id,
                        notes=f"Invoice {sale.invoice_number} cancelled: {payload.reason}",
                        created_by_id=ctx.user.id,
                    )
                )

    sale.status = "cancelled"
    sale.cancelled_reason = payload.reason.strip()
    sale.cancelled_at = utcnow()
    log_audit(
        db,
        action="sale_cancelled",
        entity_type="sale",
        entity_id=sale.id,
        actor=ctx.user,
        details={"invoice_number": sale.invoice_number, "reason": payload.reason},
    )
    db.commit()
    db.refresh(sale)
    return _serialize_sale(sale)


@router.post("/sales/{sale_id}/returns", status_code=status.HTTP_201_CREATED)
def create_sales_return(
    sale_id: str,
    payload: SaleReturnIn,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER, RoleName.PHARMACIST)),
    db: Session = Depends(get_db),
):
    sale = (
        db.query(Sale)
        .filter(Sale.id == sale_id, Sale.company_id == ctx.company_id)
        .first()
    )
    if not sale:
        raise HTTPException(status_code=404, detail="Invoice not found.")
    if sale.status == "cancelled":
        raise HTTPException(status_code=400, detail="Cannot return items from a cancelled invoice.")

    item_map = {it.id: it for it in sale.items}
    ret_count = db.query(SalesReturn).filter(SalesReturn.company_id == ctx.company_id).count() + 1
    sr = SalesReturn(
        company_id=ctx.company_id,
        branch_id=sale.branch_id,
        sale_id=sale.id,
        return_number=f"SR-{date.today().year}-{ret_count:04d}",
        reason=payload.reason.strip(),
        created_by_id=ctx.user.id,
    )
    db.add(sr)
    db.flush()

    total_refund = Decimal("0.00")
    for req in payload.items:
        si = item_map.get(req.sale_item_id)
        if not si:
            db.rollback()
            raise HTTPException(status_code=404, detail="Sale item not found on this invoice.")
        returnable = si.quantity - si.returned_qty
        if req.quantity > returnable:
            db.rollback()
            raise HTTPException(
                status_code=400,
                detail=f"Cannot return {req.quantity} of {si.medicine_name}. Maximum returnable: {returnable}.",
            )
        per_unit = Decimal(str(si.line_total)) / Decimal(si.quantity)
        refund = _q2(per_unit * req.quantity)
        si.returned_qty += req.quantity
        total_refund += refund

        batch = db.get(MedicineBatch, si.batch_id)
        if batch:
            batch.available_qty += req.quantity
            db.add(
                InventoryTransaction(
                    company_id=ctx.company_id,
                    branch_id=sale.branch_id,
                    medicine_id=si.medicine_id,
                    batch_id=batch.id,
                    tx_type="sale_return",
                    quantity_change=req.quantity,
                    balance_after=batch.available_qty,
                    reference_type="sales_return",
                    reference_id=sr.id,
                    notes=f"Return {sr.return_number} for {sale.invoice_number}",
                    created_by_id=ctx.user.id,
                )
            )
        db.add(
            SalesReturnItem(
                sales_return_id=sr.id,
                sale_item_id=si.id,
                batch_id=si.batch_id,
                quantity=req.quantity,
                refund_amount=refund,
            )
        )

    sr.refund_amount = _q2(total_refund)
    all_returned = all(it.returned_qty >= it.quantity for it in sale.items)
    sale.status = "returned" if all_returned else "partially_returned"

    log_audit(
        db,
        action="sale_returned",
        entity_type="sales_return",
        entity_id=sr.id,
        actor=ctx.user,
        details={"invoice_number": sale.invoice_number, "refund_amount": float(sr.refund_amount)},
    )
    db.commit()
    return {
        "id": sr.id,
        "return_number": sr.return_number,
        "refund_amount": float(sr.refund_amount),
        "sale_status": sale.status,
    }
