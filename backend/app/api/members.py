"""Member onboarding, search and KYC review endpoints."""
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from app.api.dependencies import require_roles, assert_branch_access
from app.core.security import encrypt_pii, hash_pii
from app.core.phone import normalize_ke_phone
from app.core.security import hash_password
from app.schemas.operations import MemberPortalAccessCreate, MemberUpdate, MemberResubmit
from app.database import get_db
from app.models.branch import Branch
from app.models.member import Member
from app.models.user import User
from app.schemas.operations import MemberCreate, MemberOut
from app.services.audit import record_audit

router = APIRouter(prefix="/members", tags=["members"])
STAFF = ("super_admin", "admin", "manager", "branch_manager", "field_officer", "senior_teller", "teller", "accountant", "senior_loans_officer", "loans_officer", "credit_analyst")
REVIEWERS = ("super_admin", "admin", "manager", "branch_manager")


@router.post("", response_model=MemberOut, status_code=201)
def create_member(payload: MemberCreate, db: Session = Depends(get_db), actor: User = Depends(require_roles(*STAFF))):
    phone = normalize_ke_phone(payload.phone)
    if db.scalar(select(Member).where(Member.phone == phone, Member.deleted_at.is_(None))):
        raise HTTPException(status_code=409, detail="A member with this phone number already exists")
    if payload.id_number and db.scalar(select(Member).where(Member.id_number_hash == hash_pii(payload.id_number), Member.deleted_at.is_(None))):
        raise HTTPException(status_code=409, detail="A member with this ID number already exists")
    branch_id = payload.branch_id or actor.branch_id
    assert_branch_access(actor, branch_id)
    if branch_id and not db.get(Branch, branch_id):
        raise HTTPException(status_code=404, detail="Branch not found")
    member = Member(
        member_no=f"HELA-{uuid4().hex[:10].upper()}",
        branch_id=branch_id,
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
        other_names=payload.other_names,
        id_number=None,
        id_number_hash=hash_pii(payload.id_number) if payload.id_number else None,
        id_number_encrypted=encrypt_pii(payload.id_number) if payload.id_number else None,
        phone=phone,
        email=payload.email.lower().strip() if payload.email else None,
        date_of_birth=payload.date_of_birth,
        gender=payload.gender,
        county=payload.county,
        occupation=payload.occupation,
        employer=payload.employer,
        created_by=actor.id,
        kyc_status="pending",
    )
    db.add(member)
    db.flush()
    record_audit(db, actor.id, "member.created", "member", member.id, {"member_no": member.member_no})
    db.commit()
    db.refresh(member)
    return member


@router.get("", response_model=list[MemberOut])
def list_members(q: str | None = Query(default=None, max_length=100), status_filter: str | None = Query(default=None, alias="status"), limit: int = Query(default=50, ge=1, le=200), offset: int = Query(default=0, ge=0), db: Session = Depends(get_db), actor: User = Depends(require_roles(*STAFF))):
    stmt = select(Member).where(Member.deleted_at.is_(None))
    if q:
        term = f"%{q.strip()}%"
        stmt = stmt.where(or_(Member.member_no.ilike(term), Member.first_name.ilike(term), Member.last_name.ilike(term), (Member.first_name + " " + Member.last_name).ilike(term), Member.phone.ilike(term)))
    if actor.role in {"branch_manager", "senior_loans_officer", "loans_officer", "senior_teller", "teller", "accountant", "field_officer", "credit_analyst", "agent"}:
        stmt = stmt.where(Member.branch_id == actor.branch_id)
    if status_filter:
        stmt = stmt.where(Member.kyc_status == status_filter)
    return db.scalars(stmt.order_by(Member.created_at.desc()).offset(offset).limit(limit)).all()


@router.get("/{member_id}", response_model=MemberOut)
def get_member(member_id: str, db: Session = Depends(get_db), actor: User = Depends(require_roles(*STAFF))):
    member = db.get(Member, member_id)
    if not member or member.deleted_at:
        raise HTTPException(status_code=404, detail="Member not found")
    assert_branch_access(actor, member.branch_id)
    return member


@router.post("/{member_id}/kyc/approve", response_model=MemberOut)
def approve_member_kyc(member_id: str, db: Session = Depends(get_db), actor: User = Depends(require_roles(*REVIEWERS))):
    member = db.get(Member, member_id)
    if not member or member.deleted_at:
        raise HTTPException(status_code=404, detail="Member not found")
    assert_branch_access(actor, member.branch_id)
    if member.kyc_status == "approved":
        return member
    if member.kyc_status == "rejected":
        raise HTTPException(status_code=409, detail="Rejected KYC must be resubmitted before approval")
    member.kyc_status = "approved"
    member.kyc_score = max(member.kyc_score, 100)
    record_audit(db, actor.id, "member.kyc_approved", "member", member.id)
    db.commit()
    db.refresh(member)
    return member


