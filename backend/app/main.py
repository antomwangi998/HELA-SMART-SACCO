"""HELA Smart Sacco API entry point."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import models  # noqa: F401
from app.api.auth import router as auth_router
from app.api.health import router as health_router
from app.api.members import router as members_router
from app.api.accounts import router as accounts_router
from app.api.transactions import router as transactions_router
from app.api.loans import router as loans_router
from app.api.branches import router as branches_router
from app.api.products import router as products_router
from app.api.staff import router as staff_router
from app.api.accounting import router as accounting_router
from app.api.mpesa import router as mpesa_router
from app.api.me import router as member_portal_router
from app.api.audit import router as audit_router
from app.core.config import settings
from app.services.startup import initialize_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Fail startup if the database cannot be initialized; do not serve a
    # partially configured financial application.
    initialize_database()
    yield


app = FastAPI(
    title=settings.app_name,
    description="Central API for HELA Smart Sacco web and Android applications.",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(health_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(members_router, prefix="/api")
app.include_router(accounts_router, prefix="/api")
app.include_router(transactions_router, prefix="/api")
app.include_router(loans_router, prefix="/api")
app.include_router(branches_router, prefix="/api")
app.include_router(products_router, prefix="/api")
app.include_router(staff_router, prefix="/api")
app.include_router(accounting_router, prefix="/api")
app.include_router(mpesa_router, prefix="/api")
app.include_router(member_portal_router, prefix="/api")
app.include_router(audit_router, prefix="/api")


@app.get("/", tags=["system"])
def root() -> dict:
    return {"name": settings.app_name, "status": "running", "docs": "/docs", "health": "/api/health"}
