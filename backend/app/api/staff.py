"""Restricted staff account administration."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.dependencies import require_roles
from app.core.security import hash_password
from app.core.phone import normalize_ke_phone
from app.database import get_db
from app.models.branch import Branch
from app.models.user import HELA_ROLES, User
from app.schemas.auth import UserResponse
from app.schemas.catalogue import StaffCreate
from app.services.audit import record_audit

router = APIRouter(prefix="/staff", tags=["staff"])

@router.post("", response_model=UserResponse, status_code=201)
def create_staff(payload: StaffCreate, db: Session = Depends(get_db), actor: User = Depends(require_roles("super_admin", "admin"))):
    if payload.role not in HELA_ROLES or payload.role == "member":
        raise HTTPException(status_code=422, detail="Unsupported staff role; member login linking is handled separately")
    if payload.role == "super_admin" and actor.role != "super_admin":
        raise HTTPException(status_code=403, detail="Only a super administrator can create another super administrator")
    if db.scalar(select(User).where(User.username == payload.username.strip())):
        raise HTTPException(status_code=409, detail="Username already exists")
    if payload.email and db.scalar(select(User).where(User.email == payload.email.lower().strip())):
        raise HTTPException(status_code=409, detail="Email already exists")
    normalized_phone = normalize_ke_phone(payload.phone) if payload.phone else None
    if normalized_phone and db.scalar(select(User).where(User.phone == normalized_phone)):
        raise HTTPException(status_code=409, detail="Phone number already exists")
    if payload.branch_id and not db.get(Branch, payload.branch_id):
        raise HTTPException(status_code=404, detail="Branch not found")
    branch_required = payload.role in {"branch_manager", "senior_loans_officer", "loans_officer", "senior_teller", "teller", "accountant", "field_officer", "credit_analyst", "agent"}
    if branch_required and not payload.branch_id:
        raise HTTPException(status_code=422, detail="This role must be assigned to a branch")
    user = User(username=payload.username.strip(), full_name=payload.full_name.strip(), password_hash=hash_password(payload.password), role=payload.role, email=payload.email.lower().strip() if payload.email else None, phone=normalized_phone, branch_id=payload.branch_id)
    db.add(user)
    db.flush()
    record_audit(db, actor.id, "staff.created", "user", user.id, {"username": user.username, "role": user.role, "branch_id": user.branch_id})
    db.commit()
    db.refresh(user)
    return user

@router.get("", response_model=list[UserResponse])
def list_staff(db: Session = Depends(get_db), actor: User = Depends(require_roles("super_admin", "admin", "manager", "branch_manager"))):
    stmt = select(User).order_by(User.created_at.desc())
    if actor.role == "branch_manager":
        stmt = stmt.where(User.branch_id == actor.branch_id)
    return db.scalars(stmt).all()

@router.post("/{user_id}/deactivate", response_model=UserResponse)
def deactivate_staff(user_id: str, db: Session = Depends(get_db), actor: User = Depends(require_roles("super_admin", "admin"))):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Staff account not found")
    if user.id == actor.id:
        raise HTTPException(status_code=409, detail="You cannot deactivate your own account")
    if user.role == "super_admin" and actor.role != "super_admin":
        raise HTTPException(status_code=403, detail="Only a super administrator can deactivate another super administrator")
    user.is_active = False
    record_audit(db, actor.id, "staff.deactivated", "user", user.id)
    db.commit()
    db.refresh(user)
    return user
