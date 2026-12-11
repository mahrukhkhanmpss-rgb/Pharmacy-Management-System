from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime, date
from decimal import Decimal

# --- AUTH SCHEMAS ---
class LoginRequest(BaseModel):
    username: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    username: str
    full_name: str
    role: str

class TokenData(BaseModel):
    username: Optional[str] = None
    role: Optional[str] = None

class UserBase(BaseModel):
    username: str
    full_name: str
    email: EmailStr
    phone: Optional[str] = None
    role: str = "Staff"
    is_active: bool = True

class UserCreate(UserBase):
    password: str

class UserResponse(UserBase):
    user_id: int
    created_at: datetime
    last_login: Optional[datetime] = None

    class Config:
        from_attributes = True

# --- CATEGORY SCHEMAS ---
class CategoryBase(BaseModel):
    name: str
    description: Optional[str] = None

class CategoryCreate(CategoryBase):
    pass

class CategoryResponse(CategoryBase):
    category_id: int
    created_at: datetime

    class Config:
        from_attributes = True

# --- SUPPLIER SCHEMAS ---
class SupplierBase(BaseModel):
    name: str
    contact_person: Optional[str] = None
    phone: str
    email: EmailStr
    address: Optional[str] = None
    city: Optional[str] = "Karachi"
    tax_number: Optional[str] = None
    payment_terms: str = "Net 30"
    is_active: bool = True

class SupplierCreate(SupplierBase):
    pass

class SupplierResponse(SupplierBase):
    supplier_id: int
    created_at: datetime

    class Config:
        from_attributes = True

# --- BATCH SCHEMAS ---
class BatchBase(BaseModel):
    batch_number: str
    expiry_date: date
    initial_quantity: int
    current_quantity: int
    purchase_price: Decimal
    selling_price: Decimal
    is_active: bool = True

class BatchCreate(BaseModel):
    batch_number: str
    expiry_date: date
    initial_quantity: int
    purchase_price: Decimal
    selling_price: Decimal

class BatchResponse(BatchBase):
    batch_id: int
    medicine_id: int
    created_at: datetime

    class Config:
        from_attributes = True

# --- MEDICINE SCHEMAS ---
class MedicineBase(BaseModel):
    sku: str
    barcode: str
    name: str
    generic_name: str
    category_id: int
    dosage_form: str
    strength: str
    unit_of_measure: str = "Piece"
    purchase_price: Decimal
    selling_price: Decimal
    reorder_level: int = 10
    is_prescription_required: bool = False
    storage_temperature: str = "Room Temperature (15-25 C)"
    is_active: bool = True

class MedicineCreate(MedicineBase):
    initial_stock: Optional[int] = 0
    batch_number: Optional[str] = None
    expiry_date: Optional[date] = None

class MedicineUpdate(BaseModel):
    name: Optional[str] = None
    generic_name: Optional[str] = None
    category_id: Optional[int] = None
    dosage_form: Optional[str] = None
    strength: Optional[str] = None
    unit_of_measure: Optional[str] = None
    purchase_price: Optional[Decimal] = None
    selling_price: Optional[Decimal] = None
    reorder_level: Optional[int] = None
    is_prescription_required: Optional[bool] = None
    storage_temperature: Optional[str] = None
    is_active: Optional[bool] = None

class MedicineResponse(MedicineBase):
    medicine_id: int
    total_stock: int
    created_at: datetime
    updated_at: datetime
    category_name: Optional[str] = None

    class Config:
        from_attributes = True

class MedicineDetailResponse(MedicineResponse):
    batches: List[BatchResponse] = []

# --- CUSTOMER SCHEMAS ---
class CustomerBase(BaseModel):
    name: str
    phone: str
    email: Optional[EmailStr] = None
    address: Optional[str] = None

class CustomerCreate(CustomerBase):
    pass

class CustomerResponse(CustomerBase):
    customer_id: int
    loyalty_points: int
    total_spent: Decimal
    created_at: datetime

    class Config:
        from_attributes = True

class LoyaltyRedeemRequest(BaseModel):
    customer_id: int
    points_to_redeem: int

# --- PURCHASE SCHEMAS ---
class PurchaseItemCreate(BaseModel):
    medicine_id: int
    batch_number: str
    expiry_date: date
    quantity: int
    purchase_price: Decimal

