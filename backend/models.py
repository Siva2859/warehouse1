from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.orm import relationship
from .database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    first_name = Column(String(100), nullable=False, default="")
    last_name = Column(String(100), nullable=False, default="")
    username = Column(String(100), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(50), default="OPERATOR", nullable=False) # ADMIN, MANAGER, OPERATOR, VIEWER
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)

    # Notification preferences
    notification_critical_stockout = Column(Boolean, default=True, nullable=False)
    notification_orders_at_risk = Column(Boolean, default=True, nullable=False)
    notification_exception_alerts = Column(Boolean, default=True, nullable=False)
    notification_daily_summary = Column(Boolean, default=False, nullable=False)

    # Relationships
    inventory_transactions = relationship("InventoryTransaction", back_populates="user")


class Inventory(Base):
    __tablename__ = "inventory"

    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String(50), unique=True, index=True, nullable=False)
    product_name = Column(String(150), nullable=False)
    category = Column(String(100), nullable=False)
    location = Column(String(50), nullable=False)  # e.g., 'A-01', 'B-04'
    stock = Column(Integer, default=0, nullable=False)
    reserved = Column(Integer, default=0, nullable=False)
    reorder_level = Column(Integer, default=10, nullable=False)
    reorder_quantity = Column(Integer, default=20, nullable=False)
    price = Column(Float, default=0.0, nullable=False)
    status = Column(String(30), default="HEALTHY", nullable=False) # HEALTHY, LOW_STOCK, OUT_OF_STOCK
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    order_items = relationship("OrderItem", back_populates="inventory")
    exceptions = relationship("WarehouseException", back_populates="inventory")
    transactions = relationship("InventoryTransaction", back_populates="inventory", cascade="all, delete-orphan")

    @property
    def available_stock(self) -> int:
        return max(0, self.stock - self.reserved)

    def calculate_status(self) -> str:
        avail = self.available_stock
        if avail == 0 and self.stock == 0:
            return "OUT_OF_STOCK"
        elif avail <= self.reorder_level or self.stock <= self.reorder_level:
            return "LOW_STOCK"
        return "HEALTHY"


class InventoryTransaction(Base):
    __tablename__ = "inventory_transactions"

    id = Column(Integer, primary_key=True, index=True)
    inventory_id = Column(Integer, ForeignKey("inventory.id"), nullable=False)
    sku = Column(String(50), index=True, nullable=False)
    transaction_type = Column(String(50), nullable=False) # STOCK_IN, RESERVED, ALLOCATED, RELEASED, DISPATCHED, REPLENISHED, ADJUSTMENT, DAMAGED, BUFFER_REPLACEMENT, RETURNED
    quantity_change = Column(Integer, nullable=False)
    stock_before = Column(Integer, nullable=False)
    stock_after = Column(Integer, nullable=False)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    reason = Column(Text, nullable=True)

    # Relationships
    inventory = relationship("Inventory", back_populates="transactions")
    order = relationship("Order", back_populates="transactions")
    user = relationship("User", back_populates="inventory_transactions")


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    order_number = Column(String(50), unique=True, index=True, nullable=False)
    customer_name = Column(String(150), nullable=False)
    priority = Column(String(30), default="NORMAL", nullable=False) # URGENT, HIGH, NORMAL, LOW
    status = Column(String(40), default="CREATED", nullable=False)
    # Statuses: CREATED, ALLOCATED, PARTIALLY_ALLOCATED, PICKING, PACKING, QUALITY_CHECK, READY_FOR_DISPATCH, DISPATCHED, COMPLETED, AT_RISK, ON_HOLD
    due_date = Column(DateTime, nullable=False)
    total_amount = Column(Float, default=0.0, nullable=False)
    priority_score = Column(Integer, default=0)
    priority_reason = Column(String(255), default="")
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    exceptions = relationship("WarehouseException", back_populates="order")
    transactions = relationship("InventoryTransaction", back_populates="order")


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    inventory_id = Column(Integer, ForeignKey("inventory.id"), nullable=False)
    quantity = Column(Integer, default=1, nullable=False)
    allocated_quantity = Column(Integer, default=0, nullable=False)

    # Relationships
    order = relationship("Order", back_populates="items")
    inventory = relationship("Inventory", back_populates="order_items")


class WarehouseException(Base):
    __tablename__ = "exceptions"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=True)
    inventory_id = Column(Integer, ForeignKey("inventory.id"), nullable=True)
    type = Column(String(50), nullable=False) # DAMAGED_ITEM, MISSING_ITEM, SHORTAGE, LOCATION_MISMATCH, QUALITY_FAILURE
    description = Column(Text, nullable=False)
    severity = Column(String(30), default="MEDIUM", nullable=False) # CRITICAL, HIGH, MEDIUM, LOW
    recommended_action = Column(Text, nullable=False)
    status = Column(String(30), default="OPEN", nullable=False) # OPEN, RESOLVED
    resolution_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)

    # Relationships
    order = relationship("Order", back_populates="exceptions")
    inventory = relationship("Inventory", back_populates="exceptions")


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True)
    action_type = Column(String(50), nullable=False) # ORDER_CREATED, ALLOCATION, STATUS_CHANGE, REPLENISHMENT, EXCEPTION_RAISED, EXCEPTION_RESOLVED, DISPATCH, DAMAGE_WRITEOFF, BUFFER_REPLACEMENT
    description = Column(Text, nullable=False)
    order_id = Column(Integer, nullable=True)
    inventory_id = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
