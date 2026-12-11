from datetime import datetime, date, timedelta
from decimal import Decimal
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, and_, cast, Date
from typing import List, Dict, Any

from app.database import get_db
from app import models, schemas
from app.auth import get_current_user

router = APIRouter(prefix="/dashboard", tags=["Dashboard & Analytics"])

@router.get("/stats", response_model=schemas.DashboardStats)
def get_dashboard_stats(db: Session = Depends(get_db)):
    today = date.today()
    first_of_month = date(today.year, today.month, 1)

    total_meds = db.query(func.count(models.Medicine.medicine_id)).filter(models.Medicine.is_active == True).scalar() or 0
    total_stock = db.query(func.sum(models.MedicineBatch.current_quantity)).filter(
        models.MedicineBatch.is_active == True
    ).scalar() or 0
    total_customers = db.query(func.count(models.Customer.customer_id)).scalar() or 0
    total_suppliers = db.query(func.count(models.Supplier.supplier_id)).filter(models.Supplier.is_active == True).scalar() or 0

    # Today's Sales
    today_sales_res = db.query(
        func.count(models.Sales.sale_id),
        func.sum(models.Sales.total_amount)
    ).filter(
        cast(models.Sales.sale_date, Date) == today,
        models.Sales.status == "Completed"
    ).first()

    today_invoices = today_sales_res[0] or 0
    today_revenue = today_sales_res[1] or Decimal("0.00")

    # Monthly Sales
    month_sales_rev = db.query(func.sum(models.Sales.total_amount)).filter(
        cast(models.Sales.sale_date, Date) >= first_of_month,
        models.Sales.status == "Completed"
    ).scalar() or Decimal("0.00")

    # Purchases total
    purchases_total = db.query(func.sum(models.Purchase.total_amount)).filter(
        models.Purchase.status == "Received"
    ).scalar() or Decimal("0.00")

    # Estimated Profit (Sales Total - Cost of Goods Sold)
    cogs = db.query(func.sum(models.SaleDetail.quantity * models.MedicineBatch.purchase_price)).join(
        models.MedicineBatch, models.SaleDetail.batch_id == models.MedicineBatch.batch_id
    ).join(
        models.Sales, models.SaleDetail.sale_id == models.Sales.sale_id
    ).filter(
        models.Sales.status == "Completed",
        cast(models.Sales.sale_date, Date) >= first_of_month
    ).scalar() or Decimal("0.00")

    estimated_profit = max(Decimal("0.00"), month_sales_rev - cogs)

    # Alerts count
    low_stock_count = db.query(func.count(models.Medicine.medicine_id)).filter(
        models.Medicine.is_active == True,
        models.Medicine.total_stock <= models.Medicine.reorder_level
    ).scalar() or 0

    expired_count = db.query(func.count(models.MedicineBatch.batch_id)).filter(
        models.MedicineBatch.is_active == True,
        models.MedicineBatch.current_quantity > 0,
        models.MedicineBatch.expiry_date < today
    ).scalar() or 0

    near_expiry_count = db.query(func.count(models.MedicineBatch.batch_id)).filter(
        models.MedicineBatch.is_active == True,
        models.MedicineBatch.current_quantity > 0,
        models.MedicineBatch.expiry_date >= today,
        models.MedicineBatch.expiry_date <= today + timedelta(days=90)
    ).scalar() or 0

    return schemas.DashboardStats(
        total_medicines=total_meds,
        total_stock_units=total_stock,
        total_customers=total_customers,
        total_suppliers=total_suppliers,
        today_sales_revenue=today_revenue,
        today_sales_invoices=today_invoices,
        month_sales_revenue=month_sales_rev,
        total_purchases_amount=purchases_total,
        estimated_monthly_profit=estimated_profit,
        low_stock_medicines_count=low_stock_count,
        expired_medicines_count=expired_count,
        near_expiry_batches_count=near_expiry_count
    )

