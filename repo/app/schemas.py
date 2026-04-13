from pydantic import BaseModel
from typing import List, Optional, Any, Dict
from datetime import datetime

class UserBase(BaseModel):
    username: str

class UserCreate(UserBase):
    password: str
    role: str = "cashier"

class UserRoleUpdate(BaseModel):
    role: str

class UserResponse(UserBase):
    id: int
    role: str
    class Config:
        from_attributes = True

class ProductBase(BaseModel):
    barcode: str
    name: str
    price: float

class ProductResponse(ProductBase):
    id: int
    pinyin_query: Optional[str] = None
    class Config:
        from_attributes = True

class OrderLineBase(BaseModel):
    product_id: int
    quantity: int

class OrderDraftCreate(BaseModel):
    lines: List[OrderLineBase]

class OrderResponse(BaseModel):
    id: int
    status: str
    subtotal: float
    discount: float
    class Config:
        from_attributes = True

class PaymentCreate(BaseModel):
    method: str
    amount: float

class PaymentResponse(BaseModel):
    id: int
    order_id: int
    method: str
    amount: float
    class Config:
        from_attributes = True

class RefundRequest(BaseModel):
    origin_order_id: int
    idempotency_key: str
    refund_amount: float

class RefundResponse(BaseModel):
    id: int
    order_id: int
    refund_amount: float
    class Config:
        from_attributes = True

class ProjectBase(BaseModel):
    name: str

class ProjectResponse(ProjectBase):
    id: int
    status: str
    class Config:
        from_attributes = True

class FeatureValueBase(BaseModel):
    metric_name: str
    value: float

class NotificationCreate(BaseModel):
    event_type: str
    object_id: str
    content: str

class NotificationResponse(BaseModel):
    id: int
    event_type: str
    object_id: str
    content: str
    is_read: bool
    class Config:
        from_attributes = True

class PromotionRuleBase(BaseModel):
    name: str
    priority: int
    rule_type: str
    criteria: dict

class PromotionRuleResponse(PromotionRuleBase):
    id: int
    class Config:
        from_attributes = True

class AttachmentResponse(BaseModel):
    id: int
    filename: str
    fingerprint: str
    file_size: int
    url: str
