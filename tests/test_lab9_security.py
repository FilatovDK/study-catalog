import importlib
import sqlite3

import pytest
import pyotp
from werkzeug.security import generate_password_hash


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("STUDY_CATALOG_DB", str(tmp_path / "users.db"))
    monkeypatch.setenv("STUDY_CATALOG_SECRET_KEY", "test-secret-only")
    monkeypatch.setenv("STUDY_CATALOG_PUBLIC_CATALOG", "1")
    app_module = importlib.import_module("app")
    app_module.app.config.update(TESTING=True, DATABASE=str(tmp_path / "users.db"))
    with app_module.app.app_context():
        from auth import connect_db
        with connect_db() as db:
            db.execute(
                "INSERT INTO users(username, password_hash, totp_secret, is_active, role) VALUES (?, ?, ?, 1, 'user')",
                ("student", generate_password_hash("example-password"), "JBSWY3DPEHPK3PXP"),
            )
            db.execute(
                "INSERT INTO users(username, password_hash, totp_secret, is_active, role) VALUES (?, ?, ?, 1, 'admin')",
                ("teacher", generate_password_hash("example-password"), "JBSWY3DPEHPK3PXP"),
            )
    return app_module.app.test_client()


def test_role_access_and_security_headers(client):
    public = client.get("/")
    assert public.status_code == 200
    assert public.headers["X-Content-Type-Options"] == "nosniff"
    assert public.headers["X-Frame-Options"] == "DENY"
    assert client.get("/admin").status_code == 302

    with client.session_transaction() as session:
        session["user_id"] = 1
    assert client.get("/admin").status_code == 403

    with client.session_transaction() as session:
        session["user_id"] = 2
    response = client.get("/admin")
    assert response.status_code == 200
    assert "Администрирование".encode() in response.data


def test_existing_users_migrate_to_regular_role(tmp_path, monkeypatch):
    db_path = tmp_path / "old.db"
    with sqlite3.connect(db_path) as db:
        db.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT, password_hash TEXT, totp_secret TEXT, is_active INTEGER, created_at TEXT)")
        db.execute("INSERT INTO users VALUES (1, 'old', 'hash', 'secret', 1, '2026-01-01')")
    monkeypatch.setenv("STUDY_CATALOG_DB", str(db_path))
    from flask import Flask
    from auth import connect_db
    app = Flask(__name__)
    app.config["DATABASE"] = str(db_path)
    with app.app_context():
        row = connect_db().execute("SELECT role FROM users WHERE id = 1").fetchone()
    assert row["role"] == "user"


def test_loader_verification_file(client, monkeypatch):
    monkeypatch.setenv("LOADER_IO_VERIFY_TOKEN", "sample-token")
    assert client.get("/loaderio-sample-token.txt").data == b"loaderio-sample-token\n"
    assert client.get("/loaderio-other.txt").status_code == 404


def test_admin_password_and_mfa_login(client):
    client.get("/login")
    with client.session_transaction() as session:
        csrf = session["csrf_token"]
    first = client.post(
        "/login", data={"username": "teacher", "password": "example-password", "csrf_token": csrf}
    )
    assert first.status_code == 302
    assert first.headers["Location"].endswith("/login/mfa")
    assert client.get("/admin").status_code == 302
    client.get("/login/mfa")
    with client.session_transaction() as session:
        csrf = session["csrf_token"]
    second = client.post(
        "/login/mfa", data={"code": pyotp.TOTP("JBSWY3DPEHPK3PXP").now(), "csrf_token": csrf}
    )
    assert second.status_code == 302
    assert client.get("/admin").status_code == 200
