"""Money movement rules for member accounts."""
from uuid import uuid4
from datetime import date
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.models.account import Account
from app.models.transaction import Transaction
from app.models.product import Product
from app.services.audit import record_audit
from app.services.accounting import post_journal


def _account_for_update(db, account_id: str) -> Account:
    stmt = select(Account).where(Account.id == account_id).with_for_update()
    account = db.scalar(stmt)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    if account.status != "active":
        raise HTTPException(status_code=409, detail="Account is not active")
    return account


def _minimum_balance(db, account: Account) -> int:
    product = db.get(Product, account.product_id) if account.product_id else None
    return product.min_opening_balance_minor if product else 0


def _existing(db, key: str):
    return db.scalar(select(Transaction).where(Transaction.idempotency_key == key))


def _assert_same_request(existing, account_id: str, amount_minor: int, transaction_type: str):
    if existing and (existing.account_id != account_id or existing.amount_minor != amount_minor or existing.transaction_type != transaction_type):
        raise HTTPException(status_code=409, detail="Idempotency key was already used for a different operation")


def post_deposit(db, actor, account_id: str, amount_minor: int, description: str | None, reference: str | None, key: str, channel: str = "branch"):
    existing = _existing(db, key)
    if existing:
        _assert_same_request(existing, account_id, amount_minor, "deposit")
        return existing
    account = _account_for_update(db, account_id)
    account.balance_minor += amount_minor
    account.available_balance_minor += amount_minor
    tx = Transaction(transaction_ref=f"HL{uuid4().hex[:16].upper()}", account_id=account.id, transaction_type="deposit", amount_minor=amount_minor, currency=account.currency, description=description or "Cash deposit", reference_number=reference, teller_id=actor.id, branch_id=account.branch_id, channel=channel, idempotency_key=key)
    db.add(tx)
    db.flush()
    control_code = "2100" if account.account_type == "shares" else "2000"
    cash_account_code = "1010" if channel == "mpesa" else "1000"
    entry = post_journal(db, actor, "transaction", tx.id, f"Deposit to {account.account_no}", [
        {"code": cash_account_code, "debit_minor": amount_minor, "branch_id": account.branch_id, "memo": "Cash received"},
        {"code": control_code, "credit_minor": amount_minor, "branch_id": account.branch_id, "member_account_id": account.id, "member_id": account.member_id, "memo": "Member funds"},
    ])
    tx.journal_entry_id = entry.id
    record_audit(db, actor.id, "account.deposit", "account", account.id, {"amount_minor": amount_minor, "transaction_ref": tx.transaction_ref})
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        duplicate = _existing(db, key)
        if duplicate:
            return duplicate
        raise
    db.refresh(tx)
    return tx


def post_withdrawal(db, actor, account_id: str, amount_minor: int, description: str | None, reference: str | None, key: str, channel: str = "branch"):
    existing = _existing(db, key)
    if existing:
        _assert_same_request(existing, account_id, amount_minor, "withdrawal")
        return existing
    account = _account_for_update(db, account_id)
    if account.account_type == "shares":
        raise HTTPException(status_code=409, detail="Share capital withdrawals require the member exit/redemption process")
    if account.account_type == "fixed_deposit" and (not account.maturity_date or date.today() < account.maturity_date):
        raise HTTPException(status_code=409, detail="Fixed deposit funds are locked until maturity")
    if account.available_balance_minor - amount_minor < _minimum_balance(db, account):
        raise HTTPException(status_code=409, detail="Withdrawal would breach the product minimum balance")
    account.balance_minor -= amount_minor
    account.available_balance_minor -= amount_minor
    tx = Transaction(transaction_ref=f"HL{uuid4().hex[:16].upper()}", account_id=account.id, transaction_type="withdrawal", amount_minor=amount_minor, currency=account.currency, description=description or "Cash withdrawal", reference_number=reference, teller_id=actor.id, branch_id=account.branch_id, channel=channel, idempotency_key=key)
    db.add(tx)
    db.flush()
    control_code = "2100" if account.account_type == "shares" else "2000"
    entry = post_journal(db, actor, "transaction", tx.id, f"Withdrawal from {account.account_no}", [
        {"code": control_code, "debit_minor": amount_minor, "branch_id": account.branch_id, "member_account_id": account.id, "member_id": account.member_id, "memo": "Member funds withdrawn"},
        {"code": "1000", "credit_minor": amount_minor, "branch_id": account.branch_id, "memo": "Cash paid"},
    ])
    tx.journal_entry_id = entry.id
    record_audit(db, actor.id, "account.withdrawal", "account", account.id, {"amount_minor": amount_minor, "transaction_ref": tx.transaction_ref})
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        duplicate = _existing(db, key)
        if duplicate:
            return duplicate
        raise
    db.refresh(tx)
    return tx


