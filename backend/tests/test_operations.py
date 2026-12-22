"""Tests for the HELA API surface and core money/loan calculations."""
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
        "/api/transactions/withdraw/{account_id}", "/api/transactions/transfer/{source_account_id}",
        "/api/loans/applications", "/api/loans/{loan_id}/approve",
        "/api/loans/{loan_id}/disburse", "/api/loans/{loan_id}/repay",
        "/api/branches", "/api/products", "/api/staff",
        "/api/accounting/chart", "/api/accounting/trial-balance", "/api/accounting/journals",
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
