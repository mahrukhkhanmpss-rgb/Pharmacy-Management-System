from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import or_, desc
from typing import List, Optional

from app.database import get_db
from app import models, schemas
from app.auth import get_current_user, require_role, log_activity

router = APIRouter(prefix="/customers", tags=["Customers & Loyalty Management"])

@router.get("", response_model=List[schemas.CustomerResponse])
def get_customers(
    search: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(models.Customer)
    if search:
        search_filter = f"%{search}%"
        query = query.filter(
            or_(
                models.Customer.name.ilike(search_filter),
                models.Customer.phone.ilike(search_filter),
                models.Customer.email.ilike(search_filter)
            )
        )
    return query.order_by(models.Customer.name).all()

@router.get("/{customer_id}", response_model=schemas.CustomerResponse)
def get_customer(customer_id: int, db: Session = Depends(get_db)):
    cust = db.query(models.Customer).filter(models.Customer.customer_id == customer_id).first()
    if not cust:
        raise HTTPException(status_code=404, detail="Customer not found")
    return cust

@router.post("", response_model=schemas.CustomerResponse)
def create_customer(
    cust_in: schemas.CustomerCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    existing = db.query(models.Customer).filter(models.Customer.phone == cust_in.phone).first()
    if existing:
        raise HTTPException(status_code=400, detail="Customer with this phone number already exists")

    cust = models.Customer(
        name=cust_in.name,
        phone=cust_in.phone,
        email=cust_in.email,
        address=cust_in.address,
        loyalty_points=0,
        total_spent=0.00
    )
    db.add(cust)
    db.commit()
    db.refresh(cust)

    log_activity(db, current_user.user_id, "CREATE_CUSTOMER", "Customers", str(cust.customer_id), f"Created customer {cust.name} ({cust.phone})")
    return cust

@router.put("/{customer_id}", response_model=schemas.CustomerResponse)
def update_customer(
    customer_id: int,
    cust_in: schemas.CustomerCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    cust = db.query(models.Customer).filter(models.Customer.customer_id == customer_id).first()
    if not cust:
        raise HTTPException(status_code=404, detail="Customer not found")

    cust.name = cust_in.name
    cust.phone = cust_in.phone
    cust.email = cust_in.email
    cust.address = cust_in.address
    db.commit()
    db.refresh(cust)

    log_activity(db, current_user.user_id, "UPDATE_CUSTOMER", "Customers", str(cust.customer_id), f"Updated customer {cust.name}")
    return cust

@router.get("/{customer_id}/loyalty-history")
def get_loyalty_history(customer_id: int, db: Session = Depends(get_db)):
    cust = db.query(models.Customer).filter(models.Customer.customer_id == customer_id).first()
    if not cust:
        raise HTTPException(status_code=404, detail="Customer not found")

    txs = db.query(models.CustomerLoyaltyTransaction).filter(
        models.CustomerLoyaltyTransaction.customer_id == customer_id
    ).order_by(desc(models.CustomerLoyaltyTransaction.created_at)).all()

    return {
        "customer_id": cust.customer_id,
        "name": cust.name,
        "active_points": cust.loyalty_points,
        "transactions": [
            {
                "transaction_id": tx.transaction_id,
                "points_change": tx.points_change,
                "transaction_type": tx.transaction_type,
                "description": tx.description,
                "created_at": tx.created_at.isoformat()
            } for tx in txs
        ]
    }

@router.post("/redeem-loyalty")
def redeem_loyalty(
    redeem_req: schemas.LoyaltyRedeemRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    cust = db.query(models.Customer).filter(models.Customer.customer_id == redeem_req.customer_id).first()
    if not cust:
        raise HTTPException(status_code=404, detail="Customer not found")

    if redeem_req.points_to_redeem <= 0:
        raise HTTPException(status_code=400, detail="Points to redeem must be greater than zero")

    if cust.loyalty_points < redeem_req.points_to_redeem:
        raise HTTPException(
            status_code=400, 
            detail=f"Customer only has {cust.loyalty_points} points; cannot redeem {redeem_req.points_to_redeem}"
        )

    cust.loyalty_points -= redeem_req.points_to_redeem

    tx = models.CustomerLoyaltyTransaction(
        customer_id=cust.customer_id,
        sale_id=None,
        points_change=-redeem_req.points_to_redeem,
        transaction_type="REDEEMED",
        description=f"Redeemed {redeem_req.points_to_redeem} points for cash/discount discount"
    )
    db.add(tx)
    db.commit()

    log_activity(
        db, current_user.user_id, "REDEEM_LOYALTY", "Customers", str(cust.customer_id),
        f"Redeemed {redeem_req.points_to_redeem} points for customer {cust.name}"
    )

    return {
        "success": True,
        "redeemed_points": redeem_req.points_to_redeem,
        "remaining_points": cust.loyalty_points,
        "discount_value": float(redeem_req.points_to_redeem) # 1 point = 1 currency unit
    }
