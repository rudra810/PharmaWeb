import csv
import io
from datetime import date, timedelta
from decimal import Decimal

import openpyxl
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import TenantContext, require_roles, require_tenant_user
from app.core.entitlements import require_entitlement
from app.models import (
    InventoryTransaction,
    Medicine,
    MedicineBatch,
    RoleName,
)
from app.schemas.common import BatchAdjustIn, BatchIn, MedicineIn
from app.services.audit import log_audit

router = APIRouter(
    prefix="/inventory",
    tags=["Inventory & Batches"],
    dependencies=[Depends(require_entitlement("inventory_erp"))],
)


def _serialize_medicine(m: Medicine, branch_id: str) -> dict:
    today = date.today()
    branch_batches = [b for b in m.batches if b.branch_id == branch_id and not b.is_archived]
    usable_qty = sum(b.available_qty for b in branch_batches if b.expiry_date >= today)
    total_qty = sum(b.available_qty for b in branch_batches)
    expired_qty = sum(b.available_qty for b in branch_batches if b.expiry_date < today)
    min_thresh = min((b.min_stock_threshold for b in branch_batches), default=10)
    next_exp = min((b.expiry_date for b in branch_batches if b.expiry_date >= today and b.available_qty > 0), default=None)
    return {
        "id": m.id,
        "brand_name": m.brand_name,
        "generic_name": m.generic_name,
        "composition": m.composition,
        "manufacturer": m.manufacturer,
        "strength": m.strength,
        "dosage_form": m.dosage_form,
        "pack_size": m.pack_size,
        "hsn_code": m.hsn_code,
        "gst_rate": float(m.gst_rate),
        "barcode": m.barcode,
        "category": m.category,
        "schedule_tag": m.schedule_tag,
        "description": m.description,
        "show_on_public_site": m.show_on_public_site,
        "is_archived": m.is_archived,
        "usable_qty": usable_qty,
        "total_qty": total_qty,
        "expired_qty": expired_qty,
        "batch_count": len(branch_batches),
        "low_stock": usable_qty <= min_thresh,
        "next_expiry": next_exp.isoformat() if next_exp else None,
        "updated_at": m.updated_at.isoformat(),
    }


def _serialize_batch(b: MedicineBatch) -> dict:
    today = date.today()
    days_to_expiry = (b.expiry_date - today).days
    if days_to_expiry < 0:
        expiry_status = "expired"
    elif days_to_expiry <= 90:
        expiry_status = "near_expiry"
    else:
        expiry_status = "good"
    return {
        "id": b.id,
        "medicine_id": b.medicine_id,
        "medicine_name": b.medicine.brand_name if b.medicine else "",
        "generic_name": b.medicine.generic_name if b.medicine else "",
        "hsn_code": b.medicine.hsn_code if b.medicine else "3004",
        "gst_rate": float(b.medicine.gst_rate) if b.medicine else 12.0,
        "batch_number": b.batch_number,
        "manufacturing_date": b.manufacturing_date.isoformat() if b.manufacturing_date else None,
        "expiry_date": b.expiry_date.isoformat(),
        "days_to_expiry": days_to_expiry,
        "expiry_status": expiry_status,
        "purchase_price": float(b.purchase_price),
        "selling_price": float(b.selling_price),
        "mrp": float(b.mrp),
        "available_qty": b.available_qty,
        "min_stock_threshold": b.min_stock_threshold,
        "low_stock": b.available_qty <= b.min_stock_threshold,
        "rack_location": b.rack_location,
        "is_archived": b.is_archived,
    }


@router.get("/medicines")
def list_medicines(
    search: str = Query(default=""),
    category: str = Query(default=""),
    include_archived: bool = False,
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    q = db.query(Medicine).filter(Medicine.company_id == ctx.company_id)
    if not include_archived:
        q = q.filter(Medicine.is_archived.is_(False))
    if category:
        q = q.filter(Medicine.category == category)
    if search.strip():
        like = f"%{search.strip()}%"
        q = q.filter(
            or_(
                Medicine.brand_name.ilike(like),
                Medicine.generic_name.ilike(like),
                Medicine.composition.ilike(like),
                Medicine.manufacturer.ilike(like),
                Medicine.barcode.ilike(like),
            )
        )
    meds = q.order_by(Medicine.brand_name.asc()).all()
    return [_serialize_medicine(m, ctx.branch_id) for m in meds]


@router.post("/medicines", status_code=status.HTTP_201_CREATED)
def create_medicine(
    payload: MedicineIn,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER, RoleName.PHARMACIST)),
    db: Session = Depends(get_db),
):
    med = Medicine(company_id=ctx.company_id, **payload.model_dump())
    db.add(med)
    db.flush()
    log_audit(
        db,
        action="medicine_created",
        entity_type="medicine",
        entity_id=med.id,
        actor=ctx.user,
        details={"brand_name": med.brand_name},
    )
    db.commit()
    db.refresh(med)
    return _serialize_medicine(med, ctx.branch_id)


