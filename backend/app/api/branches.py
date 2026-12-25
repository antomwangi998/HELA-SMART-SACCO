"""Branch setup endpoints."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.dependencies import require_roles
from app.database import get_db
from app.models.branch import Branch
from app.models.user import User
from app.schemas.catalogue import BranchCreate, BranchOut, BranchUpdate
from app.services.audit import record_audit

router = APIRouter(prefix="/branches", tags=["branches"])

@router.post("", response_model=BranchOut, status_code=201)
def create_branch(payload: BranchCreate, db: Session = Depends(get_db), actor: User = Depends(require_roles("super_admin", "admin"))):
    code = payload.code.upper()
    if db.scalar(select(Branch).where(Branch.code == code)):
        raise HTTPException(status_code=409, detail="Branch code already exists")
    if payload.is_head_office and db.scalar(select(Branch).where(Branch.is_head_office.is_(True), Branch.is_active.is_(True))):
        raise HTTPException(status_code=409, detail="An active head office already exists")
    branch = Branch(code=code, name=payload.name.strip(), county=payload.county, location=payload.location, phone=payload.phone, email=payload.email, is_head_office=payload.is_head_office)
    db.add(branch)
    db.flush()
    record_audit(db, actor.id, "branch.created", "branch", branch.id, {"code": code})
    db.commit()
    db.refresh(branch)
    return branch

@router.get("", response_model=list[BranchOut])
def list_branches(db: Session = Depends(get_db), actor: User = Depends(require_roles("super_admin", "admin", "manager", "branch_manager", "auditor"))):
    stmt = select(Branch).order_by(Branch.name)
    if actor.role == "branch_manager":
        stmt = stmt.where(Branch.id == actor.branch_id)
    return db.scalars(stmt).all()

@router.post("/{branch_id}/deactivate", response_model=BranchOut)
def deactivate_branch(branch_id: str, db: Session = Depends(get_db), actor: User = Depends(require_roles("super_admin", "admin"))):
    branch = db.get(Branch, branch_id)
    if not branch:
        raise HTTPException(status_code=404, detail="Branch not found")
    branch.is_active = False
    record_audit(db, actor.id, "branch.deactivated", "branch", branch.id)
    db.commit()
    db.refresh(branch)
    return branch

@router.patch("/{branch_id}", response_model=BranchOut)
def update_branch(branch_id: str, payload: BranchUpdate, db: Session = Depends(get_db), actor: User = Depends(require_roles("super_admin", "admin"))):
    branch = db.get(Branch, branch_id)
    if not branch:
        raise HTTPException(status_code=404, detail="Branch not found")
    updates = payload.model_dump(exclude_unset=True)
    if updates.get("is_head_office"):
        existing = db.scalar(select(Branch).where(Branch.id != branch.id, Branch.is_head_office.is_(True), Branch.is_active.is_(True)))
        if existing:
            raise HTTPException(status_code=409, detail="An active head office already exists")
    for field, value in updates.items():
        setattr(branch, field, value)
    record_audit(db, actor.id, "branch.updated", "branch", branch.id, updates)
    db.commit()
    db.refresh(branch)
    return branch


@router.post("/{branch_id}/reactivate", response_model=BranchOut)
def reactivate_branch(branch_id: str, db: Session = Depends(get_db), actor: User = Depends(require_roles("super_admin", "admin"))):
    branch = db.get(Branch, branch_id)
    if not branch:
        raise HTTPException(status_code=404, detail="Branch not found")
    branch.is_active = True
    record_audit(db, actor.id, "branch.reactivated", "branch", branch.id)
    db.commit()
    db.refresh(branch)
    return branch
