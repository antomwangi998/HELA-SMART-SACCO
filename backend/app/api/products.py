"""Financial product configuration endpoints."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.dependencies import require_roles
from app.database import get_db
from app.models.product import Product
from app.models.user import User
from app.schemas.catalogue import ProductCreate, ProductOut, ProductUpdate
from app.services.audit import record_audit

router = APIRouter(prefix="/products", tags=["products"])
ADMINS = ("super_admin", "admin", "manager")

@router.post("", response_model=ProductOut, status_code=201)
def create_product(payload: ProductCreate, db: Session = Depends(get_db), actor: User = Depends(require_roles(*ADMINS))):
    if payload.currency.upper() != "KES":
        raise HTTPException(status_code=422, detail="Only KES products are supported until foreign-exchange accounting is implemented")
    code = payload.product_code.upper()
    if db.scalar(select(Product).where(Product.product_code == code)):
        raise HTTPException(status_code=409, detail="Product code already exists")
    if payload.product_type == "loan":
        if payload.min_loan_amount_minor > payload.max_loan_amount_minor:
            raise HTTPException(status_code=422, detail="Minimum loan amount cannot exceed maximum")
        if payload.interest_method not in ("flat", "reducing_balance"):
            raise HTTPException(status_code=422, detail="Loan products must use flat or reducing_balance interest")
    product = Product(product_code=code, product_name=payload.product_name.strip(), product_type=payload.product_type, description=payload.description, currency=payload.currency.upper(), min_opening_balance_minor=payload.min_opening_balance_minor, interest_rate=payload.interest_rate, interest_method=payload.interest_method, min_loan_amount_minor=payload.min_loan_amount_minor, max_loan_amount_minor=payload.max_loan_amount_minor, max_term_months=payload.max_term_months)
    db.add(product)
    db.flush()
    record_audit(db, actor.id, "product.created", "product", product.id, {"product_code": code, "product_type": product.product_type})
    db.commit()
    db.refresh(product)
    return product

@router.get("", response_model=list[ProductOut])
def list_products(db: Session = Depends(get_db), actor: User = Depends(require_roles("super_admin", "admin", "manager", "branch_manager", "senior_loans_officer", "loans_officer", "senior_teller", "teller", "accountant", "field_officer", "credit_analyst", "auditor"))):
    return db.scalars(select(Product).where(Product.is_active.is_(True)).order_by(Product.product_name)).all()

@router.post("/{product_id}/deactivate", response_model=ProductOut)
def deactivate_product(product_id: str, db: Session = Depends(get_db), actor: User = Depends(require_roles(*ADMINS))):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    product.is_active = False
    record_audit(db, actor.id, "product.deactivated", "product", product.id)
    db.commit()
    db.refresh(product)
    return product

@router.patch("/{product_id}", response_model=ProductOut)
def update_product(product_id: str, payload: ProductUpdate, db: Session = Depends(get_db), actor: User = Depends(require_roles(*ADMINS))):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    updates = payload.model_dump(exclude_unset=True)
    if product.product_type == "loan":
        min_amount = updates.get("min_loan_amount_minor", product.min_loan_amount_minor)
        max_amount = updates.get("max_loan_amount_minor", product.max_loan_amount_minor)
        if min_amount > max_amount:
            raise HTTPException(status_code=422, detail="Minimum loan amount cannot exceed maximum")
        if updates.get("interest_method") not in (None, "flat", "reducing_balance"):
            raise HTTPException(status_code=422, detail="Loan products must use flat or reducing_balance interest")
    for field, value in updates.items():
        setattr(product, field, value)
    record_audit(db, actor.id, "product.updated", "product", product.id, updates)
    db.commit()
    db.refresh(product)
    return product


@router.post("/{product_id}/reactivate", response_model=ProductOut)
def reactivate_product(product_id: str, db: Session = Depends(get_db), actor: User = Depends(require_roles(*ADMINS))):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    product.is_active = True
    record_audit(db, actor.id, "product.reactivated", "product", product.id)
    db.commit()
    db.refresh(product)
    return product