@router.put("/medicines/{medicine_id}")
def update_medicine(
    medicine_id: str,
    payload: MedicineIn,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER, RoleName.PHARMACIST)),
    db: Session = Depends(get_db),
):
    med = (
        db.query(Medicine)
        .filter(Medicine.id == medicine_id, Medicine.company_id == ctx.company_id)
        .first()
    )
    if not med:
        raise HTTPException(status_code=404, detail="Medicine not found.")
    for k, v in payload.model_dump().items():
        setattr(med, k, v)
    log_audit(
        db,
        action="medicine_updated",
        entity_type="medicine",
        entity_id=med.id,
        actor=ctx.user,
        details={"brand_name": med.brand_name},
    )
    db.commit()
    db.refresh(med)
    return _serialize_medicine(med, ctx.branch_id)


@router.delete("/medicines/{medicine_id}")
def archive_medicine(
    medicine_id: str,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER, RoleName.PHARMACIST)),
    db: Session = Depends(get_db),
):
    med = (
        db.query(Medicine)
        .filter(Medicine.id == medicine_id, Medicine.company_id == ctx.company_id)
        .first()
    )
    if not med:
        raise HTTPException(status_code=404, detail="Medicine not found.")
    med.is_archived = True
    med.show_on_public_site = False
    log_audit(
        db,
        action="medicine_archived",
        entity_type="medicine",
        entity_id=med.id,
        actor=ctx.user,
        details={"brand_name": med.brand_name},
    )
    db.commit()
    return {"message": "Medicine archived."}


# --- Batches ---
@router.get("/batches")
def list_batches(
    medicine_id: str = Query(default=""),
    filter_type: str = Query(default="all"),  # all | low_stock | near_expiry | expired
    search: str = Query(default=""),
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
        )
    )
    if medicine_id:
        q = q.filter(MedicineBatch.medicine_id == medicine_id)
    if search.strip():
        like = f"%{search.strip()}%"
        q = q.filter(
            or_(
                MedicineBatch.batch_number.ilike(like),
                Medicine.brand_name.ilike(like),
                Medicine.generic_name.ilike(like),
                Medicine.barcode.ilike(like),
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

    batches = q.order_by(MedicineBatch.expiry_date.asc()).all()
    return [_serialize_batch(b) for b in batches]


@router.post("/batches", status_code=status.HTTP_201_CREATED)
def create_batch(
    payload: BatchIn,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER, RoleName.PHARMACIST)),
    db: Session = Depends(get_db),
):
    med = (
        db.query(Medicine)
        .filter(Medicine.id == payload.medicine_id, Medicine.company_id == ctx.company_id)
        .first()
    )
    if not med:
        raise HTTPException(status_code=404, detail="Medicine not found in your pharmacy.")

    existing = (
        db.query(MedicineBatch)
        .filter(
            MedicineBatch.branch_id == ctx.branch_id,
            MedicineBatch.medicine_id == payload.medicine_id,
            MedicineBatch.batch_number == payload.batch_number.strip(),
        )
        .first()
    )
    if existing:
        existing.available_qty += payload.available_qty
        existing.purchase_price = payload.purchase_price
        existing.selling_price = payload.selling_price
        existing.mrp = payload.mrp or payload.selling_price
        if payload.manufacturing_date is not None:
            existing.manufacturing_date = payload.manufacturing_date
        existing.expiry_date = payload.expiry_date
        existing.min_stock_threshold = payload.min_stock_threshold
        batch = existing
        tx_type = "stock_add"
    else:
        batch = MedicineBatch(
            company_id=ctx.company_id,
            branch_id=ctx.branch_id,
            medicine_id=payload.medicine_id,
            batch_number=payload.batch_number.strip(),
            manufacturing_date=payload.manufacturing_date,
            expiry_date=payload.expiry_date,
            purchase_price=payload.purchase_price,
            selling_price=payload.selling_price,
            mrp=payload.mrp or payload.selling_price,
            available_qty=payload.available_qty,
            min_stock_threshold=payload.min_stock_threshold,
            rack_location=payload.rack_location.strip(),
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
            quantity_change=payload.available_qty,
            balance_after=batch.available_qty,
            reference_type="batch",
            reference_id=batch.id,
            notes=f"Added batch {batch.batch_number}",
            created_by_id=ctx.user.id,
        )
    )
    log_audit(
        db,
        action="batch_stock_added",
        entity_type="batch",
        entity_id=batch.id,
        actor=ctx.user,
        details={
            "medicine": med.brand_name,
            "batch_number": batch.batch_number,
            "qty_added": payload.available_qty,
        },
    )
    db.commit()
    db.refresh(batch)
    return _serialize_batch(batch)


