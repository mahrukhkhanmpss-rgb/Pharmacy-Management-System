from datetime import datetime, date, timedelta
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from typing import List, Optional

from app.database import get_db
from app import models, schemas
from app.auth import get_current_user, require_role, log_activity

router = APIRouter(prefix="/medicines", tags=["Medicines & Inventory Management"])

@router.get("", response_model=List[schemas.MedicineResponse])
def get_medicines(
    search: Optional[str] = None,
    category_id: Optional[int] = None,
    low_stock_only: bool = False,
    active_only: bool = True,
    db: Session = Depends(get_db)
):
    query = db.query(models.Medicine, models.Category.name.label("category_name")).join(
        models.Category, models.Medicine.category_id == models.Category.category_id
    )

    if active_only:
        query = query.filter(models.Medicine.is_active == True)

    if category_id:
        query = query.filter(models.Medicine.category_id == category_id)

    if search:
        search_filter = f"%{search}%"
        query = query.filter(
            or_(
                models.Medicine.name.ilike(search_filter),
                models.Medicine.generic_name.ilike(search_filter),
                models.Medicine.barcode.ilike(search_filter),
                models.Medicine.sku.ilike(search_filter),
            )
        )

    if low_stock_only:
        query = query.filter(models.Medicine.total_stock <= models.Medicine.reorder_level)

    results = query.order_by(models.Medicine.name).all()

    output = []
    for med, cat_name in results:
        res = schemas.MedicineResponse.from_orm(med)
        res.category_name = cat_name
        output.append(res)
    return output

@router.get("/barcode/{barcode}", response_model=schemas.MedicineDetailResponse)
def get_medicine_by_barcode(barcode: str, db: Session = Depends(get_db)):
    med = db.query(models.Medicine).filter(models.Medicine.barcode == barcode).first()
    if not med:
        raise HTTPException(status_code=404, detail=f"No medicine found with barcode {barcode}")
    
    cat = db.query(models.Category).filter(models.Category.category_id == med.category_id).first()
    batches = db.query(models.MedicineBatch).filter(
        models.MedicineBatch.medicine_id == med.medicine_id,
        models.MedicineBatch.is_active == True,
        models.MedicineBatch.current_quantity > 0
    ).order_by(models.MedicineBatch.expiry_date.asc()).all()

    res = schemas.MedicineDetailResponse.from_orm(med)
    res.category_name = cat.name if cat else None
    res.batches = [schemas.BatchResponse.from_orm(b) for b in batches]
    return res

@router.get("/alerts/low-stock")
def get_low_stock_alerts(db: Session = Depends(get_db)):
    results = db.query(
        models.Medicine, models.Category.name.label("category_name")
    ).join(
        models.Category, models.Medicine.category_id == models.Category.category_id
    ).filter(
        models.Medicine.is_active == True,
        models.Medicine.total_stock <= models.Medicine.reorder_level
    ).order_by(models.Medicine.total_stock.asc()).all()

    output = []
    for med, cat_name in results:
        output.append({
            "medicine_id": med.medicine_id,
            "sku": med.sku,
            "name": med.name,
            "generic_name": med.generic_name,
            "category_name": cat_name,
            "current_stock": med.total_stock,
            "reorder_level": med.reorder_level,
            "deficit": max(0, med.reorder_level - med.total_stock),
            "purchase_price": float(med.purchase_price)
        })
    return output

@router.get("/alerts/expiry")
def get_expiry_alerts(
    threshold_days: int = 90,
    db: Session = Depends(get_db)
):
    today = date.today()
    cutoff = today + timedelta(days=threshold_days)

    batches = db.query(
        models.MedicineBatch, models.Medicine.name.label("medicine_name"), models.Category.name.label("category_name")
    ).join(
        models.Medicine, models.MedicineBatch.medicine_id == models.Medicine.medicine_id
    ).join(
        models.Category, models.Medicine.category_id == models.Category.category_id
    ).filter(
        models.MedicineBatch.is_active == True,
        models.MedicineBatch.current_quantity > 0,
        models.MedicineBatch.expiry_date <= cutoff
    ).order_by(models.MedicineBatch.expiry_date.asc()).all()

    output = []
    for batch, med_name, cat_name in batches:
        days_left = (batch.expiry_date - today).days
        status_label = "EXPIRED" if days_left < 0 else ("CRITICAL" if days_left <= 30 else "WARNING")
        output.append({
            "batch_id": batch.batch_id,
            "batch_number": batch.batch_number,
            "medicine_id": batch.medicine_id,
            "medicine_name": med_name,
            "category_name": cat_name,
            "expiry_date": batch.expiry_date.isoformat(),
            "days_until_expiry": days_left,
            "current_quantity": batch.current_quantity,
            "selling_price": float(batch.selling_price),
            "expiry_status": status_label
        })
    return output

