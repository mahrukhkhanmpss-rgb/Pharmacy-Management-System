# Entity-Relationship (ER) Diagram
## Pharmacy Inventory and Sales Management System
**University DBMS Group Project - Group No. 07 (Batch: 25-Batch)**  
**Target RDBMS: Microsoft SQL Server (SSMS)**

---

### Mermaid ER Diagram

```mermaid
erDiagram
    Users ||--o{ Purchases : "processes (1:N)"
    Users ||--o{ Sales : "cashier (1:N)"
    Users ||--o{ SalesReturns : "authorizes (1:N)"
    Users ||--o{ StockAdjustments : "logs (1:N)"
    Users ||--o{ ActivityLogs : "triggers (1:N)"

    Categories ||--o{ Medicines : "classifies (1:N)"

    Suppliers ||--o{ Purchases : "supplies (1:N)"

    Medicines ||--o{ PurchaseDetails : "itemized in (1:N)"
    Medicines ||--o{ MedicineBatches : "tracked as (1:N)"
    Medicines ||--o{ SaleDetails : "dispensed in (1:N)"
    Medicines ||--o{ StockAdjustments : "adjusted in (1:N)"

    Purchases ||--|{ PurchaseDetails : "contains (1:N)"
    PurchaseDetails ||--o| MedicineBatches : "generates (1:1)"

    Customers ||--o{ Sales : "places (1:N)"
    Customers ||--o{ CustomerLoyaltyTransactions : "accrues (1:N)"

    Sales ||--|{ SaleDetails : "contains (1:N)"
    Sales ||--o{ SalesReturns : "refunds (1:N)"
    Sales ||--o{ CustomerLoyaltyTransactions : "earns_from (1:N)"

    MedicineBatches ||--o{ SaleDetails : "fulfills FEFO (1:N)"
    MedicineBatches ||--o{ SalesReturnDetails : "restocked to (1:N)"
    MedicineBatches ||--o{ StockAdjustments : "reconciled in (1:N)"

    SalesReturns ||--|{ SalesReturnDetails : "itemized in (1:N)"
    SaleDetails ||--o{ SalesReturnDetails : "returns (1:N)"

    Users {
        int user_id PK
        nvarchar username UK
        nvarchar password_hash
        nvarchar full_name
        nvarchar email UK
        nvarchar role "Admin | Staff | Pharmacist"
        bit is_active
        datetime2 created_at
    }

    Categories {
        int category_id PK
        nvarchar name UK
        nvarchar description
        datetime2 created_at
    }

    Suppliers {
        int supplier_id PK
        nvarchar name
        nvarchar contact_person
        nvarchar phone
        nvarchar email UK
        nvarchar address
        nvarchar payment_terms
        bit is_active
        datetime2 created_at
    }

    Medicines {
        int medicine_id PK
        nvarchar sku UK
        nvarchar barcode UK
        nvarchar name
        nvarchar generic_name
        int category_id FK
        nvarchar dosage_form
        nvarchar strength
        decimal purchase_price
        decimal selling_price
        int reorder_level
        int total_stock
        bit is_prescription_required
        datetime2 created_at
    }

    MedicineBatches {
        int batch_id PK
        int medicine_id FK
        int purchase_detail_id FK
        nvarchar batch_number
        date expiry_date
        int initial_quantity
        int current_quantity
        decimal purchase_price
        decimal selling_price
        bit is_active
    }

    Customers {
        int customer_id PK
        nvarchar name
        nvarchar phone UK
        nvarchar email
        nvarchar address
        int loyalty_points
        decimal total_spent
        datetime2 created_at
    }

    Purchases {
        int purchase_id PK
        nvarchar invoice_number UK
        int supplier_id FK
        int user_id FK
        datetime2 purchase_date
        decimal total_amount
        nvarchar status
    }

    PurchaseDetails {
        int purchase_detail_id PK
        int purchase_id FK
        int medicine_id FK
        nvarchar batch_number
        date expiry_date
        int quantity
        decimal purchase_price
        decimal subtotal
    }

    Sales {
        int sale_id PK
        nvarchar invoice_number UK
        int customer_id FK
        int user_id FK
        datetime2 sale_date
        decimal subtotal
        decimal discount_amount
        decimal tax_amount
        decimal total_amount
        decimal paid_amount
        decimal change_amount
        nvarchar payment_method
        nvarchar status
    }

    SaleDetails {
        int sale_detail_id PK
        int sale_id FK
        int medicine_id FK
        int batch_id FK
        int quantity
        decimal unit_price
        decimal subtotal
    }

    SalesReturns {
        int return_id PK
        nvarchar return_number UK
        int sale_id FK
        int user_id FK
        datetime2 return_date
        decimal total_refund_amount
        nvarchar reason
    }

    SalesReturnDetails {
        int return_detail_id PK
        int return_id FK
        int sale_detail_id FK
        int batch_id FK
        int quantity
        decimal refund_amount
    }

    CustomerLoyaltyTransactions {
        int transaction_id PK
        int customer_id FK
        int sale_id FK
        int points_change
        nvarchar transaction_type
        nvarchar description
        datetime2 created_at
    }

    StockAdjustments {
        int adjustment_id PK
        int batch_id FK
        int medicine_id FK
        int user_id FK
        nvarchar change_type
        int quantity
        nvarchar reason
        datetime2 created_at
    }

    ActivityLogs {
        int log_id PK
        int user_id FK
        nvarchar action
        nvarchar entity
        nvarchar entity_id
        nvarchar details
        nvarchar ip_address
        datetime2 created_at
    }
```

---

### Entity Descriptions & Cardinality Summary

1. **Users & Transactions (1:N)**: A user (admin, pharmacist, or cashier) can author multiple purchases, process multiple POS sales, approve returns, and log stock adjustments.
2. **Categories & Medicines (1:N)**: Each therapeutic drug belongs strictly to one category (e.g. Antibiotics, Cardiovascular, Analgesics), while a category contains many medicines.
3. **Suppliers & Purchases (1:N)**: Each purchase order is fulfilled by one pharmaceutical distributor, while a supplier receives many procurement purchase orders over time.
4. **Medicines & MedicineBatches (1:N)**: A medicine has multiple manufactured batches, each with its own batch number, manufacturing lot, expiration date, cost price, and remaining units.
5. **MedicineBatches & SaleDetails (1:N - FEFO)**: During POS billing, stock is automatically depleted from batches prioritized by earliest expiry date (**First Expiry, First Out**).
6. **Customers & Loyalty Transactions (1:N)**: Every sale earns loyalty points recorded in a dedicated transaction ledger, and points can be redeemed for cash discounts.
7. **Sales & SalesReturns (1:N)**: Completed sales can have one or more return vouchers, restocking non-expired medicine batches and recalculating customer loyalty.