@router.post("/batches/{batch_id}/adjust")
def adjust_batch_stock(
    batch_id: str,
    payload: BatchAdjustIn,
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER, RoleName.PHARMACIST)),
    db: Session = Depends(get_db),
):
    batch = (
        db.query(MedicineBatch)
        .filter(
            MedicineBatch.id == batch_id,
            MedicineBatch.company_id == ctx.company_id,
            MedicineBatch.branch_id == ctx.branch_id,
        )
        .first()
    )
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found.")

    new_qty = batch.available_qty + payload.quantity_change
    if new_qty < 0:
        raise HTTPException(status_code=400, detail="Stock quantity cannot be negative.")
    batch.available_qty = new_qty

    db.add(
        InventoryTransaction(
            company_id=ctx.company_id,
            branch_id=ctx.branch_id,
            medicine_id=batch.medicine_id,
            batch_id=batch.id,
            tx_type="adjustment",
            quantity_change=payload.quantity_change,
            balance_after=new_qty,
            reference_type="manual_adjustment",
            reference_id=batch.id,
            notes=payload.reason,
            created_by_id=ctx.user.id,
        )
    )
    log_audit(
        db,
        action="batch_adjusted",
        entity_type="batch",
        entity_id=batch.id,
        actor=ctx.user,
        details={"change": payload.quantity_change, "balance_after": new_qty, "reason": payload.reason},
    )
    db.commit()
    db.refresh(batch)
    return _serialize_batch(batch)


@router.get("/transactions")
def list_transactions(
    batch_id: str = Query(default=""),
    limit: int = 100,
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    q = (
        db.query(InventoryTransaction)
        .filter(
            InventoryTransaction.company_id == ctx.company_id,
            InventoryTransaction.branch_id == ctx.branch_id,
        )
    )
    if batch_id:
        q = q.filter(InventoryTransaction.batch_id == batch_id)
    txs = q.order_by(InventoryTransaction.created_at.desc()).limit(min(limit, 300)).all()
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
            "reference_type": t.reference_type,
            "notes": t.notes,
            "created_at": t.created_at.isoformat(),
        }
        for t in txs
    ]


@router.get("/alerts")
def inventory_alerts(
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    today = date.today()
    batches = (
        db.query(MedicineBatch)
        .filter(
            MedicineBatch.company_id == ctx.company_id,
            MedicineBatch.branch_id == ctx.branch_id,
            MedicineBatch.is_archived.is_(False),
        )
        .order_by(MedicineBatch.expiry_date.asc())
        .all()
    )
    return {
        "expired": [_serialize_batch(b) for b in batches if b.expiry_date < today and b.available_qty > 0],
        "near_expiry": [
            _serialize_batch(b)
            for b in batches
            if today <= b.expiry_date <= today + timedelta(days=90) and b.available_qty > 0
        ],
        "low_stock": [
            _serialize_batch(b)
            for b in batches
            if b.expiry_date >= today and b.available_qty <= b.min_stock_threshold
        ],
    }


@router.get("/export")
def export_inventory_csv(
    ctx: TenantContext = Depends(require_tenant_user),
    db: Session = Depends(get_db),
):
    batches = (
        db.query(MedicineBatch)
        .filter(
            MedicineBatch.company_id == ctx.company_id,
            MedicineBatch.branch_id == ctx.branch_id,
            MedicineBatch.is_archived.is_(False),
        )
        .order_by(MedicineBatch.expiry_date.asc())
        .all()
    )
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "brand_name", "generic_name", "composition", "manufacturer", "strength",
        "dosage_form", "hsn_code", "gst_rate", "barcode", "category",
        "batch_number", "expiry_date", "purchase_price", "selling_price", "mrp",
        "available_qty", "min_stock_threshold",
    ])
    for b in batches:
        m = b.medicine
        writer.writerow([
            m.brand_name, m.generic_name, m.composition, m.manufacturer, m.strength,
            m.dosage_form, m.hsn_code, str(m.gst_rate), m.barcode, m.category,
            b.batch_number, b.expiry_date.isoformat(), str(b.purchase_price),
            str(b.selling_price), str(b.mrp), b.available_qty, b.min_stock_threshold,
        ])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="pharmaweb-inventory.csv"'},
    )