@router.get("/{medicine_id}", response_model=schemas.MedicineDetailResponse)
def get_medicine_by_id(medicine_id: int, db: Session = Depends(get_db)):
    med = db.query(models.Medicine).filter(models.Medicine.medicine_id == medicine_id).first()
    if not med:
        raise HTTPException(status_code=404, detail="Medicine not found")
    
    cat = db.query(models.Category).filter(models.Category.category_id == med.category_id).first()
    batches = db.query(models.MedicineBatch).filter(
        models.MedicineBatch.medicine_id == med.medicine_id,
        models.MedicineBatch.is_active == True
    ).order_by(models.MedicineBatch.expiry_date.asc()).all()

    res = schemas.MedicineDetailResponse.from_orm(med)
    res.category_name = cat.name if cat else None
    res.batches = [schemas.BatchResponse.from_orm(b) for b in batches]
    return res

@router.post("", response_model=schemas.MedicineResponse)
def create_medicine(
    medicine_in: schemas.MedicineCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["Admin", "Pharmacist"]))
):
    if medicine_in.selling_price < medicine_in.purchase_price:
        raise HTTPException(status_code=400, detail="Selling price must be greater than or equal to purchase price")

    existing_sku = db.query(models.Medicine).filter(models.Medicine.sku == medicine_in.sku).first()
    if existing_sku:
        raise HTTPException(status_code=400, detail=f"SKU {medicine_in.sku} already exists")

    existing_barcode = db.query(models.Medicine).filter(models.Medicine.barcode == medicine_in.barcode).first()
    if existing_barcode:
        raise HTTPException(status_code=400, detail=f"Barcode {medicine_in.barcode} already exists")

    med = models.Medicine(
        sku=medicine_in.sku,
        barcode=medicine_in.barcode,
        name=medicine_in.name,
        generic_name=medicine_in.generic_name,
        category_id=medicine_in.category_id,
        dosage_form=medicine_in.dosage_form,
        strength=medicine_in.strength,
        unit_of_measure=medicine_in.unit_of_measure,
        purchase_price=medicine_in.purchase_price,
        selling_price=medicine_in.selling_price,
        reorder_level=medicine_in.reorder_level,
        total_stock=medicine_in.initial_stock or 0,
        is_prescription_required=medicine_in.is_prescription_required,
        storage_temperature=medicine_in.storage_temperature,
        is_active=medicine_in.is_active,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    db.add(med)
    db.commit()
    db.refresh(med)

    # Optional initial batch creation
    if medicine_in.initial_stock and medicine_in.initial_stock > 0:
        batch_num = medicine_in.batch_number or f"INIT-{med.medicine_id}"
        exp_date = medicine_in.expiry_date or (date.today() + timedelta(days=365))
        batch = models.MedicineBatch(
            medicine_id=med.medicine_id,
            batch_number=batch_num,
            expiry_date=exp_date,
            initial_quantity=medicine_in.initial_stock,
            current_quantity=medicine_in.initial_stock,
            purchase_price=med.purchase_price,
            selling_price=med.selling_price,
            is_active=True
        )
        db.add(batch)
        db.commit()

    log_activity(db, current_user.user_id, "CREATE_MEDICINE", "Medicines", str(med.medicine_id), f"Created medicine {med.name} (SKU: {med.sku})")
    
    cat = db.query(models.Category).filter(models.Category.category_id == med.category_id).first()
    res = schemas.MedicineResponse.from_orm(med)
    res.category_name = cat.name if cat else None
    return res

@router.put("/{medicine_id}", response_model=schemas.MedicineResponse)
def update_medicine(
    medicine_id: int,
    med_update: schemas.MedicineUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["Admin", "Pharmacist"]))
):
    med = db.query(models.Medicine).filter(models.Medicine.medicine_id == medicine_id).first()
    if not med:
        raise HTTPException(status_code=404, detail="Medicine not found")

    target_purchase = med_update.purchase_price if med_update.purchase_price is not None else med.purchase_price
    target_selling = med_update.selling_price if med_update.selling_price is not None else med.selling_price
    if target_selling < target_purchase:
        raise HTTPException(status_code=400, detail="Selling price must be >= purchase price")

    for field, value in med_update.dict(exclude_unset=True).items():
        setattr(med, field, value)
    
    med.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(med)

    log_activity(db, current_user.user_id, "UPDATE_MEDICINE", "Medicines", str(med.medicine_id), f"Updated details for {med.name}")
    
    cat = db.query(models.Category).filter(models.Category.category_id == med.category_id).first()
    res = schemas.MedicineResponse.from_orm(med)
    res.category_name = cat.name if cat else None
    return res

