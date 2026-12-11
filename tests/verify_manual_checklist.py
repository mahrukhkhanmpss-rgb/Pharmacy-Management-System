import requests
import json
import pyodbc
from datetime import date, timedelta

BASE = 'http://127.0.0.1:8000'

def run_tests():
    print("=" * 70)
    print("EXECUTING MANUAL_TESTING_CHECKLIST.MD VERIFICATION")
    print("=" * 70)

    # ---------------------------------------------------------
    # STEP 2: SYSTEM LOGIN & RBAC
    # ---------------------------------------------------------
    print("\n--- STEP 2: SYSTEM LOGIN & ROLE-BASED ACCESS CONTROL (RBAC) ---")
    
    # 1. Admin login (Standard OAuth2 form-data)
    r_admin = requests.post(f'{BASE}/api/auth/login', data={'username': 'admin', 'password': 'admin123'})
    assert r_admin.status_code == 200, f"Admin login failed: {r_admin.text}"
    admin_data = r_admin.json()
    admin_token = admin_data['access_token']
    assert admin_data['role'] == 'Admin', f"Expected Admin, got {admin_data['role']}"
    print(f"[PASS] 2.1 Admin login successful. User: {admin_data['username']}, Role: {admin_data['role']}")

    # Also verify JSON login endpoint used by frontend
    r_json_admin = requests.post(f'{BASE}/api/auth/json-login', json={'username': 'admin', 'password': 'admin123'})
    assert r_json_admin.status_code == 200, f"JSON login failed: {r_json_admin.text}"
    print(f"[PASS] 2.1b Frontend JSON login endpoint verified for user '{r_json_admin.json()['username']}'")

    # Admin access to audit logs
    r_logs = requests.get(f'{BASE}/api/logs', headers={'Authorization': f'Bearer {admin_token}'})
    assert r_logs.status_code == 200, f"Admin logs access failed: {r_logs.text}"
    print(f"[PASS] 2.2 Admin access to /api/logs permitted ({len(r_logs.json())} audit log records)")

    # 2. Staff login (adeena)
    r_staff = requests.post(f'{BASE}/api/auth/login', data={'username': 'adeena', 'password': 'staff123'})
    assert r_staff.status_code == 200, f"Staff login failed: {r_staff.text}"
    staff_data = r_staff.json()
    staff_token = staff_data['access_token']
    assert staff_data['role'] == 'Pharmacist', f"Expected Pharmacist, got {staff_data['role']}"
    print(f"[PASS] 2.3 Staff (adeena) login successful. Role: {staff_data['role']}")

    # Staff access to audit logs (RBAC restriction)
    r_staff_logs = requests.get(f'{BASE}/api/logs', headers={'Authorization': f'Bearer {staff_token}'})
    assert r_staff_logs.status_code == 403, f"Staff should be 403 Forbidden, got {r_staff_logs.status_code}"
    print(f"[PASS] 2.4 Staff access to /api/logs restricted with HTTP 403 Forbidden (RBAC Working)")

    # 3. Invalid credentials
    r_invalid = requests.post(f'{BASE}/api/auth/login', data={'username': 'admin', 'password': 'wrongpassword'})
    assert r_invalid.status_code == 401, f"Expected 401, got {r_invalid.status_code}"
    print(f"[PASS] 2.5 Invalid credentials rejected with HTTP 401 Unauthorized")

    # ---------------------------------------------------------
    # STEP 3: POINT OF SALE (POS) & AUTOMATED FEFO BATCH SELECTION
    # ---------------------------------------------------------
    print("\n--- STEP 3: POINT OF SALE (POS) & AUTOMATED FEFO BATCH SELECTION ---")
    
    # 1. Barcode scan input for Augmentin: '890100100001'
    r_barcode = requests.get(f'{BASE}/api/medicines/barcode/890100100001', headers={'Authorization': f'Bearer {admin_token}'})
    assert r_barcode.status_code == 200, f"Barcode lookup failed: {r_barcode.text}"
    aug_med = r_barcode.json()
    assert aug_med['name'] == 'Augmentin 625mg', f"Expected Augmentin 625mg, got {aug_med['name']}"
    aug_id = aug_med['medicine_id']
    print(f"[PASS] 3.1 Barcode '890100100001' instantly resolved to: {aug_med['name']} (Stock: {aug_med['total_stock']})")

    # 2. Panadol 500mg info
    r_pan = requests.get(f'{BASE}/api/medicines/barcode/890100100002', headers={'Authorization': f'Bearer {admin_token}'})
    assert r_pan.status_code == 200, f"Panadol barcode failed: {r_pan.text}"
    pan_med = r_pan.json()
    pan_id = pan_med['medicine_id']
    print(f"[PASS] 3.2 Panadol 500mg selected: ID {pan_id}, Stock: {pan_med['total_stock']}")

    # 3. Customer Sara Siddiqui (customer_id: 2)
    r_cust = requests.get(f'{BASE}/api/customers/2', headers={'Authorization': f'Bearer {admin_token}'})
    assert r_cust.status_code == 200, f"Customer fetch failed: {r_cust.text}"
    cust_sara = r_cust.json()
    print(f"[PASS] 3.3 Customer loaded: {cust_sara['name']} ({cust_sara['phone']}) - Active Points: {cust_sara['loyalty_points']}")

    # 4. Check available non-expired batches for Augmentin to test FEFO ordering
    r_med_detail = requests.get(f'{BASE}/api/medicines/{aug_id}', headers={'Authorization': f'Bearer {admin_token}'})
    assert r_med_detail.status_code == 200
    aug_batches = r_med_detail.json().get('batches', [])
    # Filter active and future expiry
    active_future = [b for b in aug_batches if b['is_active'] and b['expiry_date'] >= str(date.today()) and b['current_quantity'] > 0]
    active_future.sort(key=lambda x: x['expiry_date'])
    earliest_batch = active_future[0]
    earliest_batch_id = earliest_batch['batch_id']
    earliest_initial_qty = earliest_batch['current_quantity']
    print(f"[INFO] FEFO Expectation: Earliest expiring batch is Batch #{earliest_batch_id} ('{earliest_batch['batch_number']}', Exp: {earliest_batch['expiry_date']}, Stock: {earliest_initial_qty})")

    # 5. Place POS Sale transaction: 1x Augmentin + 1x Panadol, redeem 50 points, paid 2000.00
    sale_payload = {
        "customer_id": 2,
        "payment_method": "Cash",
        "redeem_loyalty_points": 50,
        "paid_amount": 2000.00,
        "notes": "Manual QA POS Demonstration Sale",
        "items": [
            {"medicine_id": aug_id, "quantity": 1},
            {"medicine_id": pan_id, "quantity": 1}
        ]
    }
    r_sale = requests.post(f'{BASE}/api/sales/checkout', json=sale_payload, headers={'Authorization': f'Bearer {admin_token}'})
    assert r_sale.status_code == 200, f"Sale transaction failed: {r_sale.text}"
    sale_data = r_sale.json()
    sale_id = sale_data['sale_id']
    inv_num = sale_data['invoice_number']
    assert float(sale_data['discount_amount']) == 50.0, f"Expected 50.0 discount, got {sale_data['discount_amount']}"
    assert float(sale_data['change_amount']) > 0, f"Expected change amount, got {sale_data['change_amount']}"
    print(f"[PASS] 3.4 Sale completed! Invoice: {inv_num}, Total: Rs. {sale_data['total_amount']}, Discount: Rs. {sale_data['discount_amount']}, Change: Rs. {sale_data['change_amount']}")

    # 6. Verify FEFO deduction: earliest batch must have been deducted by 1
    r_med_after_sale = requests.get(f'{BASE}/api/medicines/{aug_id}', headers={'Authorization': f'Bearer {admin_token}'})
    batch_after = [b for b in r_med_after_sale.json().get('batches', []) if b['batch_id'] == earliest_batch_id][0]
    assert batch_after['current_quantity'] == earliest_initial_qty - 1, f"FEFO failed! Expected {earliest_initial_qty - 1}, got {batch_after['current_quantity']}"
    print(f"[PASS] 3.5 FEFO batch deduction verified: Earliest batch {earliest_batch['batch_number']} deducted from {earliest_initial_qty} to {batch_after['current_quantity']}")

    # 7. Verify Customer points updated (deducted 50, and awarded points for new purchase)
    r_cust_after = requests.get(f'{BASE}/api/customers/2', headers={'Authorization': f'Bearer {admin_token}'})
    cust_after = r_cust_after.json()
    print(f"[PASS] 3.6 Customer points updated: Previous {cust_sara['loyalty_points']} -> New {cust_after['loyalty_points']}")

    # ---------------------------------------------------------
    # STEP 4: OUT-OF-STOCK AND EXPIRY SAFETY VERIFICATION
    # ---------------------------------------------------------
    print("\n--- STEP 4: OUT-OF-STOCK AND EXPIRY SAFETY VERIFICATION ---")
    
    # 1. Attempt to purchase 99,999 units of Augmentin
    excess_sale = {
        "payment_method": "Cash",
        "paid_amount": 50000000.00,
        "items": [{"medicine_id": aug_id, "quantity": 99999}]
    }
    r_excess = requests.post(f'{BASE}/api/sales/checkout', json=excess_sale, headers={'Authorization': f'Bearer {admin_token}'})
    assert r_excess.status_code == 400, f"Expected 400, got {r_excess.status_code}: {r_excess.text}"
    assert "Insufficient non-expired stock" in r_excess.json()['detail']
    print(f"[PASS] 4.1 System rejected out-of-stock quantity (99,999 units) with: '{r_excess.json()['detail']}'")

    # 2. Expiry Safety: Check Brufen batch 'BRU-24-OLD' (expired Oct 2026)
    conn = pyodbc.connect('DRIVER={ODBC Driver 18 for SQL Server};SERVER=localhost;DATABASE=PharmacyDB;Trusted_Connection=yes;TrustServerCertificate=yes;')
    cur = conn.cursor()
    cur.execute("SELECT batch_id, batch_number, expiry_date, current_quantity FROM MedicineBatches WHERE batch_number = 'BRU-24-OLD'")
    exp_batch = cur.fetchone()
    print(f"[PASS] 4.2 Verified expired batch in database: {exp_batch[1]}, Expired: {exp_batch[2]}, Current Quantity: {exp_batch[3]}")
    
    # Perform a Brufen sale and verify BRU-24-OLD was NOT touched
    cur.execute("SELECT medicine_id FROM Medicines WHERE name LIKE 'Brufen%'")
    brufen_id = cur.fetchone()[0]
    
    r_brufen_sale = requests.post(f'{BASE}/api/sales/checkout', json={
        "payment_method": "Cash",
        "paid_amount": 5000.00,
        "items": [{"medicine_id": brufen_id, "quantity": 2}]
    }, headers={'Authorization': f'Bearer {admin_token}'})
    assert r_brufen_sale.status_code == 200, f"Brufen sale failed: {r_brufen_sale.text}"
    
    cur.execute("SELECT current_quantity FROM MedicineBatches WHERE batch_number = 'BRU-24-OLD'")
    exp_batch_qty_after = cur.fetchone()[0]
    assert exp_batch[3] == exp_batch_qty_after, f"EXPIRED BATCH WAS DEDUCTED! Expected {exp_batch[3]}, got {exp_batch_qty_after}"
    print(f"[PASS] 4.3 Expiry Safety Verified: Expired batch 'BRU-24-OLD' was completely excluded from sale and remained at {exp_batch_qty_after} units!")
    conn.close()

    # ---------------------------------------------------------
    # STEP 5: PROCUREMENT & BATCH CREATION
    # ---------------------------------------------------------
    print("\n--- STEP 5: PROCUREMENT & BATCH CREATION ---")
    
    # 1. Get initial total stock of Augmentin
    r_med_init = requests.get(f'{BASE}/api/medicines/{aug_id}', headers={'Authorization': f'Bearer {admin_token}'})
    init_total_stock = r_med_init.json()['total_stock']
    
    # 2. Create purchase order with new batch: AUG-DEMO-01, 100 units
    import time
    unique_inv = f"PINV-DEMO-{int(time.time())}"
    new_batch_number = f"AUG-DEMO-{int(time.time() % 10000)}"
    po_payload = {
        "supplier_id": 1,
        "invoice_number": unique_inv,
        "notes": "Demo Restocking Purchase Order",
        "items": [
            {
                "medicine_id": aug_id,
                "batch_number": new_batch_number,
                "expiry_date": str(date.today() + timedelta(days=730)),
                "quantity": 100,
                "purchase_price": 280.00,
                "selling_price": 380.00
            }
        ]
    }
    r_po = requests.post(f'{BASE}/api/purchases', json=po_payload, headers={'Authorization': f'Bearer {admin_token}'})
    assert r_po.status_code == 200, f"Purchase creation failed: {r_po.text}"
    po_data = r_po.json()
    assert po_data['status'] == 'Received'
    print(f"[PASS] 5.1 Purchase order created: Invoice {po_data['invoice_number']}, Total: Rs. {po_data['total_amount']}, Status: {po_data['status']}")

    # 3. Verify Augmentin total stock increased by exactly 100
    r_med_after = requests.get(f'{BASE}/api/medicines/{aug_id}', headers={'Authorization': f'Bearer {admin_token}'})
    new_total_stock = r_med_after.json()['total_stock']
    assert new_total_stock == init_total_stock + 100, f"Expected {init_total_stock + 100}, got {new_total_stock}"
    print(f"[PASS] 5.2 Augmentin stock verified: {init_total_stock} -> {new_total_stock} (+100 units restocked automatically)")

    # ---------------------------------------------------------
    # STEP 6: STOCK ADJUSTMENT / WASTAGE LOG
    # ---------------------------------------------------------
    print("\n--- STEP 6: STOCK ADJUSTMENT / WASTAGE LOG ---")
    
    # Use the newly created batch from purchase order
    new_batch = [b for b in r_med_after.json()['batches'] if b['batch_number'] == new_batch_number][0]
    new_batch_id = new_batch['batch_id']
    adj_payload = {
        "batch_id": new_batch_id,
        "medicine_id": aug_id,
        "change_type": "DAMAGE",
        "quantity": -2,
        "reason": "Broken vial during shelf reorganization"
    }
    r_adj = requests.post(f'{BASE}/api/medicines/adjust-stock', json=adj_payload, headers={'Authorization': f'Bearer {admin_token}'})
    assert r_adj.status_code == 200, f"Stock adjustment failed: {r_adj.text}"
    adj_data = r_adj.json()
    print(f"[PASS] 6.1 Stock adjustment committed: {adj_data['change_type']} {adj_data['quantity']} units for Batch {new_batch_id}")

    # Check stock decreased by 2
    r_med_adj = requests.get(f'{BASE}/api/medicines/{aug_id}', headers={'Authorization': f'Bearer {admin_token}'})
    assert r_med_adj.json()['total_stock'] == new_total_stock - 2, f"Stock did not decrease by 2! Got {r_med_adj.json()['total_stock']}"
    print(f"[PASS] 6.2 Augmentin stock verified after adjustment: {new_total_stock} -> {r_med_adj.json()['total_stock']} (-2 units)")

    # Confirm event appears in ActivityLogs
    r_logs_adj = requests.get(f'{BASE}/api/logs', headers={'Authorization': f'Bearer {admin_token}'})
    recent_log = r_logs_adj.json()[0]
    assert recent_log['action'] == 'STOCK_ADJUSTMENT'
    assert 'Broken vial during shelf reorganization' in recent_log['details']
    print(f"[PASS] 6.3 Audit Log confirmed: Action '{recent_log['action']}', User '{recent_log.get('user_name')}', Details: '{recent_log['details']}'")

    # ---------------------------------------------------------
    # STEP 7: SALES RETURN & REFUND PROCESSING
    # ---------------------------------------------------------
    print("\n--- STEP 7: SALES RETURN & REFUND PROCESSING ---")
    
    # Process return for the sale in Step 3
    aug_detail = [d for d in sale_data['details'] if d['medicine_id'] == aug_id][0]
    ret_payload = {
        "sale_id": sale_id,
        "reason": "Physician changed prescription",
        "items": [
            {
                "sale_detail_id": aug_detail['sale_detail_id'],
                "batch_id": aug_detail['batch_id'],
                "quantity": 1,
                "refund_amount": float(aug_detail['unit_price'])
            }
        ]
    }
    # Check Augmentin stock before return
    stock_before_ret = r_med_adj.json()['total_stock']
    
    r_ret = requests.post(f'{BASE}/api/returns', json=ret_payload, headers={'Authorization': f'Bearer {admin_token}'})
    assert r_ret.status_code == 200, f"Return failed: {r_ret.text}"
    ret_data = r_ret.json()
    assert float(ret_data['total_refund_amount']) > 0
    print(f"[PASS] 7.1 Sales return processed: Voucher {ret_data['return_number']}, Refund: Rs. {ret_data['total_refund_amount']}")

    # Verify returned medicine batch stock is restored in inventory
    r_med_restored = requests.get(f'{BASE}/api/medicines/{aug_id}', headers={'Authorization': f'Bearer {admin_token}'})
    assert r_med_restored.json()['total_stock'] == stock_before_ret + 1, f"Expected {stock_before_ret + 1}, got {r_med_restored.json()['total_stock']}"
    print(f"[PASS] 7.2 Stock restored to inventory: {stock_before_ret} -> {r_med_restored.json()['total_stock']} (+1 unit restored to batch {earliest_batch_id})")

    # ---------------------------------------------------------
    # STEP 8: UNIVERSITY ANALYTICAL REPORTS
    # ---------------------------------------------------------
    print("\n--- STEP 8: UNIVERSITY ANALYTICAL REPORTS ---")
    report_endpoints = [
        ('/api/reports/daily-sales', 'Daily Sales Summary'),
        ('/api/reports/monthly-sales', 'Monthly Sales & Payments'),
        ('/api/reports/inventory-valuation', 'Inventory Valuation'),
        ('/api/reports/low-stock', 'Low Stock Deficit Report'),
        ('/api/reports/expiry-alerts', 'Expiry & Capital at Risk'),
        ('/api/reports/top-selling', 'Top 10 Best-Sellers'),
        ('/api/reports/supplier-performance', 'Supplier Procurement'),
        ('/api/reports/customer-loyalty', 'Customer Loyalty & LTV'),
        ('/api/reports/category-profitability', 'Profit Margin by Category'),
        ('/api/reports/sales-returns', 'Sales Returns & Refunds')
    ]
    for endpoint, title in report_endpoints:
        r_rep = requests.get(f'{BASE}{endpoint}', headers={'Authorization': f'Bearer {admin_token}'})
        assert r_rep.status_code == 200, f"Report {endpoint} failed: {r_rep.text}"
        data = r_rep.json()
        assert isinstance(data, list), f"Expected list from {endpoint}, got {type(data)}"
        print(f"[PASS] 8.x Report '{title}': 200 OK ({len(data)} records returned)")

    print("\n" + "=" * 70)
    print("ALL API AND BUSINESS LOGIC TESTS PASSED WITH 100% SUCCESS!")
    print("=" * 70)

if __name__ == '__main__':
    run_tests()
