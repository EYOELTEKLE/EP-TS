from fastapi import Header, HTTPException, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User

def require_role(allowed_role: str):
    def role_checker(authorization: str = Header(None), db: Session = Depends(get_db)):
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Missing or invalid token")
        
        username = authorization.split("Bearer ")[1]
        user = db.query(User).filter(User.username == username).first()
        
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
            
        if user.role != allowed_role and user.role != "admin": # Admins bypass lower restrictions
            raise HTTPException(status_code=403, detail="Insufficient operational permissions")
            
        return user
    return role_checker
