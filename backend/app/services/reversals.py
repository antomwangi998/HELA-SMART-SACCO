"""Controlled compensating reversals for posted financial transactions."""
from datetime import datetime, timedelta
from uuid import uuid4
from fastapi import HTTPException
from sqlalchemy import select
from app.models.account import Account
from app.models.product import Product
from app.models.chart_account import ChartAccount
from app.models.journal import JournalLine
from app.models.loan import Loan
from app.models.loan_installment import LoanInstallment
from app.models.loan_repayment_allocation import LoanRepaymentAllocation
from app.models.transaction import Transaction
from app.services.accounting import post_journal
from app.services.audit import record_audit


def reverse_transaction(db, actor, transaction_id: str, reason: str) -> Transaction:
    original = db.scalar(select(Transaction).where(Transaction.id == transaction_id).with_for_update())
    if not original:
        raise HTTPException(status_code=404, detail="Transaction not found")
    existing_reversal = db.scalar(select(Transaction).where(Transaction.reversal_of_id == original.id))
    if existing_reversal:
        return existing_reversal
    if original.is_reversed or original.transaction_type == "reversal":
        raise HTTPException(status_code=409, detail="Transaction has already been reversed or is itself a reversal")
    if not original.journal_entry_id:
        raise HTTPException(status_code=409, detail="Transaction has no posted journal entry and cannot be reversed")
    if original.channel == "mpesa":
        raise HTTPException(status_code=409, detail="M-Pesa deposits require a verified refund workflow and cannot be reversed as cash")

    line_rows = db.execute(
        select(JournalLine, ChartAccount)
        .join(ChartAccount, ChartAccount.id == JournalLine.chart_account_id)
        .where(JournalLine.journal_entry_id == original.journal_entry_id)
        .order_by(ChartAccount.code)
    ).all()
    if not line_rows:
        raise HTTPException(status_code=409, detail="Original journal lines are missing")
    reversal_lines = [
        {
            "code": account.code,
            "debit_minor": line.credit_minor,
            "credit_minor": line.debit_minor,
            "branch_id": line.branch_id,
            "member_id": line.member_id,
            "member_account_id": line.member_account_id,
            "loan_id": line.loan_id,
            "memo": f"Reversal: {reason.strip()[:180]}",
        }
        for line, account in line_rows
    ]

    account = db.scalar(select(Account).where(Account.id == original.account_id).with_for_update()) if original.account_id else None
    if original.transaction_type in ("deposit", "opening_deposit"):
        product = db.get(Product, account.product_id) if account and account.product_id else None
        minimum_balance = product.min_opening_balance_minor if product else 0
        if not account or account.available_balance_minor - original.amount_minor < minimum_balance:
            raise HTTPException(status_code=409, detail="Reversal would breach the product minimum balance")
        account.balance_minor -= original.amount_minor
        account.available_balance_minor -= original.amount_minor
    elif original.transaction_type == "withdrawal":
        if not account:
            raise HTTPException(status_code=409, detail="Original member account is unavailable")
        account.balance_minor += original.amount_minor
        account.available_balance_minor += original.amount_minor
    elif original.transaction_type == "transfer_out":
        if not account or not original.reference_number:
            raise HTTPException(status_code=409, detail="Transfer source or destination details are missing")
        counterpart = db.scalar(select(Transaction).where(Transaction.transaction_ref == f"{original.transaction_ref}-C").with_for_update())
        if not counterpart or counterpart.is_reversed:
            raise HTTPException(status_code=409, detail="Transfer counterpart is missing or already reversed")
        destination = db.scalar(select(Account).where(Account.id == counterpart.account_id).with_for_update())
        destination_product = db.get(Product, destination.product_id) if destination and destination.product_id else None
        destination_minimum = destination_product.min_opening_balance_minor if destination_product else 0
        if not destination or destination.available_balance_minor - original.amount_minor < destination_minimum:
            raise HTTPException(status_code=409, detail="Destination account no longer has enough available funds to reverse the transfer without breaching its minimum balance")
        account.balance_minor += original.amount_minor
        account.available_balance_minor += original.amount_minor
        destination.balance_minor -= original.amount_minor
        destination.available_balance_minor -= original.amount_minor
    elif original.transaction_type == "loan_disbursement":
        loan = db.scalar(select(Loan).where(Loan.id == original.loan_id).with_for_update()) if original.loan_id else None
        if not loan or loan.status != "active" or loan.total_repaid_minor > 0:
            raise HTTPException(status_code=409, detail="A loan disbursement can only be reversed before any repayment is posted")
        account_product = db.get(Product, account.product_id) if account and account.product_id else None
        account_minimum = account_product.min_opening_balance_minor if account_product else 0
        if not account or account.available_balance_minor - original.amount_minor < account_minimum:
            raise HTTPException(status_code=409, detail="Reversing the loan disbursement would breach the account minimum balance")
        account.balance_minor -= original.amount_minor
        account.available_balance_minor -= original.amount_minor
        loan.status = "approved"
        loan.disbursed_amount_minor = None
        loan.disbursed_at = None
        loan.disbursement_account_id = None
        loan.disbursement_attempt += 1
    elif original.transaction_type == "loan_repayment":
        loan = db.scalar(select(Loan).where(Loan.id == original.loan_id).with_for_update()) if original.loan_id else None
        if not loan or not account:
            raise HTTPException(status_code=409, detail="Loan or repayment account is unavailable")
        allocations = db.scalars(select(LoanRepaymentAllocation).where(LoanRepaymentAllocation.transaction_id == original.id, LoanRepaymentAllocation.is_reversed.is_(False)).with_for_update()).all()
        if not allocations:
            raise HTTPException(status_code=409, detail="Repayment allocation records are missing")
        principal_reversed = sum(row.principal_paid_minor for row in allocations)
        interest_reversed = sum(row.interest_paid_minor for row in allocations)
        if principal_reversed + interest_reversed != original.amount_minor:
            raise HTTPException(status_code=409, detail="Repayment allocations do not reconcile to the transaction amount")
        for allocation in allocations:
            installment = db.scalar(select(LoanInstallment).where(LoanInstallment.id == allocation.installment_id).with_for_update())
            if not installment or installment.principal_paid_minor < allocation.principal_paid_minor or installment.interest_paid_minor < allocation.interest_paid_minor:
                raise HTTPException(status_code=409, detail="Loan installment allocation is inconsistent")
            installment.principal_paid_minor -= allocation.principal_paid_minor
            installment.interest_paid_minor -= allocation.interest_paid_minor
            if installment.principal_paid_minor == 0 and installment.interest_paid_minor == 0:
                installment.status = "overdue" if installment.due_date < datetime.utcnow().date() else "pending"
            else:
                installment.status = "overdue" if installment.due_date < datetime.utcnow().date() else "partial"
            allocation.is_reversed = True
        account.balance_minor += original.amount_minor
        account.available_balance_minor += original.amount_minor
        loan.outstanding_principal_minor += principal_reversed
        loan.outstanding_interest_minor += interest_reversed
        loan.total_repaid_minor -= original.amount_minor
        if loan.total_repaid_minor < 0:
            raise HTTPException(status_code=409, detail="Loan repayment totals are inconsistent")
        loan.status = "active"
        next_installment = db.scalar(select(LoanInstallment).where(LoanInstallment.loan_id == loan.id, LoanInstallment.status != "paid").order_by(LoanInstallment.installment_no))
        loan.next_payment_date = next_installment.due_date if next_installment else None
    else:
        raise HTTPException(status_code=409, detail=f"Reversal is not supported for transaction type: {original.transaction_type}")

    reversal = Transaction(
        transaction_ref=f"HL{uuid4().hex[:16].upper()}",
        account_id=original.account_id,
        transaction_type="reversal",
        amount_minor=original.amount_minor,
        currency=original.currency,
        description=f"Reversal of {original.transaction_ref}: {reason.strip()}",
        reference_number=original.transaction_ref,
        loan_id=original.loan_id,
        teller_id=actor.id,
        branch_id=original.branch_id,
        channel="reversal",
        idempotency_key=f"reversal:{original.id}",
        reversal_of_id=original.id,
    )
    db.add(reversal)
    original.is_reversed = True
    db.flush()
    entry = post_journal(db, actor, "transaction", reversal.id, f"Reversal of {original.transaction_ref}", reversal_lines)
    reversal.journal_entry_id = entry.id

    if original.transaction_type == "transfer_out":
        counterpart = db.scalar(select(Transaction).where(Transaction.transaction_ref == f"{original.transaction_ref}-C"))
        counterpart.is_reversed = True
        second_reversal = Transaction(
            transaction_ref=f"HL{uuid4().hex[:16].upper()}", account_id=counterpart.account_id,
            transaction_type="reversal", amount_minor=counterpart.amount_minor, currency=counterpart.currency,
            description=f"Reversal of {counterpart.transaction_ref}: {reason.strip()}", reference_number=counterpart.transaction_ref,
            teller_id=actor.id, branch_id=counterpart.branch_id, channel="reversal", reversal_of_id=counterpart.id,
            journal_entry_id=entry.id,
        )
        db.add(second_reversal)

    record_audit(db, actor.id, "transaction.reversed", "transaction", original.id, {"reversal_transaction_id": reversal.id, "reason": reason.strip()})
    db.commit()
    db.refresh(reversal)
    return reversal
