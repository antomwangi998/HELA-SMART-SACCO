"""Tests for the HELA API surface and core money/loan calculations."""
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.loans import calculate_interest

client = TestClient(app)


def test_root_and_health():
    assert client.get("/").json()["status"] == "running"
    assert client.get("/api/health").json()["status"] == "ok"
    assert client.get("/api/health/database").json()["database"] == "connected"


def test_core_routes_are_registered():
    paths = client.get("/openapi.json").json()["paths"]
    expected = [
        "/api/auth/login", "/api/auth/me",
        "/api/members", "/api/members/{member_id}/kyc/approve",
        "/api/accounts", "/api/transactions/deposit/{account_id}",
        "/api/transactions/withdraw/{account_id}", "/api/transactions/transfer/{source_account_id}", "/api/transactions/{transaction_id}/reverse",
        "/api/loans/applications", "/api/loans/{loan_id}/approve", "/api/loans/{loan_id}/schedule",
        "/api/loans/{loan_id}/disburse", "/api/loans/{loan_id}/repay",
        "/api/branches", "/api/products", "/api/staff",
        "/api/accounting/chart", "/api/accounting/trial-balance", "/api/accounting/journals", "/api/accounting/reconciliation/member-balances",
        "/api/payments/mpesa/stk-push", "/api/payments/mpesa/callback",
        "/api/auth/register", "/api/audit", "/api/members/{member_id}", "/api/members/{member_id}/kyc/resubmit", "/api/members/{member_id}/reactivate", "/api/accounts/{account_id}/close", "/api/accounts/{account_id}/redeem", "/api/loans/process-overdue", "/api/branches/{branch_id}/reactivate", "/api/staff/{user_id}/reactivate", "/api/products/{product_id}/reactivate", "/api/me", "/api/me/statement", "/api/me/loans", "/api/me/investments", "/api/me/loan-products", "/api/me/stk_deposit", "/api/me/loan_apply",
    ]
    for path in expected:
        assert path in paths


def test_flat_interest_is_annual_rate_prorated_by_months():
    # KES 10,000 at 12% p.a. for 12 months = KES 1,200 interest.
    assert calculate_interest(1_000_000, 12.0, 12, "flat") == 120_000


def test_zero_interest_reducing_balance():
    assert calculate_interest(1_000_000, 0.0, 12, "reducing_balance") == 0


def test_reducing_balance_interest_is_less_than_flat_interest():
    reducing = calculate_interest(1_000_000, 12.0, 12, "reducing_balance")
    flat = calculate_interest(1_000_000, 12.0, 12, "flat")
    assert 0 < reducing < flat


from types import SimpleNamespace
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from fastapi import HTTPException
from app.database import Base
from app.models.chart_account import ChartAccount
from app.models.journal import JournalLine
from app.services.accounting import post_journal
from app.core.security import encrypt_pii, decrypt_pii, hash_pii
from app.services.mpesa import normalize_ke_phone
from app.services.loans import build_installment_schedule


def test_member_id_encryption_round_trip_and_hash():
    raw = "12345678"
    encrypted = encrypt_pii(raw)
    assert encrypted != raw
    assert decrypt_pii(encrypted) == raw
    assert hash_pii(raw) == hash_pii(" 12345678 ")


def test_general_ledger_posts_balanced_journal():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add_all([
            ChartAccount(code="1000", name="Cash", account_type="asset", normal_balance="debit"),
            ChartAccount(code="2000", name="Member Deposits", account_type="liability", normal_balance="credit"),
        ])
        db.commit()
        entry = post_journal(db, SimpleNamespace(id=None), "test", "source-1", "Test deposit", [
            {"code": "1000", "debit_minor": 5000},
            {"code": "2000", "credit_minor": 5000},
        ])
        db.commit()
        lines = db.scalars(select(JournalLine).where(JournalLine.journal_entry_id == entry.id)).all()
        assert sum(line.debit_minor for line in lines) == 5000
        assert sum(line.credit_minor for line in lines) == 5000
    engine.dispose()


def test_general_ledger_rejects_unbalanced_journal():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        with pytest.raises(HTTPException) as error:
            post_journal(db, SimpleNamespace(id=None), "test", "source-2", "Bad entry", [
                {"code": "1000", "debit_minor": 5000},
                {"code": "2000", "credit_minor": 4000},
            ])
        assert error.value.status_code == 422
    engine.dispose()


def test_mpesa_phone_normalization():
    assert normalize_ke_phone("0712345678") == "254712345678"
    assert normalize_ke_phone("+254712345678") == "254712345678"
    assert normalize_ke_phone("712345678") == "254712345678"


def test_mpesa_rejects_invalid_phone():
    with pytest.raises(HTTPException) as error:
        normalize_ke_phone("12345")
    assert error.value.status_code == 422


