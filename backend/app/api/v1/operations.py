from datetime import date, datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import TenantContext, require_roles, require_tenant_user
from app.core.entitlements import require_entitlement
from app.models import (
    Customer,
    InventoryTransaction,
    Medicine,
    MedicineBatch,
    Purchase,
    PurchaseItem,
    RoleName,
    Sale,
    Supplier,
)
from app.schemas.common import CustomerIn, PurchaseIn, SupplierIn
from app.services.audit import log_audit

router = APIRouter(tags=["Suppliers, Customers, Purchases & Reports"])


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


# --- Suppliers ---
@router.get("/suppliers", dependencies=[Depends(require_entitlement("suppliers"))])
def list_suppliers(
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Supplier)
        .filter(Supplier.company_id == ctx.company_id)
        .order_by(Supplier.name.asc())
        .all()
    )
    return [
        {
            "id": s.id,
            "name": s.name,
            "contact_person": s.contact_person,
            "phone": s.phone,
            "email": s.email,
            "gstin": s.gstin,
            "drug_licence_no": s.drug_licence_no,
            "address": s.address,
            "notes": s.notes,
        }
        for s in rows
    ]


@router.post("/suppliers", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_entitlement("suppliers"))])
def create_supplier(
    payload: SupplierIn,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER, RoleName.PHARMACIST)),
    db: Session = Depends(get_db),
):
    s = Supplier(company_id=ctx.company_id, **payload.model_dump())
    db.add(s)
    db.flush()
    log_audit(db, action="supplier_created", entity_type="supplier", entity_id=s.id, actor=ctx.user, details={"name": s.name})
    db.commit()
    return {"id": s.id, "name": s.name}


