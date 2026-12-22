"""Staff/member authentication and controlled member self-registration."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.dependencies import get_current_user
from app.core.phone import normalize_ke_phone
from app.core.security import create_access_token, verify_password, hash_password, encrypt_pii, hash_pii
from app.database import get_db
from app.models.member import Member
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, RegisterResponse, TokenResponse, UserResponse, ChangePasswordRequest
from app.services.audit import record_audit

router = APIRouter(prefix="/auth", tags=["authentication"])

@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    if payload.phone:
        phone = normalize_ke_phone(payload.phone)
        user = db.scalar(select(User).where(User.phone == phone))
    else:
        user = db.scalar(select(User).where(User.username == payload.username.strip()))
    generic_error = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect username/phone or password", headers={"WWW-Authenticate": "Bearer"})
    now = datetime.now(timezone.utc)
    if not user or not user.is_active:
        raise generic_error
    if user.locked_until:
        lock_time = user.locked_until
        if lock_time.tzinfo is None:
            lock_time = lock_time.replace(tzinfo=timezone.utc)
        if lock_time > now:
            raise HTTPException(status_code=423, detail="Account temporarily locked. Try again later.")
    if not verify_password(payload.password, user.password_hash):
        user.failed_attempts += 1
        if user.failed_attempts >= 5:
            user.failed_attempts = 0
            user.locked_until = now + timedelta(minutes=15)
        db.commit()
        raise generic_error
    user.failed_attempts = 0
    user.locked_until = None
    user.last_login = now
    db.commit()
    token = create_access_token(user.id, user.role)
    return {"access_token": token, "token": token, "token_type": "bearer", "user": user}

@router.post("/register", response_model=RegisterResponse, status_code=201)
def register_member(payload: RegisterRequest, db: Session = Depends(get_db)):
    phone = normalize_ke_phone(payload.phone)
    email = payload.email.lower().strip() if payload.email else None
    identity_hash = hash_pii(payload.id_number)
    if db.scalar(select(User).where(User.phone == phone)):
        raise HTTPException(status_code=409, detail="A login already exists for this phone number")
    if email and db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="A login already exists for this email address")
    if db.scalar(select(Member).where(Member.id_number_hash == identity_hash, Member.deleted_at.is_(None))):
        raise HTTPException(status_code=409, detail="A member profile already exists for this national ID")
    user = User(username=phone, full_name=f"{payload.first_name.strip()} {payload.last_name.strip()}", password_hash=hash_password(payload.password), role="member", email=email, phone=phone, is_active=True)
    db.add(user)
    db.flush()
    member = Member(member_no=f"HELA-{uuid4().hex[:10].upper()}", user_id=user.id, first_name=payload.first_name.strip(), last_name=payload.last_name.strip(), id_number=None, id_number_hash=identity_hash, id_number_encrypted=encrypt_pii(payload.id_number), phone=phone, email=email, created_by=user.id, kyc_status="pending", kyc_score=0)
    db.add(member)
    db.flush()
    record_audit(db, user.id, "member.self_registered", "member", member.id, {"member_no": member.member_no, "kyc_status": "pending"})
    db.commit()
    db.refresh(user)
    token = create_access_token(user.id, user.role)
    return {"access_token": token, "token": token, "token_type": "bearer", "member_no": member.member_no, "message": "Registration received. Visit a HELA branch with your original National ID to complete KYC before opening accounts or using financial services.", "user": user}

@router.get("/me", response_model=UserResponse)
def current_user(user: User = Depends(get_current_user)):
    return user


@router.post("/change-password")
def change_password(payload: ChangePasswordRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    if verify_password(payload.new_password, user.password_hash):
        raise HTTPException(status_code=422, detail="Choose a password different from the current password")
    user.password_hash = hash_password(payload.new_password)
    user.must_change_password = False
    user.failed_attempts = 0
    user.locked_until = None
    record_audit(db, user.id, "auth.password_changed", "user", user.id, {})
    db.commit()
    return {"message": "Password updated successfully"}
