import jwt
import pytest

from app import security

USER = {"email": "a@example.com", "password": "password123"}


def test_register_never_returns_the_password(client):
    res = client.post("/register", json=USER)
    assert res.status_code == 200
    assert set(res.json()) == {"id", "email"}


def test_duplicate_email_is_rejected(client):
    client.post("/register", json=USER)
    assert client.post("/register", json=USER).status_code == 400


@pytest.mark.parametrize("email, password", [
    ("a@example.com", "short"),
    ("not-an-email", "password123"),
])
def test_bad_registration_is_rejected(client, email, password):
    res = client.post("/register", json={"email": email, "password": password})
    assert res.status_code == 422


@pytest.mark.parametrize("email, password", [
    ("a@example.com", "wrong-password"),
    ("nobody@example.com", "password123"),
])
def test_wrong_login_is_rejected(client, email, password):
    client.post("/register", json=USER)
    res = client.post("/login", data={"username": email, "password": password})
    assert res.status_code == 401


def test_me_returns_the_logged_in_user(client, alice):
    assert client.get("/me", headers=alice).json()["email"] == "alice@example.com"


@pytest.mark.parametrize("method, path", [
    ("GET", "/me"),
    ("GET", "/notes"),
    ("POST", "/notes"),
    ("PUT", "/notes/1"),
    ("DELETE", "/notes/1"),
])
def test_login_is_required(client, method, path):
    assert client.request(method, path).status_code == 401


def test_expired_token_is_rejected(client, monkeypatch):
    user_id = client.post("/register", json=USER).json()["id"]
    monkeypatch.setattr(security, "ACCESS_TOKEN_EXPIRE_MINUTES", -1)
    token = security.create_access_token(user_id)
    res = client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 401


def test_token_signed_with_another_key_is_rejected(client):
    user_id = client.post("/register", json=USER).json()["id"]
    token = jwt.encode({"sub": str(user_id), "exp": 9999999999}, "x" * 32, algorithm="HS256")
    res = client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 401