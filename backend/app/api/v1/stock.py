from datetime import date, timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import TenantContext, require_tenant_user
from app.core.entitlements import require_entitlement
from app.models import InventoryTransaction, Medicine, MedicineBatch
from app.schemas.common import SimpleStockCreateIn, SimpleStockUpdateIn
from app.services.audit import log_audit

router = APIRouter(
    prefix="/stock",
    tags=["Stock Management (Basic & Pro)"],
    dependencies=[Depends(require_entitlement("stock_management"))],
)


def _serialize_stock_item(batch: MedicineBatch) -> dict:
    med = batch.medicine
    today = date.today()
    days_left = (batch.expiry_date - today).days
    if days_left < 0:
        expiry_status = "expired"
    elif days_left <= 90:
        expiry_status = "near_expiry"
    else:
        expiry_status = "good"

    return {
        "id": batch.id,
        "medicine_id": med.id,
        "medicine_name": med.brand_name,
        "generic_name": med.generic_name,
        "composition": med.composition,
        "manufacturer": med.manufacturer,
        "batch_number": batch.batch_number,
        "manufacturing_date": batch.manufacturing_date.isoformat() if batch.manufacturing_date else None,
        "expiry_date": batch.expiry_date.isoformat(),
        "days_to_expiry": days_left,
        "expiry_status": expiry_status,
        "quantity": batch.available_qty,
        "min_stock_threshold": batch.min_stock_threshold,
        "low_stock": batch.available_qty <= batch.min_stock_threshold,
        "mrp": float(batch.mrp),
        "purchase_price": float(batch.purchase_price),
        "supplier_name": batch.supplier_name,
        "supplier_contact": batch.supplier_contact,
        "updated_at": batch.updated_at.isoformat(),
    }


