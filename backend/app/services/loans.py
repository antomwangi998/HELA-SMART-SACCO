"""Loan lifecycle rules. Rates are annual percentages and balances use minor units."""
from decimal import Decimal, ROUND_HALF_UP
from datetime import date, datetime, timedelta
import calendar
from uuid import uuid4
from fastapi import HTTPException
from sqlalchemy import select
from app.models.account import Account
from app.models.loan import Loan
from app.models.member import Member
from app.models.product import Product
from app.models.transaction import Transaction
from app.models.loan_installment import LoanInstallment
from app.models.loan_repayment_allocation import LoanRepaymentAllocation
from app.services.audit import record_audit
from app.services.accounting import post_journal


def calculate_interest(principal_minor: int, annual_rate: float, months: int, method: str) -> int:
    principal = Decimal(principal_minor)
    annual = Decimal(str(annual_rate))
    if annual < 0 or months < 1:
        raise HTTPException(status_code=422, detail="Invalid loan interest configuration")
    if method == "flat":
        interest = principal * annual / Decimal(100) * Decimal(months) / Decimal(12)
    elif method == "reducing_balance":
        monthly = annual / Decimal(1200)
        if monthly == 0:
            return 0
        payment = principal * monthly / (Decimal(1) - (Decimal(1) + monthly) ** Decimal(-months))
        interest = payment * Decimal(months) - principal
    else:
        raise HTTPException(status_code=422, detail="Loan product interest method must be flat or reducing_balance")
    return max(0, int(interest.quantize(Decimal("1"), rounding=ROUND_HALF_UP)))


