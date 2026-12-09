from flask import Blueprint, g, render_template
from flask_login import current_user

from extensions import db
from models.course import Course
from security.access_control import permission_required

bp = Blueprint("courses", __name__)


def load_course(course_id):
    return db.get_or_404(Course, course_id)


def visible_courses(user):
    """Liste filtrée selon les mêmes règles ABAC que l'accès individuel."""
    q = Course.query.order_by(Course.semester, Course.title)
    if user.role_name == "Student":
        q = q.filter(Course.semester == user.semester)
    elif user.role_name == "Teacher":
        q = q.filter(Course.teacher_id == user.id)
    elif user.role_name == "Visitor":
        q = q.filter(Course.is_public.is_(True))
    return q.all()


@bp.route("/courses")
@permission_required("view_courses")
def list_courses():
    return render_template("courses.html", courses=visible_courses(current_user))


@bp.route("/courses/<int:course_id>")
@permission_required("view_courses", loader=load_course)
def course_detail(course_id):
    return render_template("course_detail.html", course=g.resource)
