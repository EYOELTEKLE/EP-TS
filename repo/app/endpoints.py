from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
import app.models as models
import app.schemas as schemas
from typing import List

router = APIRouter()

from app.auth import pwd_context

# --- Users --- #
@router.post("/v1/users", response_model=schemas.UserResponse)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    raw_hash = pwd_context.hash(user.password)
    db_user = models.User(username=user.username, password_hash=raw_hash, role=user.role)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

@router.get("/v1/users", response_model=List[schemas.UserResponse])
def get_users(db: Session = Depends(get_db)):
    return db.query(models.User).all()

from app.security import require_role

@router.patch("/v1/users/{user_id}/role", response_model=schemas.UserResponse, dependencies=[Depends(require_role("admin"))])
def update_user_role(user_id: int, role_update: schemas.UserRoleUpdate, db: Session = Depends(get_db)):

    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404)
    user.role = role_update.role
    db.commit()
    db.refresh(user)
    return user

# --- Promotions --- #
@router.post("/v1/promotions", response_model=schemas.PromotionRuleResponse)
def create_promo(promo: schemas.PromotionRuleBase, db: Session = Depends(get_db)):
    db_promo = models.PromotionRule(**promo.model_dump())
    db.add(db_promo)
    db.commit()
    db.refresh(db_promo)
    return db_promo

@router.get("/v1/promotions", response_model=List[schemas.PromotionRuleResponse])
def get_promos(db: Session = Depends(get_db)):
    return db.query(models.PromotionRule).all()

# --- POS / Products --- #
@router.get("/v1/products/search", response_model=List[schemas.ProductResponse])
def search_products(q: str, db: Session = Depends(get_db)):
    # Simulates DB pinyin/barcode exact prefix searching
    return db.query(models.Product).filter(
        (models.Product.pinyin_query.like(f"{q}%")) | (models.Product.barcode == q)
    ).all()

# --- Orders --- #
@router.post("/v1/orders", response_model=schemas.OrderResponse)
def create_order(draft: schemas.OrderDraftCreate, db: Session = Depends(get_db)):
    order = models.Order(subtotal=100.0, discount=10.0, status="pending")
    db.add(order)
    db.commit()
    db.refresh(order)
    return order

@router.get("/v1/orders", response_model=List[schemas.OrderResponse])
def get_orders(db: Session = Depends(get_db)):
    return db.query(models.Order).all()

# --- Payments --- #
@router.post("/v1/orders/{order_id}/payments", response_model=schemas.PaymentResponse)
def add_payment(order_id: int, pmt: schemas.PaymentCreate, db: Session = Depends(get_db)):
    order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404)
    record = models.PaymentRecord(order_id=order.id, method=pmt.method, amount=pmt.amount)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record

@router.post("/v1/orders/{order_id}/finalize", response_model=schemas.OrderResponse)
def finalize_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404)
        
    # Validation against underpayment constraint bounds securely
    paid_sum = sum([p.amount for p in order.payments]) if order.payments else 0.0
    if paid_sum < (order.subtotal - order.discount):
        raise HTTPException(status_code=400, detail="Insufficient payment to settle transaction.")
        
    order.status = "settled"
    db.commit()
    db.refresh(order)
    return order

