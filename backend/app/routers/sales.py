from datetime import datetime, date
from decimal import Decimal
import random
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import desc, func, or_, cast, Date
from typing import List, Optional

from app.database import get_db
from app import models, schemas
from app.auth import get_current_user, log_activity

router = APIRouter(prefix="/sales", tags=["Point of Sale (POS) & Billing"])

@router.get("", response_model=List[schemas.SaleResponse])
def get_sales(
    search: Optional[str] = None,
    customer_id: Optional[int] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db)
):
    query = db.query(models.Sales)

    if customer_id:
        query = query.filter(models.Sales.customer_id == customer_id)

    if search:
        search_filter = f"%{search}%"
        query = query.filter(models.Sales.invoice_number.ilike(search_filter))

    if start_date:
        query = query.filter(cast(models.Sales.sale_date, Date) >= start_date)

    if end_date:
        query = query.filter(cast(models.Sales.sale_date, Date) <= end_date)

    sales = query.order_by(desc(models.Sales.sale_date)).all()
    output = []

    for s in sales:
        cust = db.query(models.Customer).filter(models.Customer.customer_id == s.customer_id).first() if s.customer_id else None
        usr = db.query(models.User).filter(models.User.user_id == s.user_id).first()

        details_list = []
        for d in s.details:
            med = db.query(models.Medicine).filter(models.Medicine.medicine_id == d.medicine_id).first()
            batch = db.query(models.MedicineBatch).filter(models.MedicineBatch.batch_id == d.batch_id).first()
            details_list.append(schemas.SaleDetailResponse(
                sale_detail_id=d.sale_detail_id,
                medicine_id=d.medicine_id,
                medicine_name=med.name if med else "Unknown",
                batch_id=d.batch_id,
                batch_number=batch.batch_number if batch else "Unknown",
                quantity=d.quantity,
                unit_price=d.unit_price,
                subtotal=d.subtotal
            ))

        output.append(schemas.SaleResponse(
            sale_id=s.sale_id,
            invoice_number=s.invoice_number,
            customer_id=s.customer_id,
            customer_name=cust.name if cust else "Walk-in Customer",
            customer_phone=cust.phone if cust else None,
            user_id=s.user_id,
            cashier_name=usr.full_name if usr else "Unknown",
            sale_date=s.sale_date,
            subtotal=s.subtotal,
            discount_amount=s.discount_amount,
            tax_amount=s.tax_amount,
            total_amount=s.total_amount,
            paid_amount=s.paid_amount,
            change_amount=s.change_amount,
            payment_method=s.payment_method,
            status=s.status,
            notes=s.notes,
            details=details_list
        ))
    return output

