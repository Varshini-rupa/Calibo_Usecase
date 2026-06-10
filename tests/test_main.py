
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_check():
    """Verify that the health check endpoint returns 200 and healthy status."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "code": 200}

def test_hello_endpoint():
    """Verify hello endpoint response."""
    response = client.get("/hello")
    assert response.status_code == 200
    assert "message" in response.json()

def test_get_plans():
    """Verify retrieval of HDFC ERGO insurance plans."""
    response = client.get("/api/claims/plans")
    assert response.status_code == 200
    plans = response.json()
    assert isinstance(plans, list)
    assert len(plans) > 0
    # Check that Optima Secure is present
    plan_ids = [p.get("plan_id") for p in plans]
    assert "optima_secure" in plan_ids

def test_login_success():
    """Verify login with correct pre-seeded customer credentials."""
    response = client.post("/api/auth/login", json={
        "email": "customer@hdfcergo.com",
        "password": "password123"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["role"] == "customer"
    assert data["user_id"] == "customer1"
    assert "token" in data

def test_login_invalid_password():
    """Verify login failure with incorrect password."""
    response = client.post("/api/auth/login", json={
        "email": "customer@hdfcergo.com",
        "password": "wrongpassword"
    })
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid password."

def test_login_user_not_found():
    """Verify login failure with non-existent user email."""
    response = client.post("/api/auth/login", json={
        "email": "nonexistent@hdfcergo.com",
        "password": "password123"
    })
    assert response.status_code == 404
    assert response.json()["detail"] == "User account not found."
