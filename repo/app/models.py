from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Float, JSON
from sqlalchemy.orm import relationship
from app.database import Base
from datetime import datetime

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, default="cashier")
    failed_login_count = Column(Integer, default=0)
    lockout_until = Column(DateTime, nullable=True)

class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True, index=True)
    barcode = Column(String, unique=True, index=True)
    pinyin_query = Column(String, index=True)
    name = Column(String)
    price = Column(Float)

class PromotionRule(Base):
    __tablename__ = "promotion_rules"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    priority = Column(Integer)
    rule_type = Column(String) # spend_and_save, buy_and_get
    criteria = Column(JSON) # e.g., {"spend": 100}

class Order(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True, index=True)
    status = Column(String, default="pending")
    created_at = Column(DateTime, default=datetime.utcnow)
    subtotal = Column(Float, default=0.0)
    discount = Column(Float, default=0.0)
    lines = relationship("OrderLine", back_populates="order")
    payments = relationship("PaymentRecord", back_populates="order")

class OrderLine(Base):
    __tablename__ = "order_lines"
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"))
    product_id = Column(Integer, ForeignKey("products.id"))
    quantity = Column(Integer)
    price = Column(Float)
    order = relationship("Order", back_populates="lines")

class PaymentRecord(Base):
    __tablename__ = "payment_records"
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"))
    method = Column(String) # cash, bank, stored_value
    amount = Column(Float)
    order = relationship("Order", back_populates="payments")

class AfterSalesOrder(Base):
    __tablename__ = "after_sales_orders"
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"))
    type = Column(String) # refund, exchange, reverse_settlement
    idempotency_key = Column(String, unique=True)
    refund_amount = Column(Float, default=0.0)

class Project(Base):
    __tablename__ = "projects"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    status = Column(String) # draft, submitted, approved, rejected
    versions = relationship("ProjectVersion", back_populates="project")

class ProjectVersion(Base):
    __tablename__ = "project_versions"
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"))
    version = Column(Integer)
    diff_summary = Column(JSON)
    project = relationship("Project", back_populates="versions")

class Attachment(Base):
    __tablename__ = "attachments"
    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String)
    fingerprint = Column(String) # sha256
    file_size = Column(Integer)
    url = Column(String)

class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True, index=True)
    event_type = Column(String)
    object_id = Column(String, index=True)
    content = Column(String)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, index=True)
    action = Column(String)
    user_id = Column(Integer, ForeignKey("users.id"))
    timestamp = Column(DateTime, default=datetime.utcnow)

class FeatureValue(Base):
    __tablename__ = "feature_values"
    id = Column(Integer, primary_key=True, index=True)
    metric_name = Column(String)
    value = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)
