from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional

from app.database import get_db
from app import models, schemas
from app.auth import get_current_user, require_role, log_activity

router = APIRouter(prefix="/suppliers", tags=["Suppliers & Procurement"])

@router.get("", response_model=List[schemas.SupplierResponse])
def get_suppliers(active_only: bool = True, db: Session = Depends(get_db)):
    query = db.query(models.Supplier)
    if active_only:
        query = query.filter(models.Supplier.is_active == True)
    return query.order_by(models.Supplier.name).all()

@router.get("/{supplier_id}", response_model=schemas.SupplierResponse)
def get_supplier(supplier_id: int, db: Session = Depends(get_db)):
    sup = db.query(models.Supplier).filter(models.Supplier.supplier_id == supplier_id).first()
    if not sup:
        raise HTTPException(status_code=404, detail="Supplier not found")
    return sup

@router.post("", response_model=schemas.SupplierResponse)
def create_supplier(
    sup_in: schemas.SupplierCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["Admin", "Pharmacist"]))
):
    existing = db.query(models.Supplier).filter(models.Supplier.email == sup_in.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Supplier email already exists")

    sup = models.Supplier(**sup_in.dict())
    db.add(sup)
    db.commit()
    db.refresh(sup)

    log_activity(db, current_user.user_id, "CREATE_SUPPLIER", "Suppliers", str(sup.supplier_id), f"Created supplier {sup.name}")
    return sup

@router.put("/{supplier_id}", response_model=schemas.SupplierResponse)
def update_supplier(
    supplier_id: int,
    sup_in: schemas.SupplierCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["Admin", "Pharmacist"]))
):
    sup = db.query(models.Supplier).filter(models.Supplier.supplier_id == supplier_id).first()
    if not sup:
        raise HTTPException(status_code=404, detail="Supplier not found")

    for field, value in sup_in.dict().items():
        setattr(sup, field, value)

    db.commit()
    db.refresh(sup)

    log_activity(db, current_user.user_id, "UPDATE_SUPPLIER", "Suppliers", str(sup.supplier_id), f"Updated supplier {sup.name}")
    return sup

@router.delete("/{supplier_id}")
def delete_supplier(
    supplier_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["Admin"]))
):
    sup = db.query(models.Supplier).filter(models.Supplier.supplier_id == supplier_id).first()
    if not sup:
        raise HTTPException(status_code=404, detail="Supplier not found")

    has_purchases = db.query(models.Purchase).filter(models.Purchase.supplier_id == supplier_id).first()
    if has_purchases:
        sup.is_active = False
        db.commit()
        return {"message": f"Supplier '{sup.name}' has transaction history, safely deactivated."}

    db.delete(sup)
    db.commit()
    return {"message": f"Supplier '{sup.name}' permanently deleted."}

@router.get("/{supplier_id}/performance")
def get_supplier_performance(supplier_id: int, db: Session = Depends(get_db)):
    sup = db.query(models.Supplier).filter(models.Supplier.supplier_id == supplier_id).first()
    if not sup:
        raise HTTPException(status_code=404, detail="Supplier not found")

    total_orders = db.query(func.count(models.Purchase.purchase_id)).filter(
        models.Purchase.supplier_id == supplier_id,
        models.Purchase.status == "Received"
    ).scalar() or 0

    total_spend = db.query(func.sum(models.Purchase.total_amount)).filter(
        models.Purchase.supplier_id == supplier_id,
        models.Purchase.status == "Received"
    ).scalar() or 0.0

    recent_orders = db.query(models.Purchase).filter(
        models.Purchase.supplier_id == supplier_id
    ).order_by(models.Purchase.purchase_date.desc()).limit(5).all()

    return {
        "supplier_id": sup.supplier_id,
        "name": sup.name,
        "payment_terms": sup.payment_terms,
        "total_orders": total_orders,
        "total_spend": float(total_spend),
        "recent_purchases": [
            {
                "purchase_id": p.purchase_id,
                "invoice_number": p.invoice_number,
                "purchase_date": p.purchase_date.isoformat(),
                "total_amount": float(p.total_amount),
                "status": p.status
            } for p in recent_orders
        ]
    }
