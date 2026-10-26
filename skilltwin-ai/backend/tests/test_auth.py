"""Authentication and authorization tests."""
from __future__ import annotations

import uuid


def test_register_login_logout_flow(client):
    email = f"auth_{uuid.uuid4().hex[:8]}@example.com"
    # Register
    r = client.post("/api/v1/auth/register",
                    json={"email": email, "password": "Password123", "full_name": "Auth User"})
    assert r.status_code == 201
    body = r.json()
    assert body["user"]["email"] == email
    assert body["onboarding_required"] is True

    # Duplicate registration
    r = client.post("/api/v1/auth/register",
                    json={"email": email, "password": "Password123", "full_name": "Auth User"})
    assert r.status_code == 409

    # me
    r = client.get("/api/v1/auth/me")
    assert r.status_code == 200
    assert r.json()["email"] == email

    # logout
    r = client.post("/api/v1/auth/logout")
    assert r.status_code == 204

    # After logout the cookie is cleared
    r = client.get("/api/v1/auth/me")
    assert r.status_code == 401

    # login again
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123"})
    assert r.status_code == 200


def test_wrong_password_rejected(client):
    email = f"pw_{uuid.uuid4().hex[:8]}@example.com"
    client.post("/api/v1/auth/register",
                json={"email": email, "password": "Password123", "full_name": "PW"})
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "WrongPassword1"})
    assert r.status_code == 401


def test_weak_password_rejected(client):
    r = client.post("/api/v1/auth/register",
                    json={"email": "weak@example.com", "password": "short", "full_name": "Weak"})
    assert r.status_code == 422


def test_protected_route_requires_auth(client):
    client.cookies.clear()
    r = client.get("/api/v1/skill-twin")
    assert r.status_code == 401


def test_admin_route_forbidden_for_student(student):
    client = student["client"]
    r = client.get("/api/v1/admin/overview")
    assert r.status_code == 403