class PurchaseCreate(BaseModel):
    supplier_id: int
    invoice_number: str
    purchase_date: Optional[datetime] = None
    notes: Optional[str] = None
    items: List[PurchaseItemCreate]

class PurchaseDetailResponse(BaseModel):
    purchase_detail_id: int
    medicine_id: int
    medicine_name: Optional[str] = None
    batch_number: str
    expiry_date: date
    quantity: int
    purchase_price: Decimal
    subtotal: Decimal

    class Config:
        from_attributes = True

class PurchaseResponse(BaseModel):
    purchase_id: int
    invoice_number: str
    supplier_id: int
    supplier_name: Optional[str] = None
    user_id: int
    user_name: Optional[str] = None
    purchase_date: datetime
    total_amount: Decimal
    status: str
    notes: Optional[str] = None
    details: List[PurchaseDetailResponse] = []

    class Config:
        from_attributes = True

# --- SALES & POS SCHEMAS ---
class CartItem(BaseModel):
    medicine_id: int
    quantity: int
    unit_price: Optional[Decimal] = None
    batch_id: Optional[int] = None # Optional override, otherwise FEFO selected

class SaleCheckoutRequest(BaseModel):
    customer_id: Optional[int] = None
    payment_method: str = "Cash" # Cash, Card, Online, LoyaltyPoints
    discount_amount: Decimal = Decimal("0.00")
    tax_amount: Decimal = Decimal("0.00")
    paid_amount: Decimal
    notes: Optional[str] = None
    redeem_loyalty_points: Optional[int] = 0
    items: List[CartItem]

class SaleDetailResponse(BaseModel):
    sale_detail_id: int
    medicine_id: int
    medicine_name: Optional[str] = None
    batch_id: int
    batch_number: Optional[str] = None
    quantity: int
    unit_price: Decimal
    subtotal: Decimal

    class Config:
        from_attributes = True

class SaleResponse(BaseModel):
    sale_id: int
    invoice_number: str
    customer_id: Optional[int] = None
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None
    user_id: int
    cashier_name: Optional[str] = None
    sale_date: datetime
    subtotal: Decimal
    discount_amount: Decimal
    tax_amount: Decimal
    total_amount: Decimal
    paid_amount: Decimal
    change_amount: Decimal
    payment_method: str
    status: str
    notes: Optional[str] = None
    details: List[SaleDetailResponse] = []

    class Config:
        from_attributes = True

# --- RETURNS SCHEMAS ---
class ReturnItemCreate(BaseModel):
    sale_detail_id: int
    batch_id: int
    quantity: int
    refund_amount: Decimal

class SaleReturnCreate(BaseModel):
    sale_id: int
    reason: str
    items: List[ReturnItemCreate]

class SaleReturnResponse(BaseModel):
    return_id: int
    return_number: str
    sale_id: int
    sale_invoice: Optional[str] = None
    return_date: datetime
    total_refund_amount: Decimal
    reason: str
    processed_by: Optional[str] = None

    class Config:
        from_attributes = True

# --- STOCK ADJUSTMENT ---
class StockAdjustmentCreate(BaseModel):
    batch_id: int
    medicine_id: int
    change_type: str # DAMAGE, EXPIRED, CORRECTION, AUDIT
    quantity: int # can be negative or positive
    reason: str

class StockAdjustmentResponse(BaseModel):
    adjustment_id: int
    batch_id: int
    medicine_id: int
    medicine_name: Optional[str] = None
    change_type: str
    quantity: int
    reason: str
    created_at: datetime
    user_name: Optional[str] = None

    class Config:
        from_attributes = True

# --- ACTIVITY LOGS ---
class ActivityLogResponse(BaseModel):
    log_id: int
    user_id: Optional[int] = None
    user_name: Optional[str] = None
    action: str
    entity: str
    entity_id: Optional[str] = None
    details: Optional[str] = None
    ip_address: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

# --- DASHBOARD STATS ---
class DashboardStats(BaseModel):
    total_medicines: int
    total_stock_units: int
    total_customers: int
    total_suppliers: int
    today_sales_revenue: Decimal
    today_sales_invoices: int
    month_sales_revenue: Decimal
    total_purchases_amount: Decimal
    estimated_monthly_profit: Decimal
    low_stock_medicines_count: int
    expired_medicines_count: int
    near_expiry_batches_count: int
