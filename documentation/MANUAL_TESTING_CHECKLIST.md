# University Demonstration & QA Testing Checklist
## Pharmacy Inventory and Sales Management System
**University DBMS Project - Group No. 07 (25-Batch)**

Use this checklist during professor / evaluator presentations to demonstrate all core and advanced features.

---

### Step 1: Database Verification in SSMS (SQL Server Management Studio)
1. Open SSMS and connect to `localhost`.
2. Expand `Databases` -> Locate `PharmacyDB`.
3. Open `database/reporting_queries.sql` in SSMS and click **Execute**.
4. Verify execution of all 15 university reporting queries:
   - Queries execute without error.
   - Outputs include multi-table JOINs, GROUP BY, HAVING, subqueries, and aggregations.
5. Check `Views` folder: Confirm `vw_InventoryStatus`, `vw_BatchExpiryAlerts`, `vw_DailySalesSummary`, `vw_TopSellingMedicines`, `vw_SupplierPerformance`.
6. Check `Programmability` -> `Stored Procedures`: Confirm `sp_AdjustStock` and `sp_RedeemLoyaltyPoints`.
7. Check `Tables` -> `Triggers`: Confirm `trg_SyncMedicineStockAfterBatchUpdate` and `trg_AuditMedicinePriceChange`.

---

### Step 2: System Login & Role-Based Access Control (RBAC)
1. Open web browser to `http://localhost:5173`.
2. Click **admin** quick button (User: `admin`, Pass: `admin123`) -> Click **Authenticate & Enter**.
3. Verify landing on the **Executive Dashboard**.
4. Check that **Activity Audit Logs** menu item is visible for Admin.
5. Logout and login as **adeena** (Pharmacist / Staff: User: `adeena`, Pass: `staff123`).
6. Verify that **Activity Audit Logs** is hidden from non-admin staff.

---

### Step 3: Point of Sale (POS) & Automated FEFO Batch Selection
1. Navigate to **Point of Sale (POS)** from sidebar.
2. In the Barcode Scan input, enter: `890100100001` and press Enter.
   - Verify: **Augmentin 625mg** is instantly added to the cart!
3. Click on **Panadol 500mg** to add it to the cart.
4. Select a customer from the dropdown: e.g. **Sara Siddiqui (03212223344) - 340 pts**.
5. Enter **50** in Redeem Points -> Verify Rs. 50 discount is applied.
6. Enter an amount paid (e.g. `Rs. 2000.00`).
7. Click **Complete Transaction & Print Receipt**.
8. Verify:
   - Real-time stock is automatically reduced from the earliest expiring batch (**FEFO**).
   - Printable receipt modal opens with invoice number, itemized batch numbers, and barcode.
   - Click **Print Receipt** or **Done**.

---

### Step 4: Out-of-Stock and Expiry Safety Verification
1. In the POS, attempt to purchase 99,999 units of any medicine.
   - Verify: System throws a clear validation message: *"Insufficient non-expired stock for..."*
2. Look at batch `BRU-24-OLD` in the database (which expired in Oct 2026).
   - Verify: The FEFO selection algorithm strictly filters out expired batches and never dispenses expired medicines to patients!

---

### Step 5: Procurement & Batch Creation
1. Navigate to **Purchases** in sidebar.
2. Click **Create Purchase Order**.
3. Select supplier: **Pfizer Pharma Pakistan Ltd**.
4. Invoice number: `PINV-DEMO-001`.
5. Select medicine: **Augmentin 625mg**, Batch: `AUG-DEMO-01`, Expiry: future date, Quantity: `100`, Cost: `280.00`.
6. Click **Submit & Restock Batches**.
7. Navigate to **Inventory & Stock** -> Search for `Augmentin 625mg` -> Confirm stock increased by 100 units!

---

### Step 6: Stock Adjustment / Wastage Log
1. In **Inventory & Stock**, click the slider adjustment icon on any medicine row.
2. Select batch, choose adjustment type **DAMAGE**, enter quantity `-2`, Reason: *"Broken vial during shelf reorganization"*.
3. Click **Commit Adjustment**.
4. Check stock: Total stock is decreased by 2 units.
5. Navigate to **Activity Audit Logs**: Confirm the stock adjustment event was logged with timestamp and user name!

---

### Step 7: Sales Return & Refund Processing
1. Navigate to **Returns & Refunds** from sidebar.
2. Click **Process New Return**.
3. Select an invoice from dropdown.
4. Set return quantity to `1` unit.
5. Reason: *"Physician changed prescription"*.
6. Click **Confirm Return & Restock**.
7. Verify:
   - Return voucher is generated.
   - The returned medicine batch stock is restored in inventory.

---

### Step 8: University Analytical Reports
1. Navigate to **DBMS Reports (15)** from sidebar.
2. Click through tabs:
   - **Daily Sales Summary**
   - **Monthly Sales & Payments**
   - **Inventory Valuation**
   - **Low Stock Deficit Report**
   - **Expiry & Capital at Risk**
   - **Top 10 Best-Sellers**
   - **Supplier Procurement**
   - **Customer Loyalty & LTV**
   - **Profit Margin by Category**
   - **Sales Returns & Refunds**
3. Click **Export CSV** -> Confirm clean CSV file downloads.
4. Click **Print Report** -> Confirm browser print preview displays cleanly with university header!

---

### Step 9: Automated Test Suite Execution
In terminal, run:
```powershell
python -m pytest tests/test_api.py -v
```
Verify: **14 passed** tests validating all endpoints, relational constraints, price validations, and transactions.
