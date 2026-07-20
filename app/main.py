# app/main.py
from fastapi import FastAPI, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.db import Base, engine, SessionLocal
from app.routers import auth, properties

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Zero Deposit CRM API")

app.include_router(auth.router)
app.include_router(properties.router)

@app.get("/")
def root():
    return {
        "message": "Zero Deposit CRM API is live",
        "docs": "/docs",
        "health": "/health",
        "db health": "/health/db",
    }

@app.get("/health")
def health():
    """Liveness check — confirms the process is up and serving requests."""
    return {"status": "ok"}


@app.get("/health/db")
def health_db():
    """Readiness check — confirms the API can actually reach the database."""
    try:
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        db.close()
        return {"status": "ok", "database": "reachable"}
    except OperationalError:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "error", "database": "unreachable"},
        )