import sqlite3

import pytest


@pytest.mark.parametrize("email", [
    "", "abc", "a@", "a@b", "a b@example.com", "a..b@example.org",
    "a@-domain.com", "a@domain-.com", "a" * 65 + "@example.org",
])
def test_invalid_email(client, email):
    data = {"email": email, "password": "password123"}
    for route in ("register", "login"):
        assert client.post(f"/auth/{route}", json=data).status_code == 422


@pytest.mark.parametrize("password", ["short", " " * 8, "a" * 129])
def test_invalid_password(client, password):
    data = {"email": "student@example.com", "password": password}
    assert client.post("/auth/register", json=data).status_code == 422


def test_email_registration(client, tmp_path):
    data = {"email": " Student+Chat@Example.com ", "password": "password123"}
    assert client.post("/auth/register", json=data).status_code == 201
    data["email"] = "student+chat@example.com"
    assert client.post("/auth/register", json=data).status_code == 409
    assert client.post("/auth/login", json=data).json()["access_token"]
    with sqlite3.connect(tmp_path / "test.db") as db:
        stored = db.execute("SELECT password_hash FROM users").fetchone()[0]
        assert stored.startswith("$argon2")
    data["password"] = "incorrect"
    assert client.post("/auth/login", json=data).status_code == 401


def test_old_login(client, tmp_path):
    from backend.core.security import passwords

    data = {"username": "student", "password": "password123"}
    assert client.post("/auth/register", json=data).status_code == 422
    with sqlite3.connect(tmp_path / "test.db") as db:
        db.execute("INSERT INTO users(username, password_hash) VALUES (?, ?)",
                   (data["username"], passwords.hash(data["password"])))
    assert client.post("/auth/login", json=data).json()["access_token"]


def test_static_and_health(client):
    assert client.get("/health").json() == {"status": "ok"}
    assert 'type="email"' in client.get("/").text
    for path in ("/api.js", "/validation.js", "/script.js", "/style.css"):
        assert client.get(path).status_code == 200
    assert client.get("/.env").status_code == 404
