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
        "/api/loans/applications", "/api/loans/{loan_id}/approve",
        "/api/loans/{loan_id}/disburse", "/api/loans/{loan_id}/repay",
        "/api/branches", "/api/products", "/api/staff",
        "/api/accounting/chart", "/api/accounting/trial-balance", "/api/accounting/journals", "/api/accounting/reconciliation/member-balances",
        "/api/payments/mpesa/stk-push", "/api/payments/mpesa/callback",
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
