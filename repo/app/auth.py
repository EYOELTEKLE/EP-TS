from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import datetime, timedelta
from passlib.context import CryptContext

from app.database import get_db
from app.models import User

router = APIRouter(prefix="/v1/auth", tags=["Auth"])

# Argon2 is configured as the hashing algorithm for strong constraints
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

class UserLogin(BaseModel):
    username: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str

@router.post("/login", response_model=TokenResponse)
def login(login_input: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == login_input.username).first()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Check 15-minute 5-attempt limit
    now = datetime.utcnow()
    if user.lockout_until and user.lockout_until > now:
        raise HTTPException(
            status_code=403, 
            detail=f"Account locked until {user.lockout_until.isoformat()} Z"
        )
    
    # Process password logic
    if not pwd_context.verify(login_input.password, user.password_hash):
        user.failed_login_count += 1
        
        # Engagement of 15 minute lockout constraint
        if user.failed_login_count >= 5:
            user.lockout_until = now + timedelta(minutes=15)
            
        db.commit()
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Success reset checks
    user.failed_login_count = 0
    user.lockout_until = None
    db.commit()
    
    return {"access_token": "mocked_jwt_token_for_validation", "token_type": "bearer"}
    
# Mock registration strictly for test scaffolding setup
class UserCreate(BaseModel):
    username: str
    password: str

@router.post("/register")
def register(input: UserCreate, db: Session = Depends(get_db)):
    raw_hash = pwd_context.hash(input.password)
    user = User(username=input.username, password_hash=raw_hash)
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"id": user.id, "username": user.username}
