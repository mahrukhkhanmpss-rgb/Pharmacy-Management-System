import pytest
from fastapi.testclient import TestClient
from app.main import app
from datetime import date, timedelta
from decimal import Decimal

client = TestClient(app)

@pytest.fixture(scope="module")
def admin_token():
    res = client.post("/api/auth/json-login", json={"username": "admin", "password": "admin123"})
    assert res.status_code == 200
    return res.json()["access_token"]

@pytest.fixture(scope="module")
def staff_token():
    res = client.post("/api/auth/json-login", json={"username": "adeena", "password": "staff123"})
    assert res.status_code == 200
    return res.json()["access_token"]

# 1. Test Authentication
def test_login_success(admin_token):
    assert admin_token is not None

def test_login_invalid_credentials():
    res = client.post("/api/auth/json-login", json={"username": "admin", "password": "wrongpassword"})
    assert res.status_code == 401

def test_get_current_user_profile(admin_token):
    res = client.get("/api/auth/me", headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    assert res.json()["username"] == "admin"
    assert res.json()["role"] == "Admin"

# 2. Test Medicine Catalog CRUD & Price Validation
def test_get_medicines(admin_token):
    res = client.get("/api/medicines", headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    assert len(res.json()) >= 10

def test_medicine_price_constraint_validation(admin_token):
    # Selling price cannot be less than purchase price
    invalid_med = {
        "sku": "TEST-FAIL-01",
        "barcode": "999900000001",
        "name": "Invalid Price Drug",
        "generic_name": "Test Molecule",
        "category_id": 1,
        "dosage_form": "Tablet",
        "strength": "100mg",
        "unit_of_measure": "Box",
        "purchase_price": 500.00,
        "selling_price": 300.00, # INVALID!
        "reorder_level": 10
    }
    res = client.post("/api/medicines", json=invalid_med, headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 400
    assert "Selling price must be greater than or equal to purchase price" in res.json()["detail"]

def test_barcode_lookup(admin_token):
    res = client.get("/api/medicines/barcode/890100100001", headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    assert res.json()["sku"] == "MED-AUG-625"
    assert len(res.json()["batches"]) >= 1

# 3. Test Supplier Management
def test_suppliers_list_and_performance(admin_token):
    res = client.get("/api/suppliers", headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    assert len(res.json()) >= 5

    # Check supplier performance endpoint
    perf = client.get("/api/suppliers/1/performance", headers={"Authorization": f"Bearer {admin_token}"})
    assert perf.status_code == 200
    assert "total_orders" in perf.json()
    assert "total_spend" in perf.json()

# 4. Test Customer Loyalty & Points
def test_customer_creation_and_loyalty(admin_token):
    import time
    unique_phone = f"03{int(time.time())}"[-11:]
    new_customer = {
        "name": "Test Patient",
        "phone": unique_phone,
        "email": f"test_{int(time.time())}@example.com",
        "address": "Defence View, Karachi"
    }
    res = client.post("/api/customers", json=new_customer, headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    cust_id = res.json()["customer_id"]

    # Check loyalty history
    history = client.get(f"/api/customers/{cust_id}/loyalty-history", headers={"Authorization": f"Bearer {admin_token}"})
    assert history.status_code == 200
    assert history.json()["active_points"] == 0

# 5. Test Purchase Order & Automatic Batch Creation
def test_create_purchase_order_flow(admin_token):
    import time
    future_exp = (date.today() + timedelta(days=500)).isoformat()
    unique_batch = f"TBATCH-{int(time.time() * 1000)}"
    unique_inv = f"PINV-{int(time.time() * 1000)}"

    purchase_payload = {
        "supplier_id": 1,
        "invoice_number": unique_inv,
        "notes": "Automated procurement integration test",
        "items": [
            {
                "medicine_id": 1,
                "batch_number": unique_batch,
                "expiry_date": future_exp,
                "quantity": 50,
                "purchase_price": 280.00
            }
        ]
    }
    res = client.post("/api/purchases", json=purchase_payload, headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    assert res.json()["invoice_number"] == unique_inv
    assert len(res.json()["details"]) == 1

# 6. Test Point of Sale (POS) with FEFO Batch Deduction
def test_pos_checkout_with_fefo(admin_token):
    # Customer 1 purchases 2 units of medicine 1 (Augmentin)
    checkout_payload = {
        "customer_id": 1,
        "payment_method": "Cash",
        "discount_amount": 0.00,
        "tax_amount": 0.00,
        "paid_amount": 2000.00,
        "notes": "POS Checkout automated test",
        "redeem_loyalty_points": 0,
        "items": [
            {
                "medicine_id": 1,
                "quantity": 2
            }
        ]
    }
    res = client.post("/api/sales/checkout", json=checkout_payload, headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    data = res.json()
    assert "invoice_number" in data
    assert data["status"] == "Completed"
    assert len(data["details"]) >= 1
    # Check that paid amount and change are calculated properly
    assert float(data["paid_amount"]) == 2000.00
    assert float(data["change_amount"]) >= 0

def test_pos_insufficient_stock_rejection(admin_token):
    # Requesting 99999 units must be blocked
    checkout_payload = {
        "payment_method": "Cash",
        "paid_amount": 500000.00,
        "items": [
            {
                "medicine_id": 1,
                "quantity": 99999
            }
        ]
    }
    res = client.post("/api/sales/checkout", json=checkout_payload, headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 400
    assert "Insufficient non-expired stock" in res.json()["detail"]

# 7. Test Stock Adjustments (Audit)
def test_stock_adjustment(admin_token):
    # Adjust 1 unit
    adj_payload = {
        "batch_id": 1,
        "medicine_id": 1,
        "change_type": "AUDIT",
        "quantity": -1,
        "reason": "Damaged bottle observed during QA review"
    }
    res = client.post("/api/medicines/adjust-stock", json=adj_payload, headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    assert res.json()["change_type"] == "AUDIT"

# 8. Test Expiry & Low Stock Alerts
def test_inventory_alerts(admin_token):
    low_stock = client.get("/api/medicines/alerts/low-stock", headers={"Authorization": f"Bearer {admin_token}"})
    assert low_stock.status_code == 200
    assert isinstance(low_stock.json(), list)

    expiry = client.get("/api/medicines/alerts/expiry", headers={"Authorization": f"Bearer {admin_token}"})
    assert expiry.status_code == 200
    assert isinstance(expiry.json(), list)

# 9. Test Reporting Queries
def test_reporting_endpoints():
    daily = client.get("/api/reports/daily-sales")
    assert daily.status_code == 200
    assert isinstance(daily.json(), list)

    valuation = client.get("/api/reports/inventory-valuation")
    assert valuation.status_code == 200
    assert len(valuation.json()) > 0

    top_selling = client.get("/api/reports/top-selling")
    assert top_selling.status_code == 200
    assert isinstance(top_selling.json(), list)

    margin = client.get("/api/reports/category-profitability")
    assert margin.status_code == 200
    assert len(margin.json()) > 0
