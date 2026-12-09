from flask import (Blueprint, abort, flash, g, redirect, render_template,
                   request, url_for)
from flask_login import current_user

from extensions import db
from models.course import Course
from models.grade import Grade
from models.user import User
from security.access_control import permission_required

bp = Blueprint("teacher", __name__, url_prefix="/teacher")


def _parse_grade_value(raw):
    try:
        value = float(str(raw).replace(",", "."))
    except (TypeError, ValueError):
        abort(400)
    if not 0 <= value <= 20:
        abort(400)
    return value


def load_new_grade():
    """Construit (sans l'enregistrer) la note demandée pour que l'ABAC puisse la juger."""
    try:
        student_id = int(request.form["student_id"])
        course_id = int(request.form["course_id"])
    except (KeyError, ValueError):
        abort(400)
    return Grade(student_id=student_id, course_id=course_id,
                 grade=_parse_grade_value(request.form.get("grade")),
                 published=True, teacher_id=current_user.id)


def load_grade(grade_id):
    return db.get_or_404(Grade, grade_id)


def _my_courses():
    return Course.query.filter_by(teacher_id=current_user.id).order_by(Course.semester).all()


@bp.route("")
@permission_required("publish_grades", roles=("Teacher",))
def dashboard():
    courses = _my_courses()
    return render_template("teacher.html", courses=courses)


@bp.route("/students")
@permission_required("publish_grades")
def students():
    semesters = {c.semester for c in _my_courses()}
    students = User.query.filter(User.semester.in_(semesters)).order_by(User.username).all() if semesters else []
    return render_template("students.html", students=students)


@bp.route("/grades")
@permission_required("edit_grades")
def grades():
    courses = _my_courses()
    ids = [c.id for c in courses]
    grades = Grade.query.filter(Grade.course_id.in_(ids)).all() if ids else []
    semesters = {c.semester for c in courses}
    students = User.query.filter(User.semester.in_(semesters)).order_by(User.username).all() if semesters else []
    return render_template("grades_manage.html", courses=courses, grades=grades, students=students)


@bp.route("/grades/publish", methods=["POST"])
@permission_required("publish_grades", loader=load_new_grade)
def publish_grade():
    grade = g.resource
    exists = Grade.query.filter_by(student_id=grade.student_id, course_id=grade.course_id).first()
    if exists:
        flash("Une note existe déjà pour cet étudiant et ce cours : utilisez « Modifier ».", "warning")
    else:
        db.session.add(grade)
        db.session.commit()
        flash("Note publiée.", "success")
    return redirect(url_for("teacher.grades"))


@bp.route("/grades/<int:grade_id>/edit", methods=["POST"])
@permission_required("edit_grades", loader=load_grade)
def edit_grade(grade_id):
    grade = g.resource
    grade.grade = _parse_grade_value(request.form.get("grade"))
    db.session.commit()
    flash("Note modifiée.", "success")
    return redirect(url_for("teacher.grades"))
