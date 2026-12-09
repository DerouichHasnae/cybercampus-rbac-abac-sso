from extensions import db
from models import User


def test_T3_student_sees_own_record(client, login):
    login(client, "student01")
    assert client.get("/records/1").status_code == 200


def test_T4_student_cannot_see_other_record(client, login):
    login(client, "student01")
    assert client.get("/records/2").status_code == 403


def test_admin_sees_any_record(client, login):
    login(client, "admin01")
    assert client.get("/records/2").status_code == 200


def test_T5_semester_rule(client, login):
    login(client, "student01")                    # S3
    assert client.get("/courses/2").status_code == 200   # cours S3
    assert client.get("/courses/3").status_code == 403   # cours S4 non public
    assert client.get("/courses/4").status_code == 403   # même un cours public d'un autre semestre


def test_visitor_only_public_courses(client, login):
    login(client, "visitor01")
    assert client.get("/courses/1").status_code == 200   # public
    assert client.get("/courses/2").status_code == 403   # privé


def test_T6_disabled_account_blocked_even_with_open_session(client, login, app):
    login(client, "student01")
    assert client.get("/courses/2").status_code == 200
    u = User.query.filter_by(username="student01").first()
    u.account_status = "suspended"
    db.session.commit()
    assert client.get("/courses/2").status_code == 403
    assert client.get("/records/1").status_code == 403


def test_T7_teacher_publishes_authorized_grade(client, login):
    from models import Grade, User
    login(client, "teacher01")
    s3 = User.query.filter_by(username="student03").first()   # S3, cours 2 = S3 de teacher01
    r = client.post("/teacher/grades/publish", data={"student_id": s3.id, "course_id": 2, "grade": 16})
    assert r.status_code == 302
    assert Grade.query.filter_by(student_id=s3.id, course_id=2).first().grade == 16


def test_teacher_cannot_grade_other_teachers_course(client, login):
    login(client, "teacher01")
    r = client.post("/teacher/grades/publish", data={"student_id": 5, "course_id": 3, "grade": 10})
    assert r.status_code == 403


def test_teacher_cannot_grade_student_of_wrong_semester(client, login):
    login(client, "teacher01")
    r = client.post("/teacher/grades/publish", data={"student_id": 5, "course_id": 2, "grade": 10})  # student02 = S4
    assert r.status_code == 403


def test_teacher_record_access_limited_to_taught_semester(client, login):
    login(client, "teacher01")                    # enseigne en S3
    assert client.get("/records/1").status_code == 200   # student01 S3
    assert client.get("/records/2").status_code == 403   # student02 S4


def test_grade_value_validation(client, login):
    login(client, "teacher01")
    r = client.post("/teacher/grades/1/edit", data={"grade": 99})
    assert r.status_code == 400
