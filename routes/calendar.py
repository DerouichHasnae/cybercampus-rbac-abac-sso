from flask import Blueprint, render_template
from flask_login import current_user
from sqlalchemy import or_

from models.course import CalendarEvent
from security.access_control import permission_required

bp = Blueprint("calendar", __name__)


@bp.route("/calendar")
@permission_required("view_calendar")
def calendar():
    q = CalendarEvent.query.order_by(CalendarEvent.event_date)
    if current_user.role_name == "Student":
        q = q.filter(or_(CalendarEvent.semester == current_user.semester,
                         CalendarEvent.semester.is_(None)))
    elif current_user.role_name == "Visitor":
        q = q.filter(CalendarEvent.semester.is_(None))   # calendrier public uniquement
    return render_template("calendar.html", events=q.all())