def post_transfer(db, actor, source_id: str, destination_id: str, amount_minor: int, description: str | None, key: str):
    existing = _existing(db, key)
    if existing:
        _assert_same_request(existing, source_id, amount_minor, "transfer_out")
        if existing.reference_number != destination_id:
            raise HTTPException(status_code=409, detail="Idempotency key was already used for a transfer to another account")
        return existing
    if source_id == destination_id:
        raise HTTPException(status_code=422, detail="Source and destination accounts must differ")
    # Lock in deterministic ID order to reduce deadlock risk on PostgreSQL.
    ids = sorted([source_id, destination_id])
    rows = db.scalars(select(Account).where(Account.id.in_(ids)).order_by(Account.id).with_for_update()).all()
    accounts = {row.id: row for row in rows}
    if len(accounts) != 2:
        raise HTTPException(status_code=404, detail="Source or destination account not found")
    source, destination = accounts[source_id], accounts[destination_id]
    if source.status != "active" or destination.status != "active":
        raise HTTPException(status_code=409, detail="Both accounts must be active")
    if source.account_type != "savings" or destination.account_type != "savings":
        raise HTTPException(status_code=409, detail="Internal transfers are currently supported between savings accounts only")
    if source.currency != destination.currency:
        raise HTTPException(status_code=409, detail="Cross-currency transfers are not supported")
    if source.available_balance_minor - amount_minor < _minimum_balance(db, source):
        raise HTTPException(status_code=409, detail="Transfer would breach the source product minimum balance")
    source.balance_minor -= amount_minor
    source.available_balance_minor -= amount_minor
    destination.balance_minor += amount_minor
    destination.available_balance_minor += amount_minor
    ref = f"HL{uuid4().hex[:16].upper()}"
    debit = Transaction(transaction_ref=ref, account_id=source.id, transaction_type="transfer_out", amount_minor=amount_minor, currency=source.currency, reference_number=destination.id, description=description or f"Transfer to {destination.account_no}", teller_id=actor.id, branch_id=source.branch_id, channel="internal", idempotency_key=key)
    credit = Transaction(transaction_ref=f"{ref}-C", account_id=destination.id, transaction_type="transfer_in", amount_minor=amount_minor, currency=destination.currency, description=description or f"Transfer from {source.account_no}", teller_id=actor.id, branch_id=destination.branch_id, channel="internal", idempotency_key=None)
    db.add_all([debit, credit])
    db.flush()
    entry = post_journal(db, actor, "transaction", debit.id, f"Transfer from {source.account_no} to {destination.account_no}", [
        {"code": "2000", "debit_minor": amount_minor, "branch_id": source.branch_id, "member_account_id": source.id, "member_id": source.member_id, "memo": "Source member deposit"},
        {"code": "2000", "credit_minor": amount_minor, "branch_id": destination.branch_id, "member_account_id": destination.id, "member_id": destination.member_id, "memo": "Destination member deposit"},
    ])
    debit.journal_entry_id = entry.id
    credit.journal_entry_id = entry.id
    record_audit(db, actor.id, "account.transfer", "account", source.id, {"destination_account_id": destination.id, "amount_minor": amount_minor, "transaction_ref": ref})
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        duplicate = _existing(db, key)
        if duplicate:
            return duplicate
        raise
    db.refresh(debit)
    return debit


def post_investment_redemption(db, actor, account_id: str, amount_minor: int, description: str | None, key: str):
    existing = _existing(db, key)
    if existing:
        _assert_same_request(existing, account_id, amount_minor, "investment_redemption")
        return existing
    account = _account_for_update(db, account_id)
    if account.account_type == "fixed_deposit":
        if not account.maturity_date or date.today() < account.maturity_date:
            raise HTTPException(status_code=409, detail="Fixed deposit funds are locked until maturity")
    elif account.account_type != "shares":
        raise HTTPException(status_code=409, detail="Investment redemption is only supported for shares and fixed deposits")
    if amount_minor > account.available_balance_minor:
        raise HTTPException(status_code=409, detail="Redemption amount exceeds the available investment balance")

    account.balance_minor -= amount_minor
    account.available_balance_minor -= amount_minor
    tx = Transaction(
        transaction_ref=f"HL{uuid4().hex[:16].upper()}",
        account_id=account.id,
        transaction_type="investment_redemption",
        amount_minor=amount_minor,
        currency=account.currency,
        description=description or f"Redemption from {account.account_no}",
        teller_id=actor.id,
        branch_id=account.branch_id,
        channel="branch",
        idempotency_key=key,
    )
    db.add(tx)
    db.flush()
    control_code = "2100" if account.account_type == "shares" else "2000"
    entry = post_journal(db, actor, "transaction", tx.id, f"Investment redemption for {account.account_no}", [
        {"code": control_code, "debit_minor": amount_minor, "branch_id": account.branch_id, "member_account_id": account.id, "member_id": account.member_id, "memo": "Investment principal redeemed"},
        {"code": "1000", "credit_minor": amount_minor, "branch_id": account.branch_id, "memo": "Cash paid to member"},
    ])
    tx.journal_entry_id = entry.id
    record_audit(db, actor.id, "account.investment_redeemed", "account", account.id, {"amount_minor": amount_minor, "transaction_ref": tx.transaction_ref})
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        duplicate = _existing(db, key)
        if duplicate:
            return duplicate
        raise
    db.refresh(tx)
    return tx
