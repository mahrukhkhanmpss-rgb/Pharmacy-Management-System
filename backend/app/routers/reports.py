from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import List, Dict, Any, Optional

from app.database import get_db
from app.auth import get_current_user, require_role

router = APIRouter(prefix="/reports", tags=["University DBMS Reporting Module"])

@router.get("/daily-sales")
def get_daily_sales_report(db: Session = Depends(get_db)):
    sql = text("""
        SELECT 
            CAST(s.sale_date AS DATE) AS sale_date,
            COUNT(DISTINCT s.sale_id) AS total_invoices,
            SUM(sd.quantity) AS total_units_sold,
            SUM(s.subtotal) AS gross_sales_amount,
            SUM(s.discount_amount) AS total_discounts_given,
            SUM(s.total_amount) AS net_revenue
        FROM Sales s
        INNER JOIN SaleDetails sd ON s.sale_id = sd.sale_id
        WHERE s.status = 'Completed'
        GROUP BY CAST(s.sale_date AS DATE)
        ORDER BY sale_date DESC
    """)
    rows = db.execute(sql).mappings().all()
    return [dict(r) for r in rows]

@router.get("/monthly-sales")
def get_monthly_sales_report(db: Session = Depends(get_db)):
    sql = text("""
        SELECT 
            YEAR(s.sale_date) AS sale_year,
            MONTH(s.sale_date) AS sale_month,
            s.payment_method,
            COUNT(s.sale_id) AS transaction_count,
            SUM(s.total_amount) AS total_amount_collected,
            AVG(s.total_amount) AS average_basket_size
        FROM Sales s
        WHERE s.status = 'Completed'
        GROUP BY YEAR(s.sale_date), MONTH(s.sale_date), s.payment_method
        ORDER BY sale_year DESC, sale_month DESC, total_amount_collected DESC
    """)
    rows = db.execute(sql).mappings().all()
    return [dict(r) for r in rows]

@router.get("/inventory-valuation")
def get_inventory_valuation_report(db: Session = Depends(get_db)):
    sql = text("""
        SELECT 
            c.name AS category_name,
            COUNT(DISTINCT m.medicine_id) AS total_medicine_variants,
            SUM(b.current_quantity) AS total_stock_units,
            SUM(b.current_quantity * b.purchase_price) AS total_cost_valuation,
            SUM(b.current_quantity * b.selling_price) AS total_retail_valuation,
            SUM(b.current_quantity * (b.selling_price - b.purchase_price)) AS expected_gross_profit
        FROM Categories c
        INNER JOIN Medicines m ON c.category_id = m.category_id
        INNER JOIN MedicineBatches b ON m.medicine_id = b.medicine_id
        WHERE m.is_active = 1 AND b.is_active = 1
        GROUP BY c.name
        ORDER BY total_cost_valuation DESC
    """)
    rows = db.execute(sql).mappings().all()
    return [dict(r) for r in rows]

@router.get("/low-stock")
def get_low_stock_report(db: Session = Depends(get_db)):
    sql = text("""
        SELECT 
            m.medicine_id,
            m.sku,
            m.name AS medicine_name,
            m.generic_name,
            c.name AS category_name,
            m.reorder_level AS reorder_threshold,
            m.total_stock AS current_stock,
            (m.reorder_level - m.total_stock) AS deficit_quantity,
            (m.reorder_level * 2 - m.total_stock) AS suggested_reorder_quantity,
            ( (m.reorder_level * 2 - m.total_stock) * m.purchase_price ) AS estimated_procurement_cost
        FROM Medicines m
        INNER JOIN Categories c ON m.category_id = c.category_id
        WHERE m.total_stock <= m.reorder_level
          AND m.is_active = 1
        ORDER BY deficit_quantity DESC
    """)
    rows = db.execute(sql).mappings().all()
    return [dict(r) for r in rows]

@router.get("/expiry-alerts")
def get_expiry_report(db: Session = Depends(get_db)):
    sql = text("""
        SELECT 
            b.batch_id,
            b.batch_number,
            m.name AS medicine_name,
            m.dosage_form,
            b.current_quantity AS stock_remaining,
            b.expiry_date,
            DATEDIFF(day, CAST(GETDATE() AS DATE), b.expiry_date) AS days_remaining,
            CASE 
                WHEN b.expiry_date < CAST(GETDATE() AS DATE) THEN 'EXPIRED'
                WHEN DATEDIFF(day, CAST(GETDATE() AS DATE), b.expiry_date) <= 30 THEN 'CRITICAL (<=30 Days)'
                ELSE 'WARNING (<=90 Days)'
            END AS urgency_status,
            (b.current_quantity * b.purchase_price) AS capital_at_risk
        FROM MedicineBatches b
        INNER JOIN Medicines m ON b.medicine_id = m.medicine_id
        WHERE b.is_active = 1 
          AND b.current_quantity > 0
          AND b.expiry_date <= DATEADD(day, 90, GETDATE())
        ORDER BY b.expiry_date ASC
    """)
    rows = db.execute(sql).mappings().all()
    return [dict(r) for r in rows]

