from extensions import db
from models import AuditLog, User
from security.authentication import MAX_ATTEMPTS


def test_login_ok_redirects_to_dashboard(client, login):
    r = login(client, "student01")
    assert r.status_code == 302 and r.headers["Location"].endswith("/dashboard")
    r = client.get("/dashboard")
    assert r.headers["Location"].endswith("/student")


def test_wrong_password(client, login):
    r = login(client, "student01", "mauvais")
    assert r.status_code == 401


def test_inactive_account_cannot_login(client, login):
    assert login(client, "student03").status_code == 401


def test_password_is_hashed(app):
    u = User.query.filter_by(username="student01").first()
    assert "CyberCampus" not in u.password_hash and u.check_password("CyberCampus#2026")


def test_bruteforce_lock(client, login):
    for _ in range(MAX_ATTEMPTS):
        login(client, "student01", "x")
    assert login(client, "student01").status_code == 401   # même avec le bon mot de passe


def test_T9_unauthenticated_redirects(client):
    r = client.get("/records/1")
    assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_logout_requires_post(client, login):
    login(client, "student01")
    assert client.get("/logout").status_code == 405
    assert client.post("/logout").status_code == 302
    assert client.get("/student").status_code == 302    # session fermée


def test_events_are_logged(client, login):
    login(client, "student01")
    client.get("/records/2")
    entry = AuditLog.query.filter_by(action="view_own_record", result="DENIED").first()
    assert entry and entry.username == "student01" and entry.resource == "record:2"
