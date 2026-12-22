"""Balanced journal posting service for all posted financial transactions."""
from uuid import uuid4
from fastapi import HTTPException
from sqlalchemy import select
from app.models.chart_account import ChartAccount
from app.models.journal import JournalEntry, JournalLine


def post_journal(db, actor, source_type: str, source_id: str, description: str, lines: list[dict]) -> JournalEntry:
    total_debits = sum(int(line.get("debit_minor", 0)) for line in lines)
    total_credits = sum(int(line.get("credit_minor", 0)) for line in lines)
    if not lines or total_debits <= 0 or total_debits != total_credits:
        raise HTTPException(status_code=422, detail="Journal entry must contain equal, positive debit and credit totals")
    existing = db.scalar(select(JournalEntry).where(JournalEntry.source_type == source_type, JournalEntry.source_id == source_id))
    if existing:
        return existing
    codes = {line["code"] for line in lines}
    accounts = db.scalars(select(ChartAccount).where(ChartAccount.code.in_(codes), ChartAccount.is_active.is_(True))).all()
    by_code = {account.code: account for account in accounts}
    missing = codes - set(by_code)
    if missing:
        raise HTTPException(status_code=503, detail=f"Missing active chart accounts: {', '.join(sorted(missing))}. Run the chart-of-accounts seed script.")
    entry = JournalEntry(entry_no=f"JE-{uuid4().hex[:14].upper()}", source_type=source_type, source_id=source_id, description=description, status="posted", posted_by=actor.id)
    db.add(entry)
    db.flush()
    for item in lines:
        db.add(JournalLine(journal_entry_id=entry.id, chart_account_id=by_code[item["code"]].id, debit_minor=int(item.get("debit_minor", 0)), credit_minor=int(item.get("credit_minor", 0)), branch_id=item.get("branch_id"), member_id=item.get("member_id"), member_account_id=item.get("member_account_id"), loan_id=item.get("loan_id"), memo=item.get("memo")))
    return entry
