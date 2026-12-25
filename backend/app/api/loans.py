"""Loan lifecycle API endpoints."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.dependencies import require_roles, assert_branch_access
from app.database import get_db
from app.models.loan import Loan
from app.models.member import Member
from app.models.loan_installment import LoanInstallment
from app.models.user import User
from app.schemas.operations import LoanApply, LoanApproval, LoanReject, LoanDisbursement, LoanRepayment, LoanOut, TransactionOut, LoanScheduleOut
from app.services.loans import apply_for_loan, approve_loan, reject_loan, disburse_loan, repay_loan, process_overdue_loans

router = APIRouter(prefix="/loans", tags=["loans"])
APPLICATION_STAFF = ("super_admin", "admin", "manager", "branch_manager", "senior_loans_officer", "loans_officer", "field_officer", "credit_analyst")
APPROVERS = ("super_admin", "admin", "manager", "senior_loans_officer")
TELLERS = ("super_admin", "admin", "manager", "branch_manager", "senior_teller", "teller", "accountant")


@router.post("/applications", response_model=LoanOut, status_code=201)
def apply(payload: LoanApply, db: Session = Depends(get_db), actor: User = Depends(require_roles(*APPLICATION_STAFF))):
    member = db.get(Member, payload.member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    assert_branch_access(actor, member.branch_id)
    return apply_for_loan(db, actor, payload.member_id, payload.product_id, payload.requested_amount_minor, payload.term_months, payload.purpose)


@router.get("", response_model=list[LoanOut])
def list_loans(status_filter: str | None = Query(default=None, alias="status"), member_id: str | None = None, limit: int = Query(default=50, ge=1, le=200), offset: int = Query(default=0, ge=0), db: Session = Depends(get_db), actor: User = Depends(require_roles(*APPLICATION_STAFF, *TELLERS))):
    stmt = select(Loan)
    if status_filter:
        stmt = stmt.where(Loan.status == status_filter)
    if actor.role in {"branch_manager", "senior_loans_officer", "loans_officer", "senior_teller", "teller", "accountant", "field_officer", "credit_analyst", "agent"}:
        stmt = stmt.where(Loan.branch_id == actor.branch_id)
    if member_id:
        stmt = stmt.where(Loan.member_id == member_id)
    loans = db.scalars(stmt.order_by(Loan.created_at.desc()).offset(offset).limit(limit)).all()
    # One extra query for all the names on this page.
    members = {m.id: m for m in db.scalars(select(Member).where(Member.id.in_({loan.member_id for loan in loans})))}
    for loan in loans:
        member = members.get(loan.member_id)
        if member:
            loan.member_name = f"{member.first_name} {member.last_name}"
            loan.member_no = member.member_no
    return loans


@router.get("/{loan_id}", response_model=LoanOut)
def get_loan(loan_id: str, db: Session = Depends(get_db), actor: User = Depends(require_roles(*APPLICATION_STAFF, *TELLERS))):
    loan = db.get(Loan, loan_id)
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    assert_branch_access(actor, loan.branch_id)
    return loan


@router.post("/{loan_id}/approve", response_model=LoanOut)
def approve(loan_id: str, payload: LoanApproval, db: Session = Depends(get_db), actor: User = Depends(require_roles(*APPROVERS))):
    loan = db.get(Loan, loan_id)
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    assert_branch_access(actor, loan.branch_id)
    return approve_loan(db, actor, loan_id, payload.approved_amount_minor)


@router.post("/{loan_id}/reject", response_model=LoanOut)
def reject(loan_id: str, payload: LoanReject, db: Session = Depends(get_db), actor: User = Depends(require_roles(*APPROVERS))):
    loan = db.get(Loan, loan_id)
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    assert_branch_access(actor, loan.branch_id)
    return reject_loan(db, actor, loan_id, payload.reason)


@router.post("/{loan_id}/disburse", response_model=LoanOut)
def disburse(loan_id: str, payload: LoanDisbursement, db: Session = Depends(get_db), actor: User = Depends(require_roles(*TELLERS))):
    loan = db.get(Loan, loan_id)
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    assert_branch_access(actor, loan.branch_id)
    return disburse_loan(db, actor, loan_id, payload.account_id)


@router.post("/{loan_id}/repay", response_model=TransactionOut)
def repay(loan_id: str, payload: LoanRepayment, db: Session = Depends(get_db), actor: User = Depends(require_roles(*TELLERS))):
    loan = db.get(Loan, loan_id)
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    assert_branch_access(actor, loan.branch_id)
    return repay_loan(db, actor, loan_id, payload.account_id, payload.amount_minor, payload.idempotency_key)


@router.get("/{loan_id}/schedule", response_model=LoanScheduleOut)
def get_schedule(loan_id: str, db: Session = Depends(get_db), actor: User = Depends(require_roles(*APPLICATION_STAFF, *TELLERS))):
    loan = db.get(Loan, loan_id)
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    assert_branch_access(actor, loan.branch_id)
    installments = db.scalars(select(LoanInstallment).where(LoanInstallment.loan_id == loan.id).order_by(LoanInstallment.installment_no)).all()
    if not installments:
        raise HTTPException(status_code=404, detail="Loan repayment schedule is not available until approval")
    return {"loan_id": loan.id, "loan_no": loan.loan_no, "currency": "KES", "installments": installments}


@router.post("/process-overdue")
def process_overdue(db: Session = Depends(get_db), actor: User = Depends(require_roles("super_admin", "admin", "manager", "branch_manager", "senior_loans_officer", "loans_officer"))):
    return process_overdue_loans(db, actor)
