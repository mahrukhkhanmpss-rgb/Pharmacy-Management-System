from datetime import datetime, date
from decimal import Decimal
from sqlalchemy import (
    Column, Integer, String, Boolean, Numeric, Date, DateTime, 
    ForeignKey, Text, CheckConstraint, UniqueConstraint
)
from sqlalchemy.orm import relationship
from app.database import Base

class User(Base):
    __tablename__ = "Users"

    user_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    phone = Column(String(20), nullable=True)
    role = Column(String(20), nullable=False, default="Staff")
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_login = Column(DateTime, nullable=True)

    purchases = relationship("Purchase", back_populates="user")
    sales = relationship("Sales", back_populates="user")
    activity_logs = relationship("ActivityLog", back_populates="user")


class Category(Base):
    __tablename__ = "Categories"

    category_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    medicines = relationship("Medicine", back_populates="category")


class Supplier(Base):
    __tablename__ = "Suppliers"

    supplier_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(150), nullable=False)
    contact_person = Column(String(100), nullable=True)
    phone = Column(String(20), nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    address = Column(String(255), nullable=True)
    city = Column(String(100), default="Karachi")
    tax_number = Column(String(50), nullable=True)
    payment_terms = Column(String(50), nullable=False, default="Net 30")
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    purchases = relationship("Purchase", back_populates="supplier")


class Medicine(Base):
    __tablename__ = "Medicines"
    __table_args__ = {'implicit_returning': False}

    medicine_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    sku = Column(String(50), unique=True, nullable=False)
    barcode = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(150), nullable=False, index=True)
    generic_name = Column(String(150), nullable=False)
    category_id = Column(Integer, ForeignKey("Categories.category_id"), nullable=False)
    dosage_form = Column(String(50), nullable=False)
    strength = Column(String(50), nullable=False)
    unit_of_measure = Column(String(20), nullable=False, default="Piece")
    purchase_price = Column(Numeric(18, 2), nullable=False)
    selling_price = Column(Numeric(18, 2), nullable=False)
    reorder_level = Column(Integer, nullable=False, default=10)
    total_stock = Column(Integer, nullable=False, default=0)
    is_prescription_required = Column(Boolean, nullable=False, default=False)
    storage_temperature = Column(String(50), default="Room Temperature (15-25 C)")
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    category = relationship("Category", back_populates="medicines")
    batches = relationship("MedicineBatch", back_populates="medicine")
    purchase_details = relationship("PurchaseDetail", back_populates="medicine")
    sale_details = relationship("SaleDetail", back_populates="medicine")


class Customer(Base):
    __tablename__ = "Customers"

    customer_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(150), nullable=False)
    phone = Column(String(20), unique=True, nullable=False, index=True)
    email = Column(String(100), nullable=True)
    address = Column(String(255), nullable=True)
    loyalty_points = Column(Integer, nullable=False, default=0)
    total_spent = Column(Numeric(18, 2), nullable=False, default=0.00)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    sales = relationship("Sales", back_populates="customer")
    loyalty_transactions = relationship("CustomerLoyaltyTransaction", back_populates="customer")


class Purchase(Base):
    __tablename__ = "Purchases"

    purchase_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    invoice_number = Column(String(50), unique=True, nullable=False)
    supplier_id = Column(Integer, ForeignKey("Suppliers.supplier_id"), nullable=False)
    user_id = Column(Integer, ForeignKey("Users.user_id"), nullable=False)
    purchase_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    total_amount = Column(Numeric(18, 2), nullable=False)
    status = Column(String(20), default="Received", nullable=False)
    notes = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    supplier = relationship("Supplier", back_populates="purchases")
    user = relationship("User", back_populates="purchases")
    details = relationship("PurchaseDetail", back_populates="purchase", cascade="all, delete-orphan")


class PurchaseDetail(Base):
    __tablename__ = "PurchaseDetails"

    purchase_detail_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    purchase_id = Column(Integer, ForeignKey("Purchases.purchase_id"), nullable=False)
    medicine_id = Column(Integer, ForeignKey("Medicines.medicine_id"), nullable=False)
    batch_number = Column(String(50), nullable=False)
    expiry_date = Column(Date, nullable=False)
    quantity = Column(Integer, nullable=False)
    purchase_price = Column(Numeric(18, 2), nullable=False)
    subtotal = Column(Numeric(18, 2), nullable=False)

    purchase = relationship("Purchase", back_populates="details")
    medicine = relationship("Medicine", back_populates="purchase_details")


