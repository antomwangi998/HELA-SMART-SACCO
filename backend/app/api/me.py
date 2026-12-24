"""Authenticated member self-service endpoints for the Vercel portal."""
from decimal import Decimal, ROUND_HALF_UP
from datetime import date
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, desc
from sqlalchemy.orm import Session
from app.api.dependencies import get_current_user
from app.core.phone import normalize_ke_phone
from app.database import get_db
from app.models.account import Account
from app.models.loan import Loan
from app.models.loan_installment import LoanInstallment
from app.models.member import Member
from app.models.mpesa_payment import MpesaPayment
from app.models.product import Product
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.operations import PortalLoanApply, PortalStkDeposit
from app.services.loans import apply_for_loan
from app.services.mpesa import initiate_stk

router = APIRouter(prefix="/me", tags=["member portal"])


def _member_for_user(db: Session, user: User) -> Member:
    member = db.scalar(select(Member).where(Member.user_id == user.id, Member.deleted_at.is_(None)))
    if not member:
        raise HTTPException(status_code=404, detail="Member profile is not linked to this login")
    return member


def _loan_summary(db: Session, loan: Loan) -> dict:
    installments = db.scalars(select(LoanInstallment).where(LoanInstallment.loan_id == loan.id).order_by(LoanInstallment.installment_no)).all()
    next_installment = next((row for row in installments if row.status != "paid"), None)
    status_value = loan.status
    if any(row.status != "paid" and row.due_date < date.today() for row in installments):
        status_value = "overdue"
    installment_amount = 0
    if next_installment:
        installment_amount = (next_installment.principal_due_minor - next_installment.principal_paid_minor) + (next_installment.interest_due_minor - next_installment.interest_paid_minor)
    return {
        "id": loan.id,
        "loan_no": loan.loan_no,
        "amount": float(Decimal(loan.principal_amount_minor) / 100),
        "outstanding": float(Decimal(loan.outstanding_principal_minor + loan.outstanding_interest_minor) / 100),
        "installment": float(Decimal(installment_amount) / 100),
        "next_due": next_installment.due_date.isoformat() if next_installment else None,
        "purpose": loan.loan_purpose or "",
        "status": status_value,
    }