@router.put("/suppliers/{supplier_id}", dependencies=[Depends(require_entitlement("suppliers"))])
def update_supplier(
    supplier_id: str,
    payload: SupplierIn,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER, RoleName.PHARMACIST)),
    db: Session = Depends(get_db),
):
    s = db.query(Supplier).filter(Supplier.id == supplier_id, Supplier.company_id == ctx.company_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Supplier not found.")
    for k, v in payload.model_dump().items():
        setattr(s, k, v)
    db.commit()
    return {"id": s.id, "name": s.name}


@router.delete("/suppliers/{supplier_id}", dependencies=[Depends(require_entitlement("suppliers"))])
def delete_supplier(
    supplier_id: str,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER)),
    db: Session = Depends(get_db),
):
    s = db.query(Supplier).filter(Supplier.id == supplier_id, Supplier.company_id == ctx.company_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Supplier not found.")
    db.delete(s)
    db.commit()
    return {"message": "Supplier deleted."}


# --- Customers ---
@router.get("/customers", dependencies=[Depends(require_entitlement("customers"))])
def list_customers(
    search: str = Query(default=""),
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    q = db.query(Customer).filter(Customer.company_id == ctx.company_id)
    if search.strip():
        like = f"%{search.strip()}%"
        q = q.filter((Customer.name.ilike(like)) | (Customer.phone.ilike(like)))
    rows = q.order_by(Customer.name.asc()).all()
    return [
        {
            "id": c.id,
            "name": c.name,
            "phone": c.phone,
            "email": c.email,
            "gstin": c.gstin,
            "address": c.address,
            "state": c.state,
            "notes": c.notes,
        }
        for c in rows
    ]


@router.post("/customers", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_entitlement("customers"))])
def create_customer(
    payload: CustomerIn,
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    c = Customer(company_id=ctx.company_id, **payload.model_dump())
    db.add(c)
    db.flush()
    log_audit(db, action="customer_created", entity_type="customer", entity_id=c.id, actor=ctx.user, details={"name": c.name})
    db.commit()
    return {"id": c.id, "name": c.name}


@router.put("/customers/{customer_id}", dependencies=[Depends(require_entitlement("customers"))])
def update_customer(
    customer_id: str,
    payload: CustomerIn,
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    c = db.query(Customer).filter(Customer.id == customer_id, Customer.company_id == ctx.company_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Customer not found.")
    for k, v in payload.model_dump().items():
        setattr(c, k, v)
    db.commit()
    return {"id": c.id, "name": c.name}


@router.delete("/customers/{customer_id}", dependencies=[Depends(require_entitlement("customers"))])
def delete_customer(
    customer_id: str,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER, RoleName.PHARMACIST)),
    db: Session = Depends(get_db),
):
    c = db.query(Customer).filter(Customer.id == customer_id, Customer.company_id == ctx.company_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Customer not found.")
    db.delete(c)
    db.commit()
    return {"message": "Customer deleted."}


# --- Purchases ---
@router.get("/purchases", dependencies=[Depends(require_entitlement("purchases"))])
def list_purchases(
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Purchase)
        .filter(Purchase.company_id == ctx.company_id, Purchase.branch_id == ctx.branch_id)
        .order_by(Purchase.purchase_date.desc(), Purchase.created_at.desc())
        .all()
    )
    return [
        {
            "id": p.id,
            "supplier_id": p.supplier_id,
            "supplier_name": p.supplier.name if p.supplier else "Direct Purchase",
            "supplier_invoice_no": p.supplier_invoice_no,
            "purchase_date": p.purchase_date.isoformat(),
            "subtotal": float(p.subtotal),
            "gst_total": float(p.gst_total),
            "total_amount": float(p.total_amount),
            "payment_status": p.payment_status,
            "notes": p.notes,
            "items": [
                {
                    "id": it.id,
                    "medicine_name": it.medicine.brand_name if it.medicine else "",
                    "batch_number": it.batch_number,
                    "expiry_date": it.expiry_date.isoformat(),
                    "quantity": it.quantity,
                    "purchase_price": float(it.purchase_price),
                    "selling_price": float(it.selling_price),
                    "gst_rate": float(it.gst_rate),
                    "line_total": float(it.line_total),
                }
                for it in p.items
            ],
        }
        for p in rows
    ]


@router.post("/purchases", status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_entitlement("purchases"))])
def create_purchase(
    payload: PurchaseIn,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER, RoleName.PHARMACIST)),
    db: Session = Depends(get_db),
):
    if payload.supplier_id:
        sup = db.query(Supplier).filter(Supplier.id == payload.supplier_id, Supplier.company_id == ctx.company_id).first()
        if not sup:
            raise HTTPException(status_code=404, detail="Supplier not found.")

    purchase = Purchase(
        company_id=ctx.company_id,
        branch_id=ctx.branch_id,
        supplier_id=payload.supplier_id,
        supplier_invoice_no=payload.supplier_invoice_no.strip(),
        purchase_date=payload.purchase_date,
        payment_status=payload.payment_status,
        notes=payload.notes.strip(),
        created_by_id=ctx.user.id,
    )
    db.add(purchase)
    db.flush()

    subtotal = Decimal("0.00")
    gst_total = Decimal("0.00")

    for req in payload.items:
        med = db.query(Medicine).filter(Medicine.id == req.medicine_id, Medicine.company_id == ctx.company_id).first()
        if not med:
            db.rollback()
            raise HTTPException(status_code=404, detail="Medicine not found.")

        batch = (
            db.query(MedicineBatch)
            .filter(
                MedicineBatch.branch_id == ctx.branch_id,
                MedicineBatch.medicine_id == med.id,
                MedicineBatch.batch_number == req.batch_number.strip(),
            )
            .first()
        )
        if batch:
            batch.available_qty += req.quantity
            batch.purchase_price = req.purchase_price
            batch.selling_price = req.selling_price
            batch.mrp = req.mrp or req.selling_price
            batch.expiry_date = req.expiry_date
        else:
            batch = MedicineBatch(
                company_id=ctx.company_id,
                branch_id=ctx.branch_id,
                medicine_id=med.id,
                batch_number=req.batch_number.strip(),
                expiry_date=req.expiry_date,
                purchase_price=req.purchase_price,
                selling_price=req.selling_price,
                mrp=req.mrp or req.selling_price,
                available_qty=req.quantity,
            )
            db.add(batch)
            db.flush()

        line_sub = _q2(Decimal(str(req.purchase_price)) * req.quantity)
        line_gst = _q2(line_sub * (Decimal(str(req.gst_rate)) / Decimal("100")))
        line_tot = _q2(line_sub + line_gst)
        subtotal += line_sub
        gst_total += line_gst

        db.add(
            PurchaseItem(
                purchase_id=purchase.id,
                medicine_id=med.id,
                batch_id=batch.id,
                batch_number=batch.batch_number,
                expiry_date=req.expiry_date,
                quantity=req.quantity,
                purchase_price=req.purchase_price,
                selling_price=req.selling_price,
                mrp=req.mrp or req.selling_price,
                gst_rate=req.gst_rate,
                gst_amount=line_gst,
                line_total=line_tot,
            )
        )
        db.add(
            InventoryTransaction(
                company_id=ctx.company_id,
                branch_id=ctx.branch_id,
                medicine_id=med.id,
                batch_id=batch.id,
                tx_type="purchase",
                quantity_change=req.quantity,
                balance_after=batch.available_qty,
                reference_type="purchase",
                reference_id=purchase.id,
                notes=f"Purchase inv {purchase.supplier_invoice_no}",
                created_by_id=ctx.user.id,
            )
        )

    purchase.subtotal = _q2(subtotal)
    purchase.gst_total = _q2(gst_total)
    purchase.total_amount = _q2(subtotal + gst_total)
    log_audit(
        db,
        action="purchase_recorded",
        entity_type="purchase",
        entity_id=purchase.id,
        actor=ctx.user,
        details={"total_amount": float(purchase.total_amount)},
    )
    db.commit()
    return {"id": purchase.id, "total_amount": float(purchase.total_amount)}


