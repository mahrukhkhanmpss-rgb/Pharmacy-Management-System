from datetime import datetime, date
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import desc, func
from typing import List, Optional

from app.database import get_db
from app import models, schemas
from app.auth import get_current_user, require_role, log_activity

router = APIRouter(prefix="/purchases", tags=["Purchases & Stock Replenishment"])

@router.get("", response_model=List[schemas.PurchaseResponse])
def get_purchases(db: Session = Depends(get_db)):
    purchases = db.query(models.Purchase).order_by(desc(models.Purchase.purchase_date)).all()
    output = []
    for p in purchases:
        sup = db.query(models.Supplier).filter(models.Supplier.supplier_id == p.supplier_id).first()
        usr = db.query(models.User).filter(models.User.user_id == p.user_id).first()
        
        details_list = []
        for d in p.details:
            med = db.query(models.Medicine).filter(models.Medicine.medicine_id == d.medicine_id).first()
            details_list.append(schemas.PurchaseDetailResponse(
                purchase_detail_id=d.purchase_detail_id,
                medicine_id=d.medicine_id,
                medicine_name=med.name if med else "Unknown",
                batch_number=d.batch_number,
                expiry_date=d.expiry_date,
                quantity=d.quantity,
                purchase_price=d.purchase_price,
                subtotal=d.subtotal
            ))

        output.append(schemas.PurchaseResponse(
            purchase_id=p.purchase_id,
            invoice_number=p.invoice_number,
            supplier_id=p.supplier_id,
            supplier_name=sup.name if sup else "Unknown",
            user_id=p.user_id,
            user_name=usr.full_name if usr else "Unknown",
            purchase_date=p.purchase_date,
            total_amount=p.total_amount,
            status=p.status,
            notes=p.notes,
            details=details_list
        ))
    return output