@router.get("/top-selling")
def get_top_selling_report(db: Session = Depends(get_db)):
    sql = text("""
        SELECT TOP 10
            m.medicine_id,
            m.name AS medicine_name,
            c.name AS category_name,
            SUM(sd.quantity) AS total_units_sold,
            SUM(sd.subtotal) AS total_sales_revenue,
            SUM(sd.quantity * (sd.unit_price - b.purchase_price)) AS net_profit_earned,
            COUNT(DISTINCT s.sale_id) AS times_prescribed
        FROM SaleDetails sd
        INNER JOIN Medicines m ON sd.medicine_id = m.medicine_id
        INNER JOIN Categories c ON m.category_id = c.category_id
        INNER JOIN MedicineBatches b ON sd.batch_id = b.batch_id
        INNER JOIN Sales s ON sd.sale_id = s.sale_id
        WHERE s.status = 'Completed'
        GROUP BY m.medicine_id, m.name, c.name
        ORDER BY total_sales_revenue DESC
    """)
    rows = db.execute(sql).mappings().all()
    return [dict(r) for r in rows]

@router.get("/supplier-performance")
def get_supplier_performance_report(db: Session = Depends(get_db)):
    sql = text("""
        SELECT 
            sup.supplier_id,
            sup.name AS supplier_name,
            sup.city,
            sup.payment_terms,
            COUNT(p.purchase_id) AS total_purchase_orders,
            ISNULL(SUM(p.total_amount), 0.00) AS total_procurement_expense,
            ISNULL(AVG(p.total_amount), 0.00) AS average_order_size,
            MIN(p.purchase_date) AS first_order_date,
            MAX(p.purchase_date) AS most_recent_order_date
        FROM Suppliers sup
        LEFT JOIN Purchases p ON sup.supplier_id = p.supplier_id AND p.status = 'Received'
        WHERE sup.is_active = 1
        GROUP BY sup.supplier_id, sup.name, sup.city, sup.payment_terms
        ORDER BY total_procurement_expense DESC
    """)
    rows = db.execute(sql).mappings().all()
    return [dict(r) for r in rows]

@router.get("/customer-loyalty")
def get_customer_loyalty_report(db: Session = Depends(get_db)):
    sql = text("""
        SELECT 
            c.customer_id,
            c.name AS customer_name,
            c.phone,
            c.loyalty_points AS active_points,
            COUNT(s.sale_id) AS total_visits,
            SUM(s.total_amount) AS lifetime_purchases,
            AVG(s.total_amount) AS average_transaction_spend,
            MAX(s.sale_date) AS last_visited
        FROM Customers c
        INNER JOIN Sales s ON c.customer_id = s.customer_id
        WHERE s.status = 'Completed'
        GROUP BY c.customer_id, c.name, c.phone, c.loyalty_points
        ORDER BY lifetime_purchases DESC
    """)
    rows = db.execute(sql).mappings().all()
    return [dict(r) for r in rows]

@router.get("/category-profitability")
def get_category_profitability_report(db: Session = Depends(get_db)):
    sql = text("""
        SELECT 
            c.name AS category_name,
            SUM(sd.quantity) AS total_volume_sold,
            SUM(sd.subtotal) AS total_category_revenue,
            SUM(sd.quantity * b.purchase_price) AS total_category_cost,
            SUM(sd.subtotal - (sd.quantity * b.purchase_price)) AS total_gross_profit,
            ROUND(
                (SUM(sd.subtotal - (sd.quantity * b.purchase_price)) / NULLIF(SUM(sd.subtotal), 0)) * 100, 
                2
            ) AS profit_margin_percentage
        FROM SaleDetails sd
        INNER JOIN Medicines m ON sd.medicine_id = m.medicine_id
        INNER JOIN Categories c ON m.category_id = c.category_id
        INNER JOIN MedicineBatches b ON sd.batch_id = b.batch_id
        INNER JOIN Sales s ON sd.sale_id = s.sale_id
        WHERE s.status = 'Completed'
        GROUP BY c.name
        ORDER BY total_gross_profit DESC
    """)
    rows = db.execute(sql).mappings().all()
    return [dict(r) for r in rows]

@router.get("/sales-returns")
def get_sales_returns_report(db: Session = Depends(get_db)):
    sql = text("""
        SELECT 
            r.return_number AS return_voucher,
            s.invoice_number AS original_invoice,
            r.return_date,
            u.full_name AS processed_by_staff,
            r.reason,
            r.total_refund_amount AS refund_amount,
            m.name AS returned_medicine,
            srd.quantity AS quantity_returned,
            b.batch_number AS restocked_batch
        FROM SalesReturns r
        INNER JOIN Sales s ON r.sale_id = s.sale_id
        INNER JOIN Users u ON r.user_id = u.user_id
        INNER JOIN SalesReturnDetails srd ON r.return_id = srd.return_id
        INNER JOIN MedicineBatches b ON srd.batch_id = b.batch_id
        INNER JOIN Medicines m ON b.medicine_id = m.medicine_id
        ORDER BY r.return_date DESC
    """)
    rows = db.execute(sql).mappings().all()
    return [dict(r) for r in rows]
