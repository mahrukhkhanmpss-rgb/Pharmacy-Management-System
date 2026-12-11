from datetime import datetime
from decimal import Decimal
import random
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc, func
from typing import List

from app.database import get_db
from app import models, schemas
from app.auth import get_current_user, require_role, log_activity

router = APIRouter(prefix="/returns", tags=["Sales Returns & Refunds"])

@router.get("", response_model=List[schemas.SaleReturnResponse])
def get_returns(db: Session = Depends(get_db)):
    returns = db.query(models.SalesReturn).order_by(desc(models.SalesReturn.return_date)).all()
    output = []
    for r in returns:
        sale = db.query(models.Sales).filter(models.Sales.sale_id == r.sale_id).first()
        usr = db.query(models.User).filter(models.User.user_id == r.user_id).first()
        output.append(schemas.SaleReturnResponse(
            return_id=r.return_id,
            return_number=r.return_number,
            sale_id=r.sale_id,
            sale_invoice=sale.invoice_number if sale else "Unknown",
            return_date=r.return_date,
            total_refund_amount=r.total_refund_amount,
            reason=r.reason,
            processed_by=usr.full_name if usr else "Staff"
        ))
    return output

@router.post("", response_model=schemas.SaleReturnResponse)
def process_return(
    return_in: schemas.SaleReturnCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["Admin", "Pharmacist"]))
):
    sale = db.query(models.Sales).filter(models.Sales.sale_id == return_in.sale_id).first()
    if not sale:
        raise HTTPException(status_code=404, detail="Original sale not found")

    if not return_in.items:
        raise HTTPException(status_code=400, detail="Return must specify items to refund")

    # Generate return voucher number
    timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    return_num = f"RET-{timestamp[:8]}-{random.randint(100, 999)}"

    total_refund = Decimal("0.00")
    for item in return_in.items:
        total_refund += item.refund_amount

    s_return = models.SalesReturn(
        return_number=return_num,
        sale_id=sale.sale_id,
        user_id=current_user.user_id,
        return_date=datetime.utcnow(),
        total_refund_amount=total_refund,
        reason=return_in.reason,
        created_at=datetime.utcnow()
    )
    db.add(s_return)
    db.flush()

    affected_medicines = set()

    for item in return_in.items:
        s_detail = db.query(models.SaleDetail).filter(models.SaleDetail.sale_detail_id == item.sale_detail_id).first()
        if not s_detail:
            db.rollback()
            raise HTTPException(status_code=404, detail=f"Sale detail ID {item.sale_detail_id} not found")

        ret_detail = models.SalesReturnDetail(
            return_id=s_return.return_id,
            sale_detail_id=item.sale_detail_id,
            batch_id=item.batch_id,
            quantity=item.quantity,
            refund_amount=item.refund_amount
        )
        db.add(ret_detail)

        # Restore Batch Quantity
        batch = db.query(models.MedicineBatch).filter(models.MedicineBatch.batch_id == item.batch_id).first()
        if batch:
            batch.current_quantity += item.quantity
            affected_medicines.add(batch.medicine_id)

    # Synchronize Medicine Total Stock
    for m_id in affected_medicines:
        m = db.query(models.Medicine).filter(models.Medicine.medicine_id == m_id).first()
        if m:
            m.total_stock = db.query(func.sum(models.MedicineBatch.current_quantity)).filter(
                models.MedicineBatch.medicine_id == m.medicine_id,
                models.MedicineBatch.is_active == True
            ).scalar() or 0
            m.updated_at = datetime.utcnow()

    # Update Sale Status
    sale.status = "PartiallyReturned"
    db.commit()
    db.refresh(s_return)

    log_activity(
        db, current_user.user_id, "PROCESS_RETURN", "SalesReturns", str(s_return.return_id),
        f"Processed return {return_num} for invoice {sale.invoice_number} (Refund: {total_refund})"
    )

    return schemas.SaleReturnResponse(
        return_id=s_return.return_id,
        return_number=s_return.return_number,
        sale_id=sale.sale_id,
        sale_invoice=sale.invoice_number,
        return_date=s_return.return_date,
        total_refund_amount=s_return.total_refund_amount,
        reason=s_return.reason,
        processed_by=current_user.full_name
    )
