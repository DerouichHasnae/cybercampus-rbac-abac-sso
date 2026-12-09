from flask import Blueprint, render_template

from models.course import CalendarEvent, Course
from security.access_control import permission_required

bp = Blueprint("visitor", __name__, url_prefix="/visitor")


@bp.route("")
@permission_required("view_calendar", roles=("Visitor",))
def dashboard():
    courses = Course.query.filter_by(is_public=True).all()
    events = CalendarEvent.query.filter(CalendarEvent.semester.is_(None)).order_by(CalendarEvent.event_date).all()
    return render_template("visitor.html", courses=courses, events=events)