@router.delete("/{medicine_id}")
def delete_medicine(
    medicine_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["Admin"]))
):
    med = db.query(models.Medicine).filter(models.Medicine.medicine_id == medicine_id).first()
    if not med:
        raise HTTPException(status_code=404, detail="Medicine not found")

    # Check relational constraints: if referenced by sales or purchases, do soft delete
    has_sales = db.query(models.SaleDetail).filter(models.SaleDetail.medicine_id == medicine_id).first()
    has_purchases = db.query(models.PurchaseDetail).filter(models.PurchaseDetail.medicine_id == medicine_id).first()

    if has_sales or has_purchases:
        med.is_active = False
        db.commit()
        log_activity(db, current_user.user_id, "DEACTIVATE_MEDICINE", "Medicines", str(medicine_id), f"Deactivated {med.name} (has sales/purchase transaction history)")
        return {"message": f"Medicine '{med.name}' has transaction history, so it was safely deactivated."}

    # If no historical transactions, can safely delete
    db.delete(med)
    db.commit()
    log_activity(db, current_user.user_id, "DELETE_MEDICINE", "Medicines", str(medicine_id), f"Permanently deleted medicine {med.name}")
    return {"message": f"Medicine '{med.name}' was permanently deleted."}

@router.post("/adjust-stock", response_model=schemas.StockAdjustmentResponse)
def adjust_batch_stock(
    adj_in: schemas.StockAdjustmentCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["Admin", "Pharmacist"]))
):
    batch = db.query(models.MedicineBatch).filter(models.MedicineBatch.batch_id == adj_in.batch_id).first()
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")

    new_qty = batch.current_quantity + adj_in.quantity
    if new_qty < 0:
        raise HTTPException(status_code=400, detail=f"Stock adjustment would result in negative batch quantity ({new_qty})")

    batch.current_quantity = new_qty
    
    # Recalculate medicine total stock
    med = db.query(models.Medicine).filter(models.Medicine.medicine_id == adj_in.medicine_id).first()
    if med:
        total = db.query(func.sum(models.MedicineBatch.current_quantity)).filter(
            models.MedicineBatch.medicine_id == med.medicine_id,
            models.MedicineBatch.is_active == True
        ).scalar() or 0
        med.total_stock = total
        med.updated_at = datetime.utcnow()

    adj = models.StockAdjustment(
        batch_id=adj_in.batch_id,
        medicine_id=adj_in.medicine_id,
        user_id=current_user.user_id,
        change_type=adj_in.change_type,
        quantity=adj_in.quantity,
        reason=adj_in.reason,
        created_at=datetime.utcnow()
    )
    db.add(adj)
    db.commit()
    db.refresh(adj)

    log_activity(
        db, current_user.user_id, "STOCK_ADJUSTMENT", "StockAdjustments", str(adj.adjustment_id),
        f"Adjusted stock for {med.name if med else 'Med'}: batch {batch.batch_number} by {adj_in.quantity} ({adj_in.change_type}) - Reason: {adj_in.reason}"
    )

    return schemas.StockAdjustmentResponse(
        adjustment_id=adj.adjustment_id,
        batch_id=adj.batch_id,
        medicine_id=adj.medicine_id,
        medicine_name=med.name if med else None,
        change_type=adj.change_type,
        quantity=adj.quantity,
        reason=adj.reason,
        created_at=adj.created_at,
        user_name=current_user.full_name
    )