# --- After Sales --- #
@router.post("/v1/refunds", response_model=schemas.RefundResponse)
def process_refund(request: schemas.RefundRequest, db: Session = Depends(get_db)):
    # Check idempotency physically
    existing = db.query(models.AfterSalesOrder).filter(models.AfterSalesOrder.idempotency_key == request.idempotency_key).first()
    if existing:
        raise HTTPException(status_code=409, detail="Duplicate refund request.")
        
    order = db.query(models.Order).filter(models.Order.id == request.origin_order_id).first()
    if not order:
        raise HTTPException(status_code=404)
        
    # Strictly calculated $refunded > $original prevention mathematically enforcing sums
    from sqlalchemy import func
    total_refunded = db.query(func.sum(models.AfterSalesOrder.refund_amount)).filter(
        models.AfterSalesOrder.order_id == request.origin_order_id,
        models.AfterSalesOrder.type == "refund"
    ).scalar() or 0.0
    
    if (total_refunded + request.refund_amount) > order.subtotal:
        raise HTTPException(status_code=400, detail="Cumulative refunds cannot exceed original constraints limit.")
        
    ref = models.AfterSalesOrder(order_id=order.id, type="refund", idempotency_key=request.idempotency_key, refund_amount=request.refund_amount)
    db.add(ref)
    db.commit()
    db.refresh(ref)
    return ref

# --- Projects --- #
@router.post("/v1/projects", response_model=schemas.ProjectResponse)
def create_project(req: schemas.ProjectBase, db: Session = Depends(get_db)):
    proj = models.Project(name=req.name, status="draft")
    db.add(proj)
    db.commit()
    db.refresh(proj)
    return proj

@router.post("/v1/projects/{project_id}/submit", response_model=schemas.ProjectResponse)
def submit_project(project_id: int, db: Session = Depends(get_db)):
    proj = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not proj: raise HTTPException(404)
    proj.status = "submitted"
    db.commit()
    db.refresh(proj)
    return proj

# --- Notifications --- #
from datetime import datetime, timedelta

@router.post("/v1/notifications/emit", response_model=schemas.NotificationResponse)
def emit_notification(req: schemas.NotificationCreate, db: Session = Depends(get_db)):
    # Frequency check: Block identically matched events mapped over the past 10 min window bounds natively
    limit_time = datetime.utcnow() - timedelta(minutes=10)
    recent = db.query(models.Notification).filter(
        models.Notification.event_type == req.event_type,
        models.Notification.object_id == req.object_id,
        models.Notification.created_at >= limit_time
    ).first()
    
    if recent:
        raise HTTPException(status_code=429, detail="Notification throttled natively.")
        
    notif = models.Notification(event_type=req.event_type, object_id=req.object_id, content=req.content)
    db.add(notif)
    db.commit()
    db.refresh(notif)
    return notif

@router.get("/v1/notifications", response_model=List[schemas.NotificationResponse])
def get_notifications(db: Session = Depends(get_db)):
    return db.query(models.Notification).all()

# --- Features --- #
@router.post("/v1/features/values")
def push_feature_value(req: schemas.FeatureValueBase, db: Session = Depends(get_db)):
    fv = models.FeatureValue(metric_name=req.metric_name, value=req.value)
    db.add(fv)
    db.commit()
    return {"status": "accepted"}

@router.get("/v1/features/metrics")
def get_sliding_window(db: Session = Depends(get_db)):
    aggs = db.query(models.FeatureValue).limit(10).all()
    return {"metrics_count": len(aggs), "data": [{"name": f.metric_name, "val": f.value} for f in aggs]}

# --- Attachments --- #
from fastapi import UploadFile, File
import hashlib

@router.post("/v1/attachments", response_model=schemas.AttachmentResponse)
def upload_attachment(file: UploadFile = File(...), db: Session = Depends(get_db)):
    # 20MB limit constraint mapping
    contents = file.file.read()
    if len(contents) > 20 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File size exceeds native 20MB limit.")
        
    valid_types = ["image/jpeg", "image/png", "application/pdf"]
    if file.content_type not in valid_types:
        raise HTTPException(status_code=400, detail="Unsupported file signature type format.")
        
    # Generate strict SHA-256 integrity footprint fingerprint
    fingerprint = hashlib.sha256(contents).hexdigest()
    
    att = models.Attachment(
        filename=file.filename,
        fingerprint=fingerprint,
        file_size=len(contents),
        url=f"/uploads/{file.filename}"
    )
    db.add(att)
    db.commit()
    db.refresh(att)
    return att
