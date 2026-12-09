from flask import Blueprint, g, redirect, render_template, url_for
from flask_login import current_user

from extensions import db
from models.course import Course
from models.grade import Grade
from models.record import StudentRecord
from security.abac import check_owner_access
from security.access_control import permission_required

bp = Blueprint("student", __name__)


def load_record(record_id):
    return db.get_or_404(StudentRecord, record_id)


@bp.route("/student")
@permission_required("view_own_record", roles=("Student",))
def dashboard():
    courses = Course.query.filter_by(semester=current_user.semester).all()
    record = StudentRecord.query.filter_by(owner_id=current_user.id).first()
    return render_template("student.html", courses=courses, record=record)


@bp.route("/my-record")
@permission_required("view_own_record", roles=("Student",))
def my_record():
    record = StudentRecord.query.filter_by(owner_id=current_user.id).first_or_404()
    return redirect(url_for("student.record_detail", record_id=record.id))


@bp.route("/records")
@permission_required("view_own_record")
def records():
    """Liste uniquement les dossiers que l'utilisateur a le droit de voir (règle ABAC 1)."""
    all_records = StudentRecord.query.order_by(StudentRecord.id).all()
    allowed = [r for r in all_records if check_owner_access(current_user, r)]
    return render_template("records.html", records=allowed)


@bp.route("/records/<int:record_id>")
@permission_required("view_own_record", loader=load_record)
def record_detail(record_id):
    record = g.resource
    grades = Grade.query.filter_by(student_id=record.owner_id, published=True).all()
    return render_template("record_detail.html", record=record, grades=grades)


@bp.route("/grades")
@permission_required("view_own_record", roles=("Student",))
def my_grades():
    grades = Grade.query.filter_by(student_id=current_user.id, published=True).all()
    return render_template("grades.html", grades=grades)