# --- Reports ---
@router.get("/reports/summary", dependencies=[Depends(require_entitlement("reports"))])
def reports_summary(
    days: int = Query(default=30, ge=1, le=365),
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    since_date = date.today() - timedelta(days=days)
    since_dt = datetime(since_date.year, since_date.month, since_date.day, tzinfo=timezone.utc)

    sales = (
        db.query(Sale)
        .filter(
            Sale.company_id == ctx.company_id,
            Sale.branch_id == ctx.branch_id,
            Sale.status != "cancelled",
            Sale.created_at >= since_dt,
        )
        .all()
    )
    purchases = (
        db.query(Purchase)
        .filter(
            Purchase.company_id == ctx.company_id,
            Purchase.branch_id == ctx.branch_id,
            Purchase.purchase_date >= since_date,
        )
        .all()
    )

    sales_by_day: dict[str, float] = {}
    payment_breakdown: dict[str, float] = {}
    cgst = sgst = igst = taxable = gross_sales = Decimal("0.00")

    for s in sales:
        day_key = s.created_at.strftime("%Y-%m-%d")
        sales_by_day[day_key] = sales_by_day.get(day_key, 0.0) + float(s.grand_total)
        payment_breakdown[s.payment_method] = payment_breakdown.get(s.payment_method, 0.0) + float(s.grand_total)
        cgst += Decimal(str(s.cgst_total))
        sgst += Decimal(str(s.sgst_total))
        igst += Decimal(str(s.igst_total))
        taxable += Decimal(str(s.taxable_amount))
        gross_sales += Decimal(str(s.grand_total))

    purchase_total = sum((Decimal(str(p.total_amount)) for p in purchases), Decimal("0.00"))
    purchase_gst = sum((Decimal(str(p.gst_total)) for p in purchases), Decimal("0.00"))

    today = date.today()
    batches = (
        db.query(MedicineBatch)
        .filter(
            MedicineBatch.company_id == ctx.company_id,
            MedicineBatch.branch_id == ctx.branch_id,
            MedicineBatch.is_archived.is_(False),
        )
        .all()
    )
    stock_value_cost = sum(
        (Decimal(str(b.purchase_price)) * b.available_qty for b in batches if b.expiry_date >= today),
        Decimal("0.00"),
    )
    stock_value_retail = sum(
        (Decimal(str(b.selling_price)) * b.available_qty for b in batches if b.expiry_date >= today),
        Decimal("0.00"),
    )

    return {
        "period_days": days,
        "sales_count": len(sales),
        "gross_sales": float(_q2(gross_sales)),
        "taxable_sales": float(_q2(taxable)),
        "cgst_collected": float(_q2(cgst)),
        "sgst_collected": float(_q2(sgst)),
        "igst_collected": float(_q2(igst)),
        "purchase_count": len(purchases),
        "purchase_total": float(_q2(purchase_total)),
        "purchase_gst": float(_q2(purchase_gst)),
        "stock_value_cost": float(_q2(stock_value_cost)),
        "stock_value_retail": float(_q2(stock_value_retail)),
        "payment_breakdown": [{"method": k, "amount": round(v, 2)} for k, v in payment_breakdown.items()],
        "daily_sales": [{"date": k, "sales": round(v, 2)} for k, v in sorted(sales_by_day.items())],
    }