@router.post("/import")
async def import_inventory(
    file: UploadFile = File(...),
    ctx: TenantContext = Depends(require_roles(RoleName.PHARMACY_OWNER, RoleName.PHARMACIST)),
    db: Session = Depends(get_db),
):
    raw = await file.read()
    filename = (file.filename or "").lower()
    rows: list[dict] = []

    if filename.endswith(".xlsx"):
        wb = openpyxl.load_workbook(io.BytesIO(raw), data_only=True)
        ws = wb.active
        headers = [str(c.value or "").strip().lower() for c in next(ws.iter_rows(min_row=1, max_row=1))]
        for r in ws.iter_rows(min_row=2, values_only=True):
            row = {headers[i]: ("" if r[i] is None else str(r[i]).strip()) for i in range(len(headers))}
            if row.get("brand_name"):
                rows.append(row)
    else:
        text = raw.decode("utf-8-sig", errors="replace")
        reader = csv.DictReader(io.StringIO(text))
        for r in reader:
            row = {str(k or "").strip().lower(): str(v or "").strip() for k, v in r.items()}
            if row.get("brand_name"):
                rows.append(row)

    imported_meds = 0
    imported_batches = 0
    errors: list[str] = []

    for idx, row in enumerate(rows, start=2):
        try:
            brand = row["brand_name"]
            med = (
                db.query(Medicine)
                .filter(Medicine.company_id == ctx.company_id, Medicine.brand_name == brand)
                .first()
            )
            if not med:
                med = Medicine(
                    company_id=ctx.company_id,
                    brand_name=brand,
                    generic_name=row.get("generic_name", ""),
                    composition=row.get("composition", ""),
                    manufacturer=row.get("manufacturer", ""),
                    strength=row.get("strength", ""),
                    dosage_form=row.get("dosage_form") or "Tablet",
                    hsn_code=row.get("hsn_code") or "3004",
                    gst_rate=Decimal(row.get("gst_rate") or "12"),
                    barcode=row.get("barcode", ""),
                    category=row.get("category") or "General",
                )
                db.add(med)
                db.flush()
                imported_meds += 1

            batch_no = row.get("batch_number", "")
            exp_str = row.get("expiry_date", "")
            if batch_no and exp_str:
                exp_date = date.fromisoformat(exp_str[:10])
                qty = int(float(row.get("available_qty") or "0"))
                p_price = Decimal(row.get("purchase_price") or "0")
                s_price = Decimal(row.get("selling_price") or "0")
                mrp = Decimal(row.get("mrp") or str(s_price))
                min_t = int(float(row.get("min_stock_threshold") or "10"))
                existing = (
                    db.query(MedicineBatch)
                    .filter(
                        MedicineBatch.branch_id == ctx.branch_id,
                        MedicineBatch.medicine_id == med.id,
                        MedicineBatch.batch_number == batch_no,
                    )
                    .first()
                )
                if existing:
                    existing.available_qty += qty
                    batch = existing
                else:
                    batch = MedicineBatch(
                        company_id=ctx.company_id,
                        branch_id=ctx.branch_id,
                        medicine_id=med.id,
                        batch_number=batch_no,
                        expiry_date=exp_date,
                        purchase_price=p_price,
                        selling_price=s_price,
                        mrp=mrp,
                        available_qty=qty,
                        min_stock_threshold=min_t,
                    )
                    db.add(batch)
                    db.flush()
                db.add(
                    InventoryTransaction(
                        company_id=ctx.company_id,
                        branch_id=ctx.branch_id,
                        medicine_id=med.id,
                        batch_id=batch.id,
                        tx_type="import",
                        quantity_change=qty,
                        balance_after=batch.available_qty,
                        reference_type="csv_import",
                        notes=f"Imported from {file.filename}",
                        created_by_id=ctx.user.id,
                    )
                )
                imported_batches += 1
        except Exception as exc:
            errors.append(f"Row {idx}: {exc}")

    log_audit(
        db,
        action="inventory_imported",
        entity_type="inventory",
        actor=ctx.user,
        details={"imported_medicines": imported_meds, "imported_batches": imported_batches, "errors": len(errors)},
    )
    db.commit()
    return {
        "imported_medicines": imported_meds,
        "imported_batches": imported_batches,
        "errors": errors[:20],
    }