@router.get("/{sale_id}", response_model=schemas.SaleResponse)
def get_sale_by_id(sale_id: int, db: Session = Depends(get_db)):
    s = db.query(models.Sales).filter(models.Sales.sale_id == sale_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Sale invoice not found")

    cust = db.query(models.Customer).filter(models.Customer.customer_id == s.customer_id).first() if s.customer_id else None
    usr = db.query(models.User).filter(models.User.user_id == s.user_id).first()

    details_list = []
    for d in s.details:
        med = db.query(models.Medicine).filter(models.Medicine.medicine_id == d.medicine_id).first()
        batch = db.query(models.MedicineBatch).filter(models.MedicineBatch.batch_id == d.batch_id).first()
        details_list.append(schemas.SaleDetailResponse(
            sale_detail_id=d.sale_detail_id,
            medicine_id=d.medicine_id,
            medicine_name=med.name if med else "Unknown",
            batch_id=d.batch_id,
            batch_number=batch.batch_number if batch else "Unknown",
            quantity=d.quantity,
            unit_price=d.unit_price,
            subtotal=d.subtotal
        ))

    return schemas.SaleResponse(
        sale_id=s.sale_id,
        invoice_number=s.invoice_number,
        customer_id=s.customer_id,
        customer_name=cust.name if cust else "Walk-in Customer",
        customer_phone=cust.phone if cust else None,
        user_id=s.user_id,
        cashier_name=usr.full_name if usr else "Unknown",
        sale_date=s.sale_date,
        subtotal=s.subtotal,
        discount_amount=s.discount_amount,
        tax_amount=s.tax_amount,
        total_amount=s.total_amount,
        paid_amount=s.paid_amount,
        change_amount=s.change_amount,
        payment_method=s.payment_method,
        status=s.status,
        notes=s.notes,
        details=details_list
    )

@router.post("/checkout", response_model=schemas.SaleResponse)
def checkout_sale(
    checkout_in: schemas.SaleCheckoutRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if not checkout_in.items:
        raise HTTPException(status_code=400, detail="Checkout cart cannot be empty")

    today = date.today()

    # Verify customer if provided
    customer = None
    if checkout_in.customer_id:
        customer = db.query(models.Customer).filter(models.Customer.customer_id == checkout_in.customer_id).first()
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found")

    # Generate unique invoice number: INV-YYYYMMDD-XXXX
    timestamp_str = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    rand_suffix = f"{random.randint(100, 999)}"
    invoice_num = f"INV-{timestamp_str[:8]}-{rand_suffix}"

    # Plan item allocations using FEFO
    allocations = [] # List of tuples: (medicine, batch, quantity, unit_price, subtotal)
    gross_subtotal = Decimal("0.00")

    for item in checkout_in.items:
        if item.quantity <= 0:
            raise HTTPException(status_code=400, detail="Item quantity must be greater than zero")

        med = db.query(models.Medicine).filter(models.Medicine.medicine_id == item.medicine_id).first()
        if not med or not med.is_active:
            raise HTTPException(status_code=404, detail=f"Medicine ID {item.medicine_id} not available or inactive")

        unit_price = item.unit_price or med.selling_price

        if item.batch_id:
            # Explicit batch selection
            batch = db.query(models.MedicineBatch).filter(
                models.MedicineBatch.batch_id == item.batch_id,
                models.MedicineBatch.medicine_id == med.medicine_id,
                models.MedicineBatch.is_active == True
            ).first()

            if not batch:
                raise HTTPException(status_code=400, detail=f"Batch {item.batch_id} not found for {med.name}")
            if batch.expiry_date < today:
                raise HTTPException(status_code=400, detail=f"Batch {batch.batch_number} for {med.name} is EXPIRED ({batch.expiry_date}). Sale blocked.")
            if batch.current_quantity < item.quantity:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient stock in batch {batch.batch_number} for {med.name}. Available: {batch.current_quantity}, Requested: {item.quantity}"
                )

            sub = unit_price * item.quantity
            allocations.append((med, batch, item.quantity, unit_price, sub))
            gross_subtotal += sub
        else:
            # AUTOMATIC FEFO (First Expiry, First Out)
            eligible_batches = db.query(models.MedicineBatch).filter(
                models.MedicineBatch.medicine_id == med.medicine_id,
                models.MedicineBatch.is_active == True,
                models.MedicineBatch.current_quantity > 0,
                models.MedicineBatch.expiry_date >= today # Never sell expired stock!
            ).order_by(models.MedicineBatch.expiry_date.asc()).all()

            available_valid_stock = sum(b.current_quantity for b in eligible_batches)
            if available_valid_stock < item.quantity:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient non-expired stock for '{med.name}'. Required: {item.quantity}, Available: {available_valid_stock}"
                )

            remaining_needed = item.quantity
            for b in eligible_batches:
                if remaining_needed <= 0:
                    break
                take_qty = min(remaining_needed, b.current_quantity)
                sub = unit_price * take_qty
                allocations.append((med, b, take_qty, unit_price, sub))
                gross_subtotal += sub
                remaining_needed -= take_qty

    # Calculate Totals & Discounts
    loyalty_discount = Decimal("0.00")
    if customer and checkout_in.redeem_loyalty_points and checkout_in.redeem_loyalty_points > 0:
        if customer.loyalty_points < checkout_in.redeem_loyalty_points:
            raise HTTPException(
                status_code=400,
                detail=f"Customer only has {customer.loyalty_points} loyalty points; cannot redeem {checkout_in.redeem_loyalty_points}"
            )
        loyalty_discount = Decimal(str(checkout_in.redeem_loyalty_points))

    total_discount = checkout_in.discount_amount + loyalty_discount
    tax_amount = checkout_in.tax_amount or Decimal("0.00")
    final_total = max(Decimal("0.00"), (gross_subtotal - total_discount) + tax_amount)

    if checkout_in.paid_amount < final_total:
        raise HTTPException(
            status_code=400,
            detail=f"Paid amount ({checkout_in.paid_amount}) is less than total amount due ({final_total})"
        )

    change_amount = checkout_in.paid_amount - final_total

    # Create Sales Record in DB
    sale = models.Sales(
        invoice_number=invoice_num,
        customer_id=customer.customer_id if customer else None,
        user_id=current_user.user_id,
        sale_date=datetime.utcnow(),
        subtotal=gross_subtotal,
        discount_amount=total_discount,
        tax_amount=tax_amount,
        total_amount=final_total,
        paid_amount=checkout_in.paid_amount,
        change_amount=change_amount,
        payment_method=checkout_in.payment_method,
        status="Completed",
        notes=checkout_in.notes,
        created_at=datetime.utcnow()
    )
    db.add(sale)
    db.flush()

    details_response = []
    affected_medicines = set()

    for med, batch, qty, u_price, sub in allocations:
        s_detail = models.SaleDetail(
            sale_id=sale.sale_id,
            medicine_id=med.medicine_id,
            batch_id=batch.batch_id,
            quantity=qty,
            unit_price=u_price,
            subtotal=sub
        )
        db.add(s_detail)
        db.flush()

        # Deduct from Batch
        batch.current_quantity -= qty
        affected_medicines.add(med.medicine_id)

        details_response.append(schemas.SaleDetailResponse(
            sale_detail_id=s_detail.sale_detail_id,
            medicine_id=med.medicine_id,
            medicine_name=med.name,
            batch_id=batch.batch_id,
            batch_number=batch.batch_number,
            quantity=qty,
            unit_price=u_price,
            subtotal=sub
        ))

    # Update total_stock on all affected medicines
    for m_id in affected_medicines:
        m = db.query(models.Medicine).filter(models.Medicine.medicine_id == m_id).first()
        if m:
            m.total_stock = db.query(func.sum(models.MedicineBatch.current_quantity)).filter(
                models.MedicineBatch.medicine_id == m.medicine_id,
                models.MedicineBatch.is_active == True
            ).scalar() or 0
            m.updated_at = datetime.utcnow()

    # Customer loyalty points update
    if customer:
        customer.total_spent += final_total
        
        # Deduct redeemed points
        if checkout_in.redeem_loyalty_points and checkout_in.redeem_loyalty_points > 0:
            customer.loyalty_points -= checkout_in.redeem_loyalty_points
            db.add(models.CustomerLoyaltyTransaction(
                customer_id=customer.customer_id,
                sale_id=sale.sale_id,
                points_change=-checkout_in.redeem_loyalty_points,
                transaction_type="REDEEMED",
                description=f"Redeemed {checkout_in.redeem_loyalty_points} points on invoice {invoice_num}"
            ))

        # Award earned points (1 point per 100 spent)
        points_earned = int(final_total // 100)
        if points_earned > 0:
            customer.loyalty_points += points_earned
            db.add(models.CustomerLoyaltyTransaction(
                customer_id=customer.customer_id,
                sale_id=sale.sale_id,
                points_change=points_earned,
                transaction_type="EARNED",
                description=f"Earned {points_earned} points on invoice {invoice_num}"
            ))

    db.commit()
    db.refresh(sale)

    log_activity(
        db, current_user.user_id, "CREATE_SALE", "Sales", str(sale.sale_id),
        f"Processed POS invoice {sale.invoice_number} for amount {final_total} ({sale.payment_method})"
    )

    return schemas.SaleResponse(
        sale_id=sale.sale_id,
        invoice_number=sale.invoice_number,
        customer_id=customer.customer_id if customer else None,
        customer_name=customer.name if customer else "Walk-in Customer",
        customer_phone=customer.phone if customer else None,
        user_id=current_user.user_id,
        cashier_name=current_user.full_name,
        sale_date=sale.sale_date,
        subtotal=sale.subtotal,
        discount_amount=sale.discount_amount,
        tax_amount=sale.tax_amount,
        total_amount=sale.total_amount,
        paid_amount=sale.paid_amount,
        change_amount=sale.change_amount,
        payment_method=sale.payment_method,
        status=sale.status,
        notes=sale.notes,
        details=details_response
    )