@router.get("/charts/daily-sales")
def get_daily_sales_chart(days: int = 14, db: Session = Depends(get_db)):
    cutoff = date.today() - timedelta(days=days)
    results = db.query(
        cast(models.Sales.sale_date, Date).label("s_date"),
        func.sum(models.Sales.total_amount).label("revenue"),
        func.count(models.Sales.sale_id).label("invoices")
    ).filter(
        models.Sales.status == "Completed",
        cast(models.Sales.sale_date, Date) >= cutoff
    ).group_by(
        cast(models.Sales.sale_date, Date)
    ).order_by(
        cast(models.Sales.sale_date, Date).asc()
    ).all()

    return [
        {
            "date": str(r.s_date),
            "revenue": float(r.revenue or 0),
            "invoices": r.invoices
        }
        for r in results
    ]

@router.get("/charts/category-sales")
def get_category_sales_chart(db: Session = Depends(get_db)):
    results = db.query(
        models.Category.name.label("category"),
        func.sum(models.SaleDetail.subtotal).label("revenue"),
        func.sum(models.SaleDetail.quantity).label("units")
    ).join(
        models.Medicine, models.SaleDetail.medicine_id == models.Medicine.medicine_id
    ).join(
        models.Category, models.Medicine.category_id == models.Category.category_id
    ).join(
        models.Sales, models.SaleDetail.sale_id == models.Sales.sale_id
    ).filter(
        models.Sales.status == "Completed"
    ).group_by(
        models.Category.name
    ).order_by(
        desc(func.sum(models.SaleDetail.subtotal))
    ).all()

    return [
        {
            "category": r.category,
            "revenue": float(r.revenue or 0),
            "units": int(r.units or 0)
        }
        for r in results
    ]

@router.get("/charts/top-medicines")
def get_top_medicines_chart(limit: int = 5, db: Session = Depends(get_db)):
    results = db.query(
        models.Medicine.name.label("medicine_name"),
        func.sum(models.SaleDetail.quantity).label("units_sold"),
        func.sum(models.SaleDetail.subtotal).label("total_revenue")
    ).join(
        models.Medicine, models.SaleDetail.medicine_id == models.Medicine.medicine_id
    ).join(
        models.Sales, models.SaleDetail.sale_id == models.Sales.sale_id
    ).filter(
        models.Sales.status == "Completed"
    ).group_by(
        models.Medicine.name
    ).order_by(
        desc(func.sum(models.SaleDetail.subtotal))
    ).limit(limit).all()

    return [
        {
            "name": r.medicine_name,
            "units": int(r.units_sold or 0),
            "revenue": float(r.total_revenue or 0)
        }
        for r in results
    ]

@router.get("/charts/demand-prediction")
def get_demand_prediction(db: Session = Depends(get_db)):
    # 30-day velocity forecasting
    medicines = db.query(models.Medicine).filter(models.Medicine.is_active == True).all()
    predictions = []

    for med in medicines:
        total_sold = db.query(func.sum(models.SaleDetail.quantity)).join(
            models.Sales, models.SaleDetail.sale_id == models.Sales.sale_id
        ).filter(
            models.SaleDetail.medicine_id == med.medicine_id,
            models.Sales.status == "Completed"
        ).scalar() or 0

        # Calculate run rate and forecast
        run_rate = float(total_sold) / 30.0 if total_sold > 0 else 0.0
        projected_next_month = round(run_rate * 30.0)
        days_remaining = round(med.total_stock / run_rate, 1) if run_rate > 0 else 999.0

        if run_rate == 0:
            status = "Low Velocity / Inactive"
        elif days_remaining <= 7:
            status = "Critical (Restock Now)"
        elif days_remaining <= 15:
            status = "Reorder Soon"
        else:
            status = "Adequate"

        predictions.append({
            "medicine_id": med.medicine_id,
            "name": med.name,
            "current_stock": med.total_stock,
            "reorder_level": med.reorder_level,
            "historical_30d_sales": total_sold,
            "daily_sales_rate": round(run_rate, 2),
            "forecasted_next_month_demand": projected_next_month,
            "days_of_inventory_left": days_remaining if days_remaining != 999.0 else "90+",
            "stock_health": status
        })

    # Sort so most critical restock items appear first
    predictions.sort(key=lambda x: (x["days_of_inventory_left"] if isinstance(x["days_of_inventory_left"], (int, float)) else 999))
    return predictions[:10]