class MedicineBatch(Base):
    __tablename__ = "MedicineBatches"
    __table_args__ = {'implicit_returning': False}

    batch_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    medicine_id = Column(Integer, ForeignKey("Medicines.medicine_id"), nullable=False)
    purchase_detail_id = Column(Integer, ForeignKey("PurchaseDetails.purchase_detail_id"), nullable=True)
    batch_number = Column(String(50), nullable=False)
    expiry_date = Column(Date, nullable=False)
    initial_quantity = Column(Integer, nullable=False)
    current_quantity = Column(Integer, nullable=False)
    purchase_price = Column(Numeric(18, 2), nullable=False)
    selling_price = Column(Numeric(18, 2), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    medicine = relationship("Medicine", back_populates="batches")
    sale_details = relationship("SaleDetail", back_populates="batch")


class Sales(Base):
    __tablename__ = "Sales"

    sale_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    invoice_number = Column(String(50), unique=True, nullable=False)
    customer_id = Column(Integer, ForeignKey("Customers.customer_id"), nullable=True)
    user_id = Column(Integer, ForeignKey("Users.user_id"), nullable=False)
    sale_date = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    subtotal = Column(Numeric(18, 2), nullable=False)
    discount_amount = Column(Numeric(18, 2), nullable=False, default=0.00)
    tax_amount = Column(Numeric(18, 2), nullable=False, default=0.00)
    total_amount = Column(Numeric(18, 2), nullable=False)
    paid_amount = Column(Numeric(18, 2), nullable=False)
    change_amount = Column(Numeric(18, 2), nullable=False, default=0.00)
    payment_method = Column(String(20), default="Cash", nullable=False)
    status = Column(String(20), default="Completed", nullable=False)
    notes = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    customer = relationship("Customer", back_populates="sales")
    user = relationship("User", back_populates="sales")
    details = relationship("SaleDetail", back_populates="sale", cascade="all, delete-orphan")
    returns = relationship("SalesReturn", back_populates="sale")


class SaleDetail(Base):
    __tablename__ = "SaleDetails"

    sale_detail_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    sale_id = Column(Integer, ForeignKey("Sales.sale_id"), nullable=False)
    medicine_id = Column(Integer, ForeignKey("Medicines.medicine_id"), nullable=False)
    batch_id = Column(Integer, ForeignKey("MedicineBatches.batch_id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(18, 2), nullable=False)
    subtotal = Column(Numeric(18, 2), nullable=False)

    sale = relationship("Sales", back_populates="details")
    medicine = relationship("Medicine", back_populates="sale_details")
    batch = relationship("MedicineBatch", back_populates="sale_details")


class SalesReturn(Base):
    __tablename__ = "SalesReturns"

    return_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    return_number = Column(String(50), unique=True, nullable=False)
    sale_id = Column(Integer, ForeignKey("Sales.sale_id"), nullable=False)
    user_id = Column(Integer, ForeignKey("Users.user_id"), nullable=False)
    return_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    total_refund_amount = Column(Numeric(18, 2), nullable=False)
    reason = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    sale = relationship("Sales", back_populates="returns")
    user = relationship("User")
    details = relationship("SalesReturnDetail", back_populates="sales_return", cascade="all, delete-orphan")


class SalesReturnDetail(Base):
    __tablename__ = "SalesReturnDetails"

    return_detail_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    return_id = Column(Integer, ForeignKey("SalesReturns.return_id"), nullable=False)
    sale_detail_id = Column(Integer, ForeignKey("SaleDetails.sale_detail_id"), nullable=False)
    batch_id = Column(Integer, ForeignKey("MedicineBatches.batch_id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    refund_amount = Column(Numeric(18, 2), nullable=False)

    sales_return = relationship("SalesReturn", back_populates="details")
    batch = relationship("MedicineBatch")


class CustomerLoyaltyTransaction(Base):
    __tablename__ = "CustomerLoyaltyTransactions"

    transaction_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    customer_id = Column(Integer, ForeignKey("Customers.customer_id"), nullable=False)
    sale_id = Column(Integer, ForeignKey("Sales.sale_id"), nullable=True)
    points_change = Column(Integer, nullable=False)
    transaction_type = Column(String(20), nullable=False)
    description = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    customer = relationship("Customer", back_populates="loyalty_transactions")


class StockAdjustment(Base):
    __tablename__ = "StockAdjustments"

    adjustment_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    batch_id = Column(Integer, ForeignKey("MedicineBatches.batch_id"), nullable=False)
    medicine_id = Column(Integer, ForeignKey("Medicines.medicine_id"), nullable=False)
    user_id = Column(Integer, ForeignKey("Users.user_id"), nullable=False)
    change_type = Column(String(20), nullable=False)
    quantity = Column(Integer, nullable=False)
    reason = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    batch = relationship("MedicineBatch")
    medicine = relationship("Medicine")
    user = relationship("User")


class ActivityLog(Base):
    __tablename__ = "ActivityLogs"

    log_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("Users.user_id"), nullable=True)
    action = Column(String(50), nullable=False)
    entity = Column(String(50), nullable=False)
    entity_id = Column(String(50), nullable=True)
    details = Column(Text, nullable=True)
    ip_address = Column(String(50), default="127.0.0.1")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="activity_logs")