from app.models.user import User
from app.models.member import Member
from app.models.account import Account
from app.models.loan import Loan
from app.models.loan_installment import LoanInstallment
from app.models.loan_repayment_allocation import LoanRepaymentAllocation
from app.services.ledger import post_deposit, post_withdrawal, post_transfer
from app.services.reversals import reverse_transaction
from app.services.loans import repay_loan


def _ledger_fixture():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    db = Session(engine)
    actor = User(username="ledger-admin", full_name="Ledger Admin", password_hash="test-hash", role="admin")
    member = Member(member_no="HELA-TEST-001", first_name="Test", last_name="Member", phone="254712345678", kyc_status="approved")
    db.add_all([actor, member])
    db.flush()
    account = Account(account_no="HL-TEST-0001", member_id=member.id, account_type="savings", currency="KES", status="active", balance_minor=0, available_balance_minor=0)
    destination = Account(account_no="HL-TEST-0002", member_id=member.id, account_type="savings", currency="KES", status="active", balance_minor=0, available_balance_minor=0)
    db.add_all([account, destination])
    db.add_all([
        ChartAccount(code="1000", name="Cash", account_type="asset", normal_balance="debit"),
        ChartAccount(code="1010", name="Clearing", account_type="asset", normal_balance="debit"),
        ChartAccount(code="2000", name="Member Deposits", account_type="liability", normal_balance="credit"),
    ])
    db.commit()
    return engine, db, actor, account, destination


def test_deposit_is_idempotent_and_posts_balanced_ledger():
    engine, db, actor, account, _ = _ledger_fixture()
    first = post_deposit(db, actor, account.id, 5000, "Test cash deposit", None, "deposit-key-0001")
    second = post_deposit(db, actor, account.id, 5000, "Test cash deposit", None, "deposit-key-0001")
    db.refresh(account)
    assert first.id == second.id
    assert account.balance_minor == 5000
    lines = db.scalars(select(JournalLine).where(JournalLine.journal_entry_id == first.journal_entry_id)).all()
    assert sum(line.debit_minor for line in lines) == 5000
    assert sum(line.credit_minor for line in lines) == 5000
    engine.dispose()


def test_withdrawal_rejects_overdraft_and_posts_valid_withdrawal():
    engine, db, actor, account, _ = _ledger_fixture()
    post_deposit(db, actor, account.id, 5000, "Test cash deposit", None, "deposit-key-0002")
    with pytest.raises(HTTPException) as error:
        post_withdrawal(db, actor, account.id, 6000, "Too much", None, "withdraw-key-0001")
    assert error.value.status_code == 409
    tx = post_withdrawal(db, actor, account.id, 3000, "Valid withdrawal", None, "withdraw-key-0002")
    db.refresh(account)
    assert account.balance_minor == 2000
    assert tx.journal_entry_id is not None
    engine.dispose()


def test_internal_transfer_moves_both_member_balances_and_journals():
    engine, db, actor, source, destination = _ledger_fixture()
    post_deposit(db, actor, source.id, 8000, "Funding", None, "deposit-key-0003")
    tx = post_transfer(db, actor, source.id, destination.id, 2500, "Internal transfer", "transfer-key-0001")
    db.refresh(source)
    db.refresh(destination)
    assert source.balance_minor == 5500
    assert destination.balance_minor == 2500
    assert tx.journal_entry_id is not None
    engine.dispose()


def test_deposit_reversal_restores_member_balance_and_posts_compensating_entry():
    engine, db, actor, account, _ = _ledger_fixture()
    original = post_deposit(db, actor, account.id, 4500, "Erroneous deposit", None, "deposit-key-0004")
    reversal = reverse_transaction(db, actor, original.id, "Duplicate teller posting")
    db.refresh(account)
    db.refresh(original)
    assert account.balance_minor == 0
    assert original.is_reversed is True
    assert reversal.reversal_of_id == original.id
    lines = db.scalars(select(JournalLine).where(JournalLine.journal_entry_id == reversal.journal_entry_id)).all()
    assert sum(line.debit_minor for line in lines) == sum(line.credit_minor for line in lines) == 4500
    engine.dispose()


def test_flat_loan_schedule_sums_to_approved_principal_and_interest():
    from datetime import date
    rows = build_installment_schedule(1_000_000, 12.0, 12, "flat", date(2026, 1, 31))
    assert len(rows) == 12
    assert sum(row["principal_due_minor"] for row in rows) == 1_000_000
    assert sum(row["interest_due_minor"] for row in rows) == 120_000
    assert rows[0]["due_date"].isoformat() == "2026-02-28"


def test_reducing_balance_schedule_amortizes_principal():
    from datetime import date
    rows = build_installment_schedule(1_000_000, 12.0, 12, "reducing_balance", date(2026, 1, 15))
    assert len(rows) == 12
    assert sum(row["principal_due_minor"] for row in rows) == 1_000_000
    assert sum(row["interest_due_minor"] for row in rows) > 0
    assert sum(row["interest_due_minor"] for row in rows) < 120_000