@router.get("")
def list_stock(
    search: str = Query(default=""),
    filter_type: str = Query(default="all"),  # all | low_stock | near_expiry | expired
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    q = (
        db.query(MedicineBatch)
        .join(Medicine, MedicineBatch.medicine_id == Medicine.id)
        .filter(
            MedicineBatch.company_id == ctx.company_id,
            MedicineBatch.branch_id == ctx.branch_id,
            MedicineBatch.is_archived.is_(False),
            Medicine.is_archived.is_(False),
        )
    )
    if search.strip():
        like = f"%{search.strip()}%"
        q = q.filter(
            or_(
                Medicine.brand_name.ilike(like),
                Medicine.generic_name.ilike(like),
                Medicine.composition.ilike(like),
                Medicine.manufacturer.ilike(like),
                MedicineBatch.batch_number.ilike(like),
                MedicineBatch.supplier_name.ilike(like),
            )
        )

    today = date.today()
    if filter_type == "expired":
        q = q.filter(MedicineBatch.expiry_date < today)
    elif filter_type == "near_expiry":
        q = q.filter(
            MedicineBatch.expiry_date >= today,
            MedicineBatch.expiry_date <= today + timedelta(days=90),
        )
    elif filter_type == "low_stock":
        q = q.filter(MedicineBatch.available_qty <= MedicineBatch.min_stock_threshold)

    batches = q.order_by(MedicineBatch.expiry_date.asc(), Medicine.brand_name.asc()).all()
    all_batches = (
        db.query(MedicineBatch)
        .filter(
            MedicineBatch.company_id == ctx.company_id,
            MedicineBatch.branch_id == ctx.branch_id,
            MedicineBatch.is_archived.is_(False),
        )
        .all()
    )
    return {
        "summary": {
            "total_entries": len(all_batches),
            "total_units": sum(b.available_qty for b in all_batches if b.expiry_date >= today),
            "low_stock_count": sum(1 for b in all_batches if b.available_qty <= b.min_stock_threshold),
            "near_expiry_count": sum(
                1 for b in all_batches if today <= b.expiry_date <= today + timedelta(days=90) and b.available_qty > 0
            ),
            "expired_count": sum(1 for b in all_batches if b.expiry_date < today and b.available_qty > 0),
        },
        "items": [_serialize_stock_item(b) for b in batches],
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def add_stock_entry(
    payload: SimpleStockCreateIn,
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    brand_name = payload.medicine_name.strip()
    med = (
        db.query(Medicine)
        .filter(
            Medicine.company_id == ctx.company_id,
            Medicine.brand_name == brand_name,
            Medicine.is_archived.is_(False),
        )
        .first()
    )
    if not med:
        med = Medicine(
            company_id=ctx.company_id,
            brand_name=brand_name,
            generic_name=payload.generic_name.strip(),
            composition=payload.composition.strip(),
            manufacturer=payload.manufacturer.strip(),
            show_on_public_site=True,
        )
        db.add(med)
        db.flush()
    else:
        if payload.generic_name.strip():
            med.generic_name = payload.generic_name.strip()
        if payload.composition.strip():
            med.composition = payload.composition.strip()
        if payload.manufacturer.strip():
            med.manufacturer = payload.manufacturer.strip()

    batch_no = payload.batch_number.strip()
    batch = (
        db.query(MedicineBatch)
        .filter(
            MedicineBatch.company_id == ctx.company_id,
            MedicineBatch.branch_id == ctx.branch_id,
            MedicineBatch.medicine_id == med.id,
            MedicineBatch.batch_number == batch_no,
        )
        .first()
    )
    if batch:
        delta = payload.quantity
        batch.available_qty += delta
        if payload.manufacturing_date is not None:
            batch.manufacturing_date = payload.manufacturing_date
        batch.expiry_date = payload.expiry_date
        batch.mrp = payload.mrp
        batch.selling_price = payload.mrp
        batch.purchase_price = payload.purchase_price
        batch.min_stock_threshold = payload.min_stock_threshold
        batch.supplier_name = payload.supplier_name.strip()
        batch.supplier_contact = payload.supplier_contact.strip()
        batch.is_archived = False
        tx_type = "stock_add"
    else:
        delta = payload.quantity
        batch = MedicineBatch(
            company_id=ctx.company_id,
            branch_id=ctx.branch_id,
            medicine_id=med.id,
            batch_number=batch_no,
            manufacturing_date=payload.manufacturing_date,
            expiry_date=payload.expiry_date,
            purchase_price=payload.purchase_price,
            selling_price=payload.mrp,
            mrp=payload.mrp,
            available_qty=payload.quantity,
            min_stock_threshold=payload.min_stock_threshold,
            supplier_name=payload.supplier_name.strip(),
            supplier_contact=payload.supplier_contact.strip(),
        )
        db.add(batch)
        db.flush()
        tx_type = "opening_stock"

    db.add(
        InventoryTransaction(
            company_id=ctx.company_id,
            branch_id=ctx.branch_id,
            medicine_id=med.id,
            batch_id=batch.id,
            tx_type=tx_type,
            quantity_change=delta,
            balance_after=batch.available_qty,
            reference_type="simple_stock",
            reference_id=batch.id,
            notes=f"Added stock ({batch.batch_number})" + (f" from {batch.supplier_name}" if batch.supplier_name else ""),
            created_by_id=ctx.user.id,
        )
    )
    log_audit(
        db,
        action="stock_entry_saved",
        entity_type="batch",
        entity_id=batch.id,
        actor=ctx.user,
        details={"medicine": med.brand_name, "batch_number": batch.batch_number, "quantity_added": delta},
    )
    db.commit()
    db.refresh(batch)
    return _serialize_stock_item(batch)


@router.put("/{batch_id}")
def update_stock_entry(
    batch_id: str,
    payload: SimpleStockUpdateIn,
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    batch = (
        db.query(MedicineBatch)
        .filter(
            MedicineBatch.id == batch_id,
            MedicineBatch.company_id == ctx.company_id,
            MedicineBatch.branch_id == ctx.branch_id,
            MedicineBatch.is_archived.is_(False),
        )
        .first()
    )
    if not batch:
        raise HTTPException(status_code=404, detail="Stock entry not found.")

    med = batch.medicine
    if payload.medicine_name is not None:
        med.brand_name = payload.medicine_name.strip()
    if payload.generic_name is not None:
        med.generic_name = payload.generic_name.strip()
    if payload.composition is not None:
        med.composition = payload.composition.strip()
    if payload.manufacturer is not None:
        med.manufacturer = payload.manufacturer.strip()

    old_qty = batch.available_qty
    if payload.batch_number is not None:
        batch.batch_number = payload.batch_number.strip()
    if payload.manufacturing_date is not None:
        batch.manufacturing_date = payload.manufacturing_date
    if payload.expiry_date is not None:
        batch.expiry_date = payload.expiry_date
    if payload.mrp is not None:
        batch.mrp = Decimal(str(payload.mrp))
        if batch.selling_price == 0:
            batch.selling_price = batch.mrp
    if payload.purchase_price is not None:
        batch.purchase_price = Decimal(str(payload.purchase_price))
    if payload.min_stock_threshold is not None:
        batch.min_stock_threshold = payload.min_stock_threshold
    if payload.supplier_name is not None:
        batch.supplier_name = payload.supplier_name.strip()
    if payload.supplier_contact is not None:
        batch.supplier_contact = payload.supplier_contact.strip()
    if payload.quantity is not None:
        batch.available_qty = payload.quantity

    delta = batch.available_qty - old_qty
    db.add(
        InventoryTransaction(
            company_id=ctx.company_id,
            branch_id=ctx.branch_id,
            medicine_id=med.id,
            batch_id=batch.id,
            tx_type="stock_update",
            quantity_change=delta,
            balance_after=batch.available_qty,
            reference_type="simple_stock",
            reference_id=batch.id,
            notes=payload.reason or "Updated via Stock Management",
            created_by_id=ctx.user.id,
        )
    )
    log_audit(
        db,
        action="stock_entry_updated",
        entity_type="batch",
        entity_id=batch.id,
        actor=ctx.user,
        details={"medicine": med.brand_name, "qty_before": old_qty, "qty_after": batch.available_qty},
    )
    db.commit()
    db.refresh(batch)
    return _serialize_stock_item(batch)


@router.get("/history")
def stock_history(
    batch_id: str = Query(default=""),
    limit: int = Query(default=100, ge=1, le=300),
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    q = db.query(InventoryTransaction).filter(
        InventoryTransaction.company_id == ctx.company_id,
        InventoryTransaction.branch_id == ctx.branch_id,
    )
    if batch_id:
        q = q.filter(InventoryTransaction.batch_id == batch_id)
    txs = q.order_by(InventoryTransaction.created_at.desc()).limit(limit).all()

    med_map = {m.id: m.brand_name for m in db.query(Medicine).filter(Medicine.company_id == ctx.company_id).all()}
    batch_map = {b.id: b.batch_number for b in db.query(MedicineBatch).filter(MedicineBatch.branch_id == ctx.branch_id).all()}

    return [
        {
            "id": t.id,
            "medicine_name": med_map.get(t.medicine_id, ""),
            "batch_number": batch_map.get(t.batch_id, ""),
            "tx_type": t.tx_type,
            "quantity_change": t.quantity_change,
            "balance_after": t.balance_after,
            "notes": t.notes,
            "created_at": t.created_at.isoformat(),
        }
        for t in txs
    ]
