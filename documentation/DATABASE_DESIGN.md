# Relational Database Design Documentation
## Pharmacy Inventory and Sales Management System
**University DBMS Group Project - Group No. 07 (Batch: 25-Batch)**  
**Target RDBMS: Microsoft SQL Server 2019 / 2022 / 2025 (SSMS Compatible)**

---

## 1. Database Specifications

- **Database Name:** `PharmacyDB`
- **Normalization Level:** Fully normalized to **Third Normal Form (3NF)** with explicit foreign keys and surrogate identity keys.
- **Data Integrity Constraints:**
  - `PRIMARY KEY` (Clustered) on all 15 tables.
  - `FOREIGN KEY` constraints with explicit `ON DELETE CASCADE` or `ON DELETE SET NULL`.
  - `UNIQUE` constraints on usernames, emails, SKUs, barcodes, invoice numbers, batch numbers per medicine, and customer phones.
  - `CHECK` constraints on positive prices, valid stock quantities, allowed user roles, allowed payment methods, and `selling_price >= purchase_price`.
  - `DEFAULT` constraints for timestamps (`GETDATE()`), active flags (`1`), and default payment terms (`Net 30`).
  - `NONCLUSTERED INDEXES` on frequently queried search columns (`IX_Medicines_Barcode`, `IX_Medicines_Name`, `IX_Sales_SaleDate`, `IX_Customers_Phone`, `IX_Batches_FEFO`).

---

## 2. Table Catalog

| # | Table Name | Purpose | Primary Key | Foreign Keys |
|---|------------|---------|-------------|--------------|
| 1 | `Users` | System users, roles (Admin, Pharmacist, Staff), BCrypt hashes | `user_id` | None |
| 2 | `Categories` | Medicine drug classes and therapeutic categorizations | `category_id` | None |
| 3 | `Suppliers` | Pharmaceutical distributors, contact info, credit terms | `supplier_id` | None |
| 4 | `Medicines` | Master medicine catalog (SKU, barcode, prices, dosage, reorder thresholds) | `medicine_id` | `category_id` |
| 5 | `Customers` | Patient / customer profiles, loyalty balances, lifetime spend | `customer_id` | None |
| 6 | `Purchases` | Supply procurement order headers and invoice tracking | `purchase_id` | `supplier_id`, `user_id` |
| 7 | `PurchaseDetails`| Itemized lines per purchase order | `purchase_detail_id` | `purchase_id`, `medicine_id` |
| 8 | `MedicineBatches` | Batch-level inventory tracking for FEFO stock management | `batch_id` | `medicine_id`, `purchase_detail_id` |
| 9 | `Sales` | Point of Sale billing headers, totals, discounts, payments | `sale_id` | `customer_id`, `user_id` |
| 10 | `SaleDetails` | Line items sold per invoice, linked to specific batches | `sale_detail_id` | `sale_id`, `medicine_id`, `batch_id` |
| 11 | `SalesReturns` | Return vouchers, refund values, reasons | `return_id` | `sale_id`, `user_id` |
| 12 | `SalesReturnDetails` | Itemized returned quantities restocking specific batches | `return_detail_id` | `return_id`, `sale_detail_id`, `batch_id` |
| 13 | `CustomerLoyaltyTransactions` | Ledger of points earned, redeemed, or refunded | `transaction_id` | `customer_id`, `sale_id` |
| 14 | `StockAdjustments` | Audit adjustments (Damage, Expired, Correction, Audit) | `adjustment_id` | `batch_id`, `medicine_id`, `user_id` |
| 15 | `ActivityLogs` | Audit trail of all system actions, IP addresses, timestamps | `log_id` | `user_id` |

---

## 3. Advanced SQL Topics Implemented

### Advanced Topic 1: SQL Reporting Views
1. `vw_InventoryStatus`: Real-time stock counts, cost valuations, retail valuations, and stock health status (`Sufficient`, `Low Stock`, `Out of Stock`).
2. `vw_BatchExpiryAlerts`: Calculates `DATEDIFF(day, GETDATE(), expiry_date)` and assigns statuses (`EXPIRED`, `CRITICAL (<=30 Days)`, `WARNING (<=90 Days)`, `GOOD`).
3. `vw_DailySalesSummary`: Daily gross sales, discounts, net revenue, Cost of Goods Sold (COGS), and estimated profit margins.
4. `vw_TopSellingMedicines`: Aggregates units sold, total revenue, gross profit, and prescription frequency per medicine.
5. `vw_SupplierPerformance`: Supplier fulfillment metrics, order counts, and total spend.

### Advanced Topic 2: Stored Procedures
1. `sp_AdjustStock`: Atomic transaction that updates batch quantities, recalculates medicine totals, logs stock adjustments, and records an activity audit entry.
2. `sp_RedeemLoyaltyPoints`: Validates point balance, decrements customer loyalty points, calculates equivalent monetary discount, and logs a loyalty transaction.

### Advanced Topic 3: Database Triggers
1. `trg_SyncMedicineStockAfterBatchUpdate`: `AFTER INSERT, UPDATE, DELETE` trigger on `MedicineBatches` that automatically synchronizes `Medicines.total_stock` across any affected medicines.
2. `trg_AuditMedicinePriceChange`: `AFTER UPDATE` trigger on `Medicines` that automatically captures old and new price modifications into `ActivityLogs`.

---

## 4. University SQL Concept Checklist

- [x] `CREATE DATABASE` (`PharmacyDB`)
- [x] `CREATE TABLE` (15 structured tables)
- [x] `PRIMARY KEY` (Auto-incrementing identity keys)
- [x] `FOREIGN KEY` with referential integrity rules
- [x] `NOT NULL` constraint on essential fields
- [x] `UNIQUE` constraint on usernames, barcodes, SKUs, invoices
- [x] `CHECK` constraint for data validation (`selling_price >= purchase_price`, positive quantities, enum roles)
- [x] `DEFAULT` constraint for timestamps, active flags, payment methods
- [x] `INSERT` statements (Seed data with >= 10 records per core table)
- [x] `SELECT` with `WHERE`, `AND`, `OR`, `NOT`, `BETWEEN`, `IN`, `LIKE`, `DISTINCT`, `ORDER BY`
- [x] `UPDATE` statements (Batch deductions, stock sync, loyalty updates)
- [x] `DELETE` statements (Safe cascade and relational constraint checks)
- [x] Reporting SQL: `JOINs` (INNER, LEFT), `GROUP BY`, `HAVING`, `COUNT`, `SUM`, `AVG`, `MIN`, `MAX`, Subqueries, Date Filtering, and Sorting