def _add_months(source: date, months: int) -> date:
    month_index = source.month - 1 + months
    year = source.year + month_index // 12
    month = month_index % 12 + 1
    day = min(source.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def build_installment_schedule(principal_minor: int, annual_rate: float, months: int, method: str, first_due_date: date) -> list[dict]:
    if principal_minor <= 0 or months < 1:
        raise HTTPException(status_code=422, detail="Loan schedule requires a positive principal and term")
    principal = Decimal(principal_minor)
    annual = Decimal(str(annual_rate))
    rows = []
    if method == "flat":
        total_interest = calculate_interest(principal_minor, annual_rate, months, method)
        base_principal, principal_remainder = divmod(principal_minor, months)
        base_interest, interest_remainder = divmod(total_interest, months)
        for index in range(1, months + 1):
            rows.append({
                "installment_no": index,
                "due_date": _add_months(first_due_date, index),
                "principal_due_minor": base_principal + (principal_remainder if index == months else 0),
                "interest_due_minor": base_interest + (interest_remainder if index == months else 0),
            })
        return rows
    if method != "reducing_balance":
        raise HTTPException(status_code=422, detail="Unsupported loan interest method")
    monthly_rate = annual / Decimal(1200)
    if monthly_rate == 0:
        payment_minor = int((principal / Decimal(months)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    else:
        payment = principal * monthly_rate / (Decimal(1) - (Decimal(1) + monthly_rate) ** Decimal(-months))
        payment_minor = int(payment.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    remaining = principal_minor
    for index in range(1, months + 1):
        interest_due = int((Decimal(remaining) * monthly_rate).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        if index == months:
            principal_due = remaining
        else:
            principal_due = min(remaining, max(0, payment_minor - interest_due))
        rows.append({
            "installment_no": index,
            "due_date": _add_months(first_due_date, index),
            "principal_due_minor": principal_due,
            "interest_due_minor": interest_due,
        })
        remaining -= principal_due
    if remaining > 0:
        rows[-1]["principal_due_minor"] += remaining
    return rows


def apply_for_loan(db, actor, member_id: str, product_id: str, amount_minor: int, term_months: int, purpose: str):
    member = db.get(Member, member_id)
    if not member or member.deleted_at or not member.is_active:
        raise HTTPException(status_code=404, detail="Active member not found")
    if member.kyc_status != "approved":
        raise HTTPException(status_code=409, detail="Member KYC must be approved before applying for a loan")
    product = db.get(Product, product_id)
    if not product or not product.is_active or product.product_type != "loan":
        raise HTTPException(status_code=404, detail="Active loan product not found")
    if not product.min_loan_amount_minor <= amount_minor <= product.max_loan_amount_minor:
        raise HTTPException(status_code=422, detail="Requested amount is outside this loan product's limits")
    if not 1 <= term_months <= product.max_term_months:
        raise HTTPException(status_code=422, detail="Loan term exceeds the product limit")
    if product.currency != "KES":
        raise HTTPException(status_code=422, detail="Loan products currently support KES only")
    if product.interest_rate < 0 or product.interest_method not in ("flat", "reducing_balance"):
        raise HTTPException(status_code=422, detail="Loan product interest configuration is invalid")
    loan = Loan(loan_no=f"LN-{uuid4().hex[:12].upper()}", member_id=member.id, product_id=product.id, branch_id=member.branch_id, loan_purpose=purpose.strip(), principal_amount_minor=amount_minor, interest_rate=product.interest_rate, interest_method=product.interest_method, term_months=term_months, status="pending", created_by=actor.id)
    db.add(loan)
    db.flush()
    record_audit(db, actor.id, "loan.applied", "loan", loan.id, {"loan_no": loan.loan_no, "requested_amount_minor": amount_minor})
    db.commit()
    db.refresh(loan)
    return loan


def approve_loan(db, actor, loan_id: str, approved_amount_minor: int):
    loan = db.scalar(select(Loan).where(Loan.id == loan_id).with_for_update())
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    if loan.status != "pending":
        raise HTTPException(status_code=409, detail="Only pending loan applications can be approved")
    if loan.created_by == actor.id:
        raise HTTPException(status_code=403, detail="A loan applicant cannot approve their own application")
    product = db.get(Product, loan.product_id) if loan.product_id else None
    if not product or not product.is_active:
        raise HTTPException(status_code=409, detail="Loan product is unavailable")
    if approved_amount_minor > loan.principal_amount_minor or approved_amount_minor < product.min_loan_amount_minor:
        raise HTTPException(status_code=422, detail="Approved amount must be within the requested amount and product minimum")
    approval_date = datetime.utcnow().date()
    schedule = build_installment_schedule(approved_amount_minor, loan.interest_rate, loan.term_months, loan.interest_method, approval_date)
    for item in schedule:
        db.add(LoanInstallment(loan_id=loan.id, **item))
    interest = sum(item["interest_due_minor"] for item in schedule)
    loan.approved_amount_minor = approved_amount_minor
    loan.outstanding_principal_minor = approved_amount_minor
    loan.outstanding_interest_minor = interest
    loan.status = "approved"
    loan.approved_by = actor.id
    loan.approved_at = datetime.utcnow()
    loan.next_payment_date = schedule[0]["due_date"]
    record_audit(db, actor.id, "loan.approved", "loan", loan.id, {"approved_amount_minor": approved_amount_minor, "interest_minor": interest, "method": loan.interest_method})
    db.commit()
    db.refresh(loan)
    return loan


def reject_loan(db, actor, loan_id: str, reason: str):
    loan = db.scalar(select(Loan).where(Loan.id == loan_id).with_for_update())
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    if loan.status != "pending":
        raise HTTPException(status_code=409, detail="Only pending loan applications can be rejected")
    if loan.created_by == actor.id:
        raise HTTPException(status_code=403, detail="A loan applicant cannot reject their own application")
    loan.status = "rejected"
    loan.rejection_reason = reason.strip()
    loan.approved_by = actor.id
    loan.approved_at = datetime.utcnow()
    record_audit(db, actor.id, "loan.rejected", "loan", loan.id, {"reason": reason.strip()})
    db.commit()
    db.refresh(loan)
    return loan


def disburse_loan(db, actor, loan_id: str, account_id: str):
    loan = db.scalar(select(Loan).where(Loan.id == loan_id).with_for_update())
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    key = f"loan-disburse:{loan.id}:{loan.disbursement_attempt}"
    existing = db.scalar(select(Transaction).where(Transaction.idempotency_key == key))
    if existing:
        if existing.account_id != account_id or existing.amount_minor != loan.approved_amount_minor:
            raise HTTPException(status_code=409, detail="Loan disbursement was already posted to a different account")
        return loan
    if loan.status != "approved" or not loan.approved_amount_minor:
        raise HTTPException(status_code=409, detail="Only approved loans can be disbursed")
    if loan.approved_by == actor.id:
        raise HTTPException(status_code=403, detail="The loan approver cannot disburse the same loan")
    account = db.scalar(select(Account).where(Account.id == account_id).with_for_update())
    if not account or account.member_id != loan.member_id:
        raise HTTPException(status_code=404, detail="Member's disbursement account not found")
    if account.status != "active" or account.account_type != "savings":
        raise HTTPException(status_code=409, detail="Disbursement account must be an active savings account")
    if account.currency != "KES":
        raise HTTPException(status_code=409, detail="Loan disbursement currency must be KES")
    amount = loan.approved_amount_minor
    account.balance_minor += amount
    account.available_balance_minor += amount
    tx = Transaction(transaction_ref=f"HL{uuid4().hex[:16].upper()}", account_id=account.id, transaction_type="loan_disbursement", amount_minor=amount, currency=account.currency, description=f"Loan disbursement {loan.loan_no}", loan_id=loan.id, teller_id=actor.id, branch_id=account.branch_id, channel="loan", idempotency_key=key)
    db.add(tx)
    db.flush()
    entry = post_journal(db, actor, "transaction", tx.id, f"Disbursement of {loan.loan_no}", [
        {"code": "1100", "debit_minor": amount, "branch_id": account.branch_id, "member_id": loan.member_id, "member_account_id": account.id, "loan_id": loan.id, "memo": "Loan principal receivable"},
        {"code": "2000", "credit_minor": amount, "branch_id": account.branch_id, "member_id": loan.member_id, "member_account_id": account.id, "loan_id": loan.id, "memo": "Funds credited to member"},
    ])
    tx.journal_entry_id = entry.id
    loan.disbursement_account_id = account.id
    loan.disbursed_amount_minor = amount
    loan.disbursed_at = datetime.utcnow()
    loan.status = "active"
    record_audit(db, actor.id, "loan.disbursed", "loan", loan.id, {"amount_minor": amount, "account_id": account.id, "transaction_ref": tx.transaction_ref})
    db.commit()
    db.refresh(loan)
    return loan


def repay_loan(db, actor, loan_id: str, account_id: str, amount_minor: int, idempotency_key: str):
    existing = db.scalar(select(Transaction).where(Transaction.idempotency_key == idempotency_key))
    if existing:
        if existing.loan_id != loan_id or existing.account_id != account_id or existing.amount_minor != amount_minor or existing.transaction_type != "loan_repayment":
            raise HTTPException(status_code=409, detail="Idempotency key was already used for a different operation")
        return existing
    loan = db.scalar(select(Loan).where(Loan.id == loan_id).with_for_update())
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    if loan.status != "active":
        raise HTTPException(status_code=409, detail="Only active, disbursed loans can receive repayments")
    account = db.scalar(select(Account).where(Account.id == account_id).with_for_update())
    if not account or account.member_id != loan.member_id or account.status != "active":
        raise HTTPException(status_code=404, detail="Active member repayment account not found")
    if account.account_type != "savings" or account.currency != "KES":
        raise HTTPException(status_code=409, detail="Loan repayments must come from a KES savings account")
    product = db.get(Product, account.product_id) if account.product_id else None
    minimum_balance = product.min_opening_balance_minor if product else 0
    if account.available_balance_minor - amount_minor < minimum_balance:
        raise HTTPException(status_code=409, detail="Repayment would breach the savings product minimum balance")
    total_due = loan.outstanding_interest_minor + loan.outstanding_principal_minor
    if amount_minor > total_due:
        raise HTTPException(status_code=422, detail="Repayment exceeds the outstanding loan balance")
    installments = db.scalars(select(LoanInstallment).where(LoanInstallment.loan_id == loan.id).order_by(LoanInstallment.installment_no).with_for_update()).all()
    if not installments:
        raise HTTPException(status_code=409, detail="Loan repayment schedule is missing")
    remaining_payment = amount_minor
    principal_paid = 0
    interest_paid = 0
    allocations = []
    for installment in installments:
        if remaining_payment <= 0:
            break
        interest_due = installment.interest_due_minor - installment.interest_paid_minor
        principal_due = installment.principal_due_minor - installment.principal_paid_minor
        paid_interest = min(remaining_payment, interest_due)
        remaining_payment -= paid_interest
        paid_principal = min(remaining_payment, principal_due)
        remaining_payment -= paid_principal
        if paid_interest or paid_principal:
            installment.interest_paid_minor += paid_interest
            installment.principal_paid_minor += paid_principal
            if installment.interest_paid_minor == installment.interest_due_minor and installment.principal_paid_minor == installment.principal_due_minor:
                installment.status = "paid"
            elif installment.due_date < date.today():
                installment.status = "overdue"
            else:
                installment.status = "partial"
            allocations.append((installment, paid_principal, paid_interest))
            principal_paid += paid_principal
            interest_paid += paid_interest
    if remaining_payment > 0:
        raise HTTPException(status_code=422, detail="Repayment exceeds the remaining scheduled balance")
    account.balance_minor -= amount_minor
    account.available_balance_minor -= amount_minor
    loan.outstanding_interest_minor -= interest_paid
    loan.outstanding_principal_minor -= principal_paid
    loan.total_repaid_minor += amount_minor
    if loan.outstanding_interest_minor == 0 and loan.outstanding_principal_minor == 0:
        loan.status = "closed"
        loan.next_payment_date = None
    else:
        next_installment = next((row for row in installments if row.status != "paid"), None)
        loan.next_payment_date = next_installment.due_date if next_installment else None
    ref = f"HL{uuid4().hex[:16].upper()}"
    tx = Transaction(transaction_ref=ref, account_id=account.id, transaction_type="loan_repayment", amount_minor=amount_minor, currency=account.currency, description=f"Loan repayment {loan.loan_no}", loan_id=loan.id, teller_id=actor.id, branch_id=account.branch_id, channel="loan", idempotency_key=idempotency_key)
    db.add(tx)
    db.flush()
    for installment, paid_principal, paid_interest in allocations:
        db.add(LoanRepaymentAllocation(transaction_id=tx.id, installment_id=installment.id, principal_paid_minor=paid_principal, interest_paid_minor=paid_interest))
    journal_lines = [
        {"code": "2000", "debit_minor": amount_minor, "branch_id": account.branch_id, "member_id": loan.member_id, "member_account_id": account.id, "loan_id": loan.id, "memo": "Member repayment received"},
    ]
    if principal_paid > 0:
        journal_lines.append({"code": "1100", "credit_minor": principal_paid, "branch_id": account.branch_id, "member_id": loan.member_id, "member_account_id": account.id, "loan_id": loan.id, "memo": "Principal recovered"})
    if interest_paid > 0:
        journal_lines.append({"code": "4000", "credit_minor": interest_paid, "branch_id": account.branch_id, "member_id": loan.member_id, "member_account_id": account.id, "loan_id": loan.id, "memo": "Loan interest earned"})
    entry = post_journal(db, actor, "transaction", tx.id, f"Repayment of {loan.loan_no}", journal_lines)
    tx.journal_entry_id = entry.id
    record_audit(db, actor.id, "loan.repayment", "loan", loan.id, {"amount_minor": amount_minor, "interest_paid_minor": interest_paid, "principal_paid_minor": principal_paid, "transaction_ref": ref})
    db.commit()
    db.refresh(tx)
    return tx


def process_overdue_loans(db, actor) -> dict:
    today = date.today()
    installments = db.scalars(
        select(LoanInstallment)
        .where(LoanInstallment.due_date < today, LoanInstallment.status.in_(("pending", "partial")))
        .with_for_update()
    ).all()
    marked_installments = 0
    marked_loans = set()
    for installment in installments:
        paid = installment.principal_paid_minor + installment.interest_paid_minor
        due = installment.principal_due_minor + installment.interest_due_minor
        if paid < due:
            installment.status = "overdue"
            marked_installments += 1
            marked_loans.add(installment.loan_id)
    for loan_id in marked_loans:
        loan = db.get(Loan, loan_id)
        if loan and loan.status == "active":
            loan.status = "overdue"
    record_audit(db, actor.id, "loans.overdue_processed", "loan_batch", "batch", {
        "processed_date": today.isoformat(),
        "installment_count": marked_installments,
        "loan_count": len(marked_loans),
    })
    db.commit()
    return {"processed_date": today.isoformat(), "installments_marked_overdue": marked_installments, "loans_marked_overdue": len(marked_loans)}
