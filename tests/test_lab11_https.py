from flask import Flask

from auth import install_auth


def test_https_deployment_uses_secure_session_cookie(monkeypatch, tmp_path):
    monkeypatch.setenv("STUDY_CATALOG_HTTPS", "1")
    monkeypatch.setenv("STUDY_CATALOG_SECRET_KEY", "test-only-secret")
    monkeypatch.setenv("STUDY_CATALOG_DB", str(tmp_path / "users.db"))
    app = Flask(__name__)
    install_auth(app)
    assert app.config["SESSION_COOKIE_SECURE"] is True
