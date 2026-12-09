def test_T1_student_cannot_publish_grade(client, login):
    login(client, "student01")
    r = client.post("/teacher/grades/publish", data={"student_id": 1, "course_id": 1, "grade": 12})
    assert r.status_code == 403


def test_T2_student_cannot_edit_grade(client, login):
    login(client, "student01")
    r = client.post("/teacher/grades/1/edit", data={"grade": 20})
    assert r.status_code == 403


def test_T8_visitor_cannot_manage_accounts(client, login):
    login(client, "visitor01")
    assert client.get("/admin/users").status_code == 403
    assert client.post("/admin/users/4/status", data={"status": "suspended"}).status_code == 403


def test_student_cannot_open_admin_or_logs(client, login):
    login(client, "student01")
    for url in ("/admin", "/admin/permissions", "/admin/logs", "/admin/logs/export.csv"):
        assert client.get(url).status_code == 403


def test_visitor_cannot_see_records_or_grades(client, login):
    login(client, "visitor01")
    assert client.get("/records").status_code == 403
    assert client.get("/grades").status_code == 403


def test_admin_matrix_change_takes_effect_without_code_change(client, login, app):
    from models import Permission, Role
    login(client, "admin01")
    roles = Role.query.all()
    perms = Permission.query.all()
    # On retire view_calendar du rôle Visitor
    data = {}
    for r in roles:
        for p in perms:
            if r.has_permission(p.name) and not (r.name == "Visitor" and p.name == "view_calendar"):
                data[f"perm_{r.id}_{p.id}"] = "on"
    assert client.post("/admin/permissions", data=data).status_code == 302
    client.post("/logout")
    login(client, "visitor01")
    assert client.get("/calendar").status_code == 403


def test_admin_cannot_remove_own_manage_accounts(client, login):
    from models import Permission, Role
    login(client, "admin01")
    assert client.post("/admin/permissions", data={}).status_code == 302   # tout décoché
    assert client.get("/admin/users").status_code == 200                   # pas de verrouillage


def test_admin_cannot_publish_or_edit_grades(client, login):
    login(client, "admin01")
    r = client.post("/teacher/grades/publish", data={"student_id": 4, "course_id": 2, "grade": 18})
    assert r.status_code == 403
    r = client.post("/teacher/grades/1/edit", data={"grade": 20})
    assert r.status_code == 403
    assert client.get("/teacher/grades").status_code == 403


def test_admin_can_view_grades_read_only(client, login):
    login(client, "admin01")
    r = client.get("/admin/grades")
    assert r.status_code == 200
    assert b"student01" in r.data and b"Algorithmique" in r.data   

def test_admin_cannot_write_grades_even_if_matrix_is_changed(client, login):
    """L'ABAC bloque l'Admin même s'il se redonne la permission dans la matrice."""
    from models import Permission, Role
    login(client, "admin01")
    data = {}
    for r in Role.query.all():
        for p in Permission.query.all():
            if r.has_permission(p.name) or (r.name == "Admin" and p.name in ("publish_grades", "edit_grades")):
                data[f"perm_{r.id}_{p.id}"] = "on"
    client.post("/admin/permissions", data=data)
    r = client.post("/teacher/grades/1/edit", data={"grade": 20})
    assert r.status_code == 403


def test_teacher_cannot_view_admin_grades(client, login):
    login(client, "teacher01")
    assert client.get("/admin/grades").status_code == 403