def test_loan_repayment_allocates_to_schedule_and_reversal_restores_it():
    from datetime import date, timedelta
    engine, db, actor, account, _ = _ledger_fixture()
    account.balance_minor = 10000
    account.available_balance_minor = 10000
    loan = Loan(loan_no="LN-TEST-0001", member_id=account.member_id, principal_amount_minor=10000, approved_amount_minor=10000, interest_rate=12.0, interest_method="flat", term_months=2, status="active", outstanding_principal_minor=10000, outstanding_interest_minor=1000, total_repaid_minor=0, created_by=actor.id)
    db.add(loan)
    db.flush()
    first = LoanInstallment(loan_id=loan.id, installment_no=1, due_date=date.today() + timedelta(days=30), principal_due_minor=5000, interest_due_minor=500)
    second = LoanInstallment(loan_id=loan.id, installment_no=2, due_date=date.today() + timedelta(days=60), principal_due_minor=5000, interest_due_minor=500)
    db.add_all([first, second,
        ChartAccount(code="1100", name="Loans Receivable", account_type="asset", normal_balance="debit"),
        ChartAccount(code="4000", name="Interest Income", account_type="income", normal_balance="credit"),
    ])
    db.commit()
    repayment = repay_loan(db, actor, loan.id, account.id, 6000, "loan-repay-key-001")
    db.refresh(loan)
    db.refresh(account)
    assert loan.outstanding_principal_minor == 5000
    assert loan.outstanding_interest_minor == 0
    assert loan.total_repaid_minor == 6000
    allocations = db.scalars(select(LoanRepaymentAllocation).where(LoanRepaymentAllocation.transaction_id == repayment.id)).all()
    assert sum(x.principal_paid_minor + x.interest_paid_minor for x in allocations) == 6000
    reversal = reverse_transaction(db, actor, repayment.id, "Incorrect repayment entry")
    db.refresh(loan)
    db.refresh(account)
    db.refresh(first)
    db.refresh(second)
    assert account.balance_minor == 10000
    assert loan.outstanding_principal_minor == 10000
    assert loan.outstanding_interest_minor == 1000
    assert loan.total_repaid_minor == 0
    assert first.principal_paid_minor == first.interest_paid_minor == 0
    assert second.principal_paid_minor == second.interest_paid_minor == 0
    assert reversal.reversal_of_id == repayment.id
    engine.dispose()


def test_member_self_registration_phone_login_and_kyc_gate():
    from app.database import get_db
    from app.models.member import Member
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    def override_get_db():
        with Session(engine) as db:
            yield db
    app.dependency_overrides[get_db] = override_get_db
    try:
        registration = client.post("/api/auth/register", json={
            "first_name": "Test", "last_name": "Member", "phone": "0712345678",
            "id_number": "12345678", "email": "portal-test@example.com",
            "password": "strong-password-123",
        })
        assert registration.status_code == 201
        result = registration.json()
        assert result["token"] == result["access_token"]
        assert result["member_no"].startswith("HELA-")
        login = client.post("/api/auth/login", json={"phone": "0712345678", "password": "strong-password-123"})
        assert login.status_code == 200
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        dashboard = client.get("/api/me", headers=headers)
        assert dashboard.status_code == 200
        assert dashboard.json()["kyc_status"] == "pending"
        assert dashboard.json()["balance"] == 0
        assert client.get("/api/me/statement", headers=headers).json()["transactions"] == []
        blocked = client.post("/api/me/loan_apply", headers=headers, json={"amount": 1000, "term_months": 6, "purpose": "Emergency expenses"})
        assert blocked.status_code == 403
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_process_overdue_loans_persists_status():
    from datetime import date, timedelta
    from app.models.loan import Loan
    from app.models.loan_installment import LoanInstallment
    from app.services.loans import process_overdue_loans

    engine, db, actor, account, _ = _ledger_fixture()
    loan = Loan(loan_no="LN-OVERDUE-1", member_id=account.member_id, principal_amount_minor=5000, approved_amount_minor=5000, interest_rate=12.0, interest_method="flat", term_months=1, status="active", outstanding_principal_minor=5000, outstanding_interest_minor=500)
    db.add(loan)
    db.flush()
    installment = LoanInstallment(loan_id=loan.id, installment_no=1, due_date=date.today()-timedelta(days=1), principal_due_minor=5000, interest_due_minor=500)
    db.add(installment)
    db.commit()
    result = process_overdue_loans(db, actor)
    db.refresh(loan)
    db.refresh(installment)
    assert result["installments_marked_overdue"] == 1
    assert loan.status == "overdue"
    assert installment.status == "overdue"
    engine.dispose()
