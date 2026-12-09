from models import User
from security.access_control import authorize


def _u(name):
    return User.query.filter_by(username=name).first()


def test_authorize_combines_layers(app):
    from models import StudentRecord
    s1, s2 = _u("student01"), _u("student02")
    rec_1 = StudentRecord.query.filter_by(owner_id=s1.id).first()
    assert authorize(s1, "view_own_record", rec_1)
    d = authorize(s2, "view_own_record", rec_1)
    assert not d and d.reason == "abac_denied"
    d = authorize(s1, "publish_grades")
    assert not d and d.reason == "rbac_denied"
    d = authorize(_u("student03"), "view_courses")
    assert not d and d.reason == "account_not_active"


def test_csrf_enforced_when_enabled(app, login):
    app.config["CSRF_ENABLED"] = True
    c = app.test_client()
    assert c.post("/login", data={"username": "student01", "password": "x"}).status_code == 400


def test_security_headers(client):
    r = client.get("/login")
    assert r.headers["X-Frame-Options"] == "DENY"


def test_csv_export_neutralizes_formulas(client, login):
    login(client, "admin01")
    client.post("/login", data={"username": "=cmd()", "password": "x"})
    body = client.get("/admin/logs/export.csv").data.decode()
    assert "'=cmd()" in body and ",=cmd()" not in body


def test_pdf_export(client, login):
    login(client, "admin01")
    r = client.get("/admin/logs/export.pdf")
    assert r.status_code == 200 and r.data[:4] == b"%PDF"


def test_403_page_shows_reason(client, login):
    login(client, "student01")
    r = client.post("/teacher/grades/publish", data={"student_id": 4, "course_id": 2, "grade": 18})
    assert r.status_code == 403
    assert b"Access Denied" in r.data and b"rbac_denied" in r.data
    r = client.get("/records/2")
    assert r.status_code == 403 and b"abac_denied" in r.data


def test_demo_page(client, login):
    login(client, "student01")
    assert client.get("/demo").status_code == 200