@router.get("")
def member_dashboard(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role != "member":
        raise HTTPException(status_code=403, detail="Member portal access only")
    member = _member_for_user(db, user)
    accounts = db.scalars(select(Account).where(Account.member_id == member.id, Account.status == "active").order_by(Account.created_at)).all()
    savings = [row for row in accounts if row.account_type == "savings"]
    loans = db.scalars(select(Loan).where(Loan.member_id == member.id).order_by(Loan.created_at.desc())).all()
    return {
        "member_no": member.member_no,
        "name": f"{member.first_name} {member.last_name}".strip(),
        "phone": member.phone,
        "email": member.email,
        "kyc_status": "verified" if member.kyc_status == "approved" else member.kyc_status,
        "account_no": savings[0].account_no if savings else None,
        "balance": float(Decimal(sum(row.balance_minor for row in savings)) / 100),
        "loans": [_loan_summary(db, loan) for loan in loans],
    }


@router.get("/statement")
def member_statement(limit: int = Query(default=50, ge=1, le=200), offset: int = Query(default=0, ge=0), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role != "member":
        raise HTTPException(status_code=403, detail="Member portal access only")
    member = _member_for_user(db, user)
    # Walk newest to oldest from each account's current balance, undoing one
    # transaction at a time. Starts at the newest row so later pages stay correct.
    stmt = select(Transaction, Account).join(Account, Account.id == Transaction.account_id).where(Account.member_id == member.id).order_by(desc(Transaction.posted_date), desc(Transaction.id))
    rows = db.execute(stmt).all()
    running: dict[str, int] = {}
    result = []
    for position, (tx, account) in enumerate(rows[:offset + limit]):
        if tx.transaction_type in ("deposit", "opening_deposit", "transfer_in", "loan_disbursement"):
            is_credit = True
        elif tx.transaction_type in ("withdrawal", "transfer_out", "loan_repayment"):
            is_credit = False
        elif tx.transaction_type == "reversal" and tx.reversal_of_id:
            original = db.get(Transaction, tx.reversal_of_id)
            is_credit = bool(original and original.transaction_type in ("withdrawal", "transfer_out", "loan_repayment"))
        else:
            is_credit = False
        balance_after = running.get(account.id, account.balance_minor)
        running[account.id] = balance_after - (tx.amount_minor if is_credit else -tx.amount_minor)
        if position < offset:
            continue
        result.append({
            "id": tx.id,
            "type": "deposit" if is_credit else "withdrawal",
            "amount": float(Decimal(tx.amount_minor) / 100),
            "balance": float(Decimal(balance_after) / 100),
            "date": tx.posted_date.isoformat(),
            "channel": tx.channel,
            "description": tx.description or tx.transaction_type.replace("_", " ").title(),
            "account_no": account.account_no,
        })
    return {"transactions": result, "limit": limit, "offset": offset}


@router.get("/loans")
def member_loans(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role != "member":
        raise HTTPException(status_code=403, detail="Member portal access only")
    member = _member_for_user(db, user)
    loans = db.scalars(select(Loan).where(Loan.member_id == member.id).order_by(Loan.created_at.desc())).all()
    return {"loans": [_loan_summary(db, loan) for loan in loans]}


@router.get("/loans/{loan_id}/schedule")
def member_loan_schedule(loan_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role != "member":
        raise HTTPException(status_code=403, detail="Member portal access only")
    member = _member_for_user(db, user)
    loan = db.get(Loan, loan_id)
    # Same answer for a missing loan and someone else's loan.
    if not loan or loan.member_id != member.id:
        raise HTTPException(status_code=404, detail="Loan not found")
    installments = db.scalars(select(LoanInstallment).where(LoanInstallment.loan_id == loan.id).order_by(LoanInstallment.installment_no)).all()
    return {"installments": [{
        "number": item.installment_no,
        "due_date": item.due_date.isoformat(),
        "amount": (item.principal_due_minor + item.interest_due_minor) / 100,
        "paid": (item.principal_paid_minor + item.interest_paid_minor) / 100,
        "status": item.status,
    } for item in installments]}


@router.get("/investments")
def member_investments(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role != "member":
        raise HTTPException(status_code=403, detail="Member portal access only")
    member = _member_for_user(db, user)
    accounts = db.scalars(select(Account).where(Account.member_id == member.id, Account.account_type.in_(("shares", "fixed_deposit"))).order_by(Account.created_at.desc())).all()
    result = []
    for account in accounts:
        product = db.get(Product, account.product_id) if account.product_id else None
        result.append({
            "id": account.id,
            "name": product.product_name if product else account.account_type.replace("_", " ").title(),
            "type": "Unit Trust" if account.account_type == "shares" else "Fixed Deposit",
            "principal": float(Decimal(account.balance_minor) / 100),
            "interest": 0.0,
            "rate": product.interest_rate if product else 0.0,
            "maturity": account.maturity_date.isoformat() if account.maturity_date else None,
            "status": account.status,
        })
    return {"investments": result}


@router.get("/loan-products")
def member_loan_products(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role != "member":
        raise HTTPException(status_code=403, detail="Member portal access only")
    products = db.scalars(select(Product).where(Product.product_type == "loan", Product.is_active.is_(True)).order_by(Product.product_name)).all()
    return {"products": [{
        "id": product.id, "code": product.product_code, "name": product.product_name,
        "interest_rate": product.interest_rate, "interest_method": product.interest_method,
        "min_amount": product.min_loan_amount_minor / 100,
        "max_amount": product.max_loan_amount_minor / 100,
        "max_term_months": product.max_term_months,
    } for product in products]}


@router.post("/stk_deposit", status_code=202)
def member_stk_deposit(payload: PortalStkDeposit, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role != "member":
        raise HTTPException(status_code=403, detail="Member portal access only")
    member = _member_for_user(db, user)
    if member.kyc_status != "approved":
        raise HTTPException(status_code=403, detail="Complete branch KYC before depositing to a member account")
    accounts = db.scalars(select(Account).where(Account.member_id == member.id, Account.account_type == "savings", Account.status == "active").order_by(Account.created_at)).all()
    if not accounts:
        raise HTTPException(status_code=409, detail="No active savings account found. Visit a HELA branch to open one.")
    amount_minor = int((payload.amount * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    phone = normalize_ke_phone(payload.phone or member.phone or "")
    payment = initiate_stk(db, user, accounts[0], phone, amount_minor, f"member-portal:{user.id}:{uuid4().hex}")
    return {"payment_id": payment.id, "status": payment.status, "message": payment.result_description or "STK push initiated"}


@router.get("/mpesa/{payment_id}")
def member_mpesa_status(payment_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role != "member":
        raise HTTPException(status_code=403, detail="Member portal access only")
    payment = db.get(MpesaPayment, payment_id)
    if not payment or payment.created_by != user.id:
        raise HTTPException(status_code=404, detail="M-Pesa payment not found")
    return {"payment_id": payment.id, "status": payment.status, "receipt": payment.mpesa_receipt, "message": payment.result_description}


@router.post("/loan_apply", status_code=201)
def member_loan_application(payload: PortalLoanApply, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role != "member":
        raise HTTPException(status_code=403, detail="Member portal access only")
    member = _member_for_user(db, user)
    if member.kyc_status != "approved":
        raise HTTPException(status_code=403, detail="Complete branch KYC before applying for a loan")
    if payload.product_id:
        product = db.get(Product, payload.product_id)
        if not product or not product.is_active or product.product_type != "loan":
            raise HTTPException(status_code=404, detail="Active loan product not found")
    else:
        products = db.scalars(select(Product).where(Product.product_type == "loan", Product.is_active.is_(True)).order_by(Product.product_code)).all()
        if not products:
            raise HTTPException(status_code=409, detail="No active loan product is configured")
        if len(products) > 1:
            raise HTTPException(status_code=409, detail="Choose a loan product before submitting your application")
        product = products[0]
    amount_minor = int((payload.amount * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    loan = apply_for_loan(db, user, member.id, product.id, amount_minor, payload.term_months, payload.purpose)
    return {"loan_id": loan.id, "loan_no": loan.loan_no, "status": loan.status, "message": "Loan application submitted for staff review"}