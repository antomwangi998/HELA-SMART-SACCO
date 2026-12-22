"""Smoke tests for the HELA API foundation."""

from fastapi.testclient import TestClient

from app.main import app
from app.core.security import create_access_token, decode_access_token, hash_password, verify_password

client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "running"


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_database_health_endpoint():
    response = client.get("/api/health/database")
    assert response.status_code == 200
    assert response.json()["database"] == "connected"


def test_auth_routes_are_registered():
    schema = client.get("/openapi.json").json()
    assert "/api/auth/login" in schema["paths"]
    assert "/api/auth/me" in schema["paths"]


def test_password_hashing_and_verification():
    encoded = hash_password("correct-horse-battery-staple")
    assert encoded != "correct-horse-battery-staple"
    assert verify_password("correct-horse-battery-staple", encoded)
    assert not verify_password("wrong-password", encoded)


def test_access_token_round_trip():
    token = create_access_token("test-user-id", "super_admin")
    payload = decode_access_token(token)
    assert payload["sub"] == "test-user-id"
    assert payload["role"] == "super_admin"