@router.post("/{member_id}/kyc/reject", response_model=MemberOut)
def reject_member_kyc(member_id: str, reason: str = Query(min_length=5, max_length=240), db: Session = Depends(get_db), actor: User = Depends(require_roles(*REVIEWERS))):
    member = db.get(Member, member_id)
    if not member or member.deleted_at:
        raise HTTPException(status_code=404, detail="Member not found")
    assert_branch_access(actor, member.branch_id)
    if member.kyc_status == "approved":
        raise HTTPException(status_code=409, detail="Approved KYC cannot be rejected through this endpoint")
    member.kyc_status = "rejected"
    member.notes = (member.notes + "\n" if member.notes else "") + f"KYC rejected: {reason.strip()}"
    record_audit(db, actor.id, "member.kyc_rejected", "member", member.id, {"reason": reason.strip()})
    db.commit()
    db.refresh(member)
    return member


@router.post("/{member_id}/portal-access", status_code=201)
def create_member_portal_access(member_id: str, payload: MemberPortalAccessCreate, db: Session = Depends(get_db), actor: User = Depends(require_roles("super_admin", "admin", "manager", "branch_manager", "field_officer"))):
    member = db.get(Member, member_id)
    if not member or member.deleted_at:
        raise HTTPException(status_code=404, detail="Member not found")
    assert_branch_access(actor, member.branch_id)
    if member.user_id:
        raise HTTPException(status_code=409, detail="This member already has portal access")
    if not member.phone:
        raise HTTPException(status_code=409, detail="Add a member phone number before creating portal access")
    phone = normalize_ke_phone(member.phone)
    if db.scalar(select(User).where(User.phone == phone)):
        raise HTTPException(status_code=409, detail="This phone number is already linked to another login")
    email = member.email.lower().strip() if member.email else None
    if email and db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="This email address is already linked to another login")
    user = User(username=phone, full_name=f"{member.first_name} {member.last_name}".strip(), password_hash=hash_password(payload.temporary_password), role="member", email=email, phone=phone, is_active=True, must_change_password=True)
    db.add(user)
    db.flush()
    member.user_id = user.id
    member.phone = phone
    record_audit(db, actor.id, "member.portal_access_created", "member", member.id, {"user_id": user.id})
    db.commit()
    return {"member_id": member.id, "user_id": user.id, "username": phone, "must_change_password": True, "message": "Portal access created. Give the temporary password to the member through a secure channel and ask them to change it immediately."}


@router.patch("/{member_id}", response_model=MemberOut)
def update_member(member_id: str, payload: MemberUpdate, db: Session = Depends(get_db), actor: User = Depends(require_roles(*STAFF))):
    member = db.get(Member, member_id)
    if not member or member.deleted_at:
        raise HTTPException(status_code=404, detail="Member not found")
    assert_branch_access(actor, member.branch_id)

    updates = payload.model_dump(exclude_unset=True)
    if "phone" in updates:
        phone = normalize_ke_phone(updates["phone"])
        duplicate = db.scalar(select(Member).where(Member.phone == phone, Member.id != member.id, Member.deleted_at.is_(None)))
        if duplicate:
            raise HTTPException(status_code=409, detail="A member with this phone number already exists")
        updates["phone"] = phone
    if "email" in updates and updates["email"]:
        updates["email"] = updates["email"].lower().strip()

    for field, value in updates.items():
        setattr(member, field, value)
    record_audit(db, actor.id, "member.updated", "member", member.id, updates)
    db.commit()
    db.refresh(member)
    return member


@router.post("/{member_id}/kyc/resubmit", response_model=MemberOut)
def resubmit_member_kyc(member_id: str, payload: MemberResubmit, db: Session = Depends(get_db), actor: User = Depends(require_roles(*STAFF))):
    member = db.get(Member, member_id)
    if not member or member.deleted_at:
        raise HTTPException(status_code=404, detail="Member not found")
    assert_branch_access(actor, member.branch_id)
    if member.kyc_status != "rejected":
        raise HTTPException(status_code=409, detail="Only rejected KYC records can be resubmitted")
    member.kyc_status = "pending"
    member.notes = (member.notes + "\n" if member.notes else "") + f"KYC resubmitted: {payload.notes.strip()}"
    record_audit(db, actor.id, "member.kyc_resubmitted", "member", member.id, {"notes": payload.notes.strip()})
    db.commit()
    db.refresh(member)
    return member


@router.post("/{member_id}/deactivate", response_model=MemberOut)
def deactivate_member(member_id: str, db: Session = Depends(get_db), actor: User = Depends(require_roles(*REVIEWERS))):
    member = db.get(Member, member_id)
    if not member or member.deleted_at:
        raise HTTPException(status_code=404, detail="Member not found")
    assert_branch_access(actor, member.branch_id)
    if not member.is_active:
        return member
    member.is_active = False
    record_audit(db, actor.id, "member.deactivated", "member", member.id)
    db.commit()
    db.refresh(member)
    return member


@router.post("/{member_id}/reactivate", response_model=MemberOut)
def reactivate_member(member_id: str, db: Session = Depends(get_db), actor: User = Depends(require_roles(*REVIEWERS))):
    member = db.get(Member, member_id)
    if not member or member.deleted_at:
        raise HTTPException(status_code=404, detail="Member not found")
    assert_branch_access(actor, member.branch_id)
    member.is_active = True
    record_audit(db, actor.id, "member.reactivated", "member", member.id)
    db.commit()
    db.refresh(member)
    return member