@router.get("/{purchase_id}", response_model=schemas.PurchaseResponse)
def get_purchase_by_id(purchase_id: int, db: Session = Depends(get_db)):
    p = db.query(models.Purchase).filter(models.Purchase.purchase_id == purchase_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Purchase order not found")

    sup = db.query(models.Supplier).filter(models.Supplier.supplier_id == p.supplier_id).first()
    usr = db.query(models.User).filter(models.User.user_id == p.user_id).first()

    details_list = []
    for d in p.details:
        med = db.query(models.Medicine).filter(models.Medicine.medicine_id == d.medicine_id).first()
        details_list.append(schemas.PurchaseDetailResponse(
            purchase_detail_id=d.purchase_detail_id,
            medicine_id=d.medicine_id,
            medicine_name=med.name if med else "Unknown",
            batch_number=d.batch_number,
            expiry_date=d.expiry_date,
            quantity=d.quantity,
            purchase_price=d.purchase_price,
            subtotal=d.subtotal
        ))

    return schemas.PurchaseResponse(
        purchase_id=p.purchase_id,
        invoice_number=p.invoice_number,
        supplier_id=p.supplier_id,
        supplier_name=sup.name if sup else "Unknown",
        user_id=p.user_id,
        user_name=usr.full_name if usr else "Unknown",
        purchase_date=p.purchase_date,
        total_amount=p.total_amount,
        status=p.status,
        notes=p.notes,
        details=details_list
    )

@router.post("", response_model=schemas.PurchaseResponse)
def create_purchase(
    purchase_in: schemas.PurchaseCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["Admin", "Pharmacist"]))
):
    # Validate supplier
    supplier = db.query(models.Supplier).filter(models.Supplier.supplier_id == purchase_in.supplier_id).first()
    if not supplier:
        raise HTTPException(status_code=404, detail="Supplier not found")

    # Check unique invoice number
    existing_inv = db.query(models.Purchase).filter(models.Purchase.invoice_number == purchase_in.invoice_number).first()
    if existing_inv:
        raise HTTPException(status_code=400, detail=f"Purchase invoice '{purchase_in.invoice_number}' already exists")

    if not purchase_in.items:
        raise HTTPException(status_code=400, detail="Purchase must contain at least one item")

    # Start transactional creation
    total_amount = Decimal("0.00")
    for item in purchase_in.items:
        if item.quantity <= 0:
            raise HTTPException(status_code=400, detail="Item quantity must be greater than zero")
        if item.expiry_date <= date.today():
            raise HTTPException(status_code=400, detail=f"Cannot purchase batch with past or today's expiry date: {item.expiry_date}")
        total_amount += (item.purchase_price * item.quantity)

    purchase = models.Purchase(
        invoice_number=purchase_in.invoice_number,
        supplier_id=purchase_in.supplier_id,
        user_id=current_user.user_id,
        purchase_date=purchase_in.purchase_date or datetime.utcnow(),
        total_amount=total_amount,
        status="Received",
        notes=purchase_in.notes,
        created_at=datetime.utcnow()
    )
    db.add(purchase)
    db.flush() # populate purchase.purchase_id

    details_response = []

    for item in purchase_in.items:
        med = db.query(models.Medicine).filter(models.Medicine.medicine_id == item.medicine_id).first()
        if not med:
            db.rollback()
            raise HTTPException(status_code=404, detail=f"Medicine ID {item.medicine_id} not found")

        item_subtotal = item.purchase_price * item.quantity

        p_detail = models.PurchaseDetail(
            purchase_id=purchase.purchase_id,
            medicine_id=item.medicine_id,
            batch_number=item.batch_number,
            expiry_date=item.expiry_date,
            quantity=item.quantity,
            purchase_price=item.purchase_price,
            subtotal=item_subtotal
        )
        db.add(p_detail)
        db.flush()

        # Batch creation / update
        batch = db.query(models.MedicineBatch).filter(
            models.MedicineBatch.medicine_id == item.medicine_id,
            models.MedicineBatch.batch_number == item.batch_number
        ).first()

        selling_price = med.selling_price
        if item.purchase_price > med.purchase_price:
            # Update medicine purchase price if higher
            med.purchase_price = item.purchase_price
            if med.selling_price < item.purchase_price:
                med.selling_price = item.purchase_price * Decimal("1.25")
            selling_price = med.selling_price

        if batch:
            batch.current_quantity += item.quantity
            batch.purchase_price = item.purchase_price
            batch.expiry_date = item.expiry_date
        else:
            batch = models.MedicineBatch(
                medicine_id=item.medicine_id,
                purchase_detail_id=p_detail.purchase_detail_id,
                batch_number=item.batch_number,
                expiry_date=item.expiry_date,
                initial_quantity=item.quantity,
                current_quantity=item.quantity,
                purchase_price=item.purchase_price,
                selling_price=selling_price,
                is_active=True,
                created_at=datetime.utcnow()
            )
            db.add(batch)

        # Update Medicine Total Stock
        med.total_stock += item.quantity
        med.updated_at = datetime.utcnow()

        details_response.append(schemas.PurchaseDetailResponse(
            purchase_detail_id=p_detail.purchase_detail_id,
            medicine_id=med.medicine_id,
            medicine_name=med.name,
            batch_number=item.batch_number,
            expiry_date=item.expiry_date,
            quantity=item.quantity,
            purchase_price=item.purchase_price,
            subtotal=item_subtotal
        ))

    db.commit()
    db.refresh(purchase)

    log_activity(
        db, current_user.user_id, "CREATE_PURCHASE", "Purchases", str(purchase.purchase_id),
        f"Procured invoice {purchase.invoice_number} from supplier {supplier.name} for total {total_amount}"
    )

    return schemas.PurchaseResponse(
        purchase_id=purchase.purchase_id,
        invoice_number=purchase.invoice_number,
        supplier_id=supplier.supplier_id,
        supplier_name=supplier.name,
        user_id=current_user.user_id,
        user_name=current_user.full_name,
        purchase_date=purchase.purchase_date,
        total_amount=purchase.total_amount,
        status=purchase.status,
        notes=purchase.notes,
        details=details_response
    )
