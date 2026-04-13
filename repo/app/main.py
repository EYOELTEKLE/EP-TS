from fastapi import FastAPI
from app.database import engine, Base
from app.auth import router as auth_router
from app.endpoints import router as domain_router

# Ensure DB architecture binds local structs explicitly 
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Offline Retail Operations API")

app.include_router(auth_router)
app.include_router(domain_router)

@app.get("/health")
def health_check():
    return {"status": "ok", "message": "Offline Docker Engine Functioning"}
