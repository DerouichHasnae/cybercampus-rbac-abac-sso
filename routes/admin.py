import csv
import io
from datetime import datetime, timedelta

from flask import (Blueprint, Response, abort, flash, redirect, render_template,
                   request, url_for)
from flask_login import current_user
from sqlalchemy import func

from extensions import db
from models.audit_log import AuditLog
from models.permission import Permission
from models.role import Role
from models.user import User
from security.access_control import permission_required
from security.audit import log_event

bp = Blueprint("admin", __name__, url_prefix="/admin")

VALID_STATUS = ("active", "inactive", "suspended")


@bp.route("")
@permission_required("manage_accounts", roles=("Admin",))
def dashboard():
    stats = {
        "users": User.query.count(),
        "active": User.query.filter_by(account_status="active").count(),
        "denied": AuditLog.query.filter_by(result="DENIED").count(),
        "allowed": AuditLog.query.filter_by(result="ALLOWED").count(),
        "logins": AuditLog.query.filter(AuditLog.action.like("login%"), AuditLog.result == "ALLOWED").count(),
    }
    recent = AuditLog.query.order_by(AuditLog.id.desc()).limit(8).all()
    return render_template("admin.html", stats=stats, recent=recent)


# ------------------------------------------------------------------ Utilisateurs
@bp.route("/users")
@permission_required("manage_accounts")
def users():
    return render_template("users.html", users=User.query.order_by(User.id).all(),
                           roles=Role.query.order_by(Role.id).all())


@bp.route("/users/create", methods=["POST"])
@permission_required("manage_accounts")
def create_user():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    role = db.session.get(Role, request.form.get("role_id", type=int) or 0)
    if not username or role is None or len(password) < 10:
        flash("Champs invalides (mot de passe : 10 caractères minimum).", "danger")
        return redirect(url_for("admin.users"))
    if User.query.filter_by(username=username).first():
        flash("Identifiant déjà utilisé.", "danger")
        return redirect(url_for("admin.users"))
    user = User(username=username, full_name=request.form.get("full_name") or username,
                role_id=role.id, semester=request.form.get("semester", type=int),
                department=request.form.get("department") or None, account_status="active")
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    log_event(current_user, "create_user", f"user:{user.id}", "ALLOWED")
    flash(f"Compte {username} créé.", "success")
    return redirect(url_for("admin.users"))


@bp.route("/users/<int:user_id>/status", methods=["POST"])
@permission_required("manage_accounts")
def set_status(user_id):
    user = db.get_or_404(User, user_id)
    status = request.form.get("status")
    if status not in VALID_STATUS:
        abort(400)
    if user.id == current_user.id:
        flash("Vous ne pouvez pas modifier le statut de votre propre compte.", "warning")
        return redirect(url_for("admin.users"))
    user.account_status = status
    db.session.commit()
    log_event(current_user, "set_status", f"user:{user.id}={status}", "ALLOWED")
    flash(f"{user.username} → {status}", "success")
    return redirect(url_for("admin.users"))


@bp.route("/users/<int:user_id>/role", methods=["POST"])
@permission_required("manage_accounts")
def set_role(user_id):
    user = db.get_or_404(User, user_id)
    role = db.session.get(Role, request.form.get("role_id", type=int) or 0)
    if role is None:
        abort(400)
    if user.id == current_user.id:
        flash("Vous ne pouvez pas modifier votre propre rôle.", "warning")
        return redirect(url_for("admin.users"))
    user.role_id = role.id
    db.session.commit()
    log_event(current_user, "set_role", f"user:{user.id}={role.name}", "ALLOWED")
    flash(f"{user.username} → {role.name}", "success")
    return redirect(url_for("admin.users"))


# ------------------------------------------------------------------ Notes (lecture seule)
@bp.route("/grades")
@permission_required("view_own_record", roles=("Admin",))
def grades():
    """Consultation des notes des étudiants. Aucune route d'écriture n'existe pour l'Admin."""
    from models.grade import Grade
    rows = Grade.query.order_by(Grade.student_id, Grade.course_id).all()
    return render_template("admin_grades.html", grades=rows)


# ------------------------------------------------------------------ Matrice RBAC
@bp.route("/permissions", methods=["GET", "POST"])
@permission_required("manage_accounts")
def permissions():
    roles = Role.query.order_by(Role.id).all()
    perms = Permission.query.order_by(Permission.id).all()
    if request.method == "POST":
        for role in roles:
            wanted = {p for p in perms if request.form.get(f"perm_{role.id}_{p.id}")}
            if role.name == "Admin":
                # Anti-verrouillage : l'Admin garde toujours manage_accounts
                wanted |= {p for p in perms if p.name == "manage_accounts"}
            role.permissions = list(wanted)
        db.session.commit()
        log_event(current_user, "update_permissions", "rbac_matrix", "ALLOWED")
        flash("Matrice RBAC mise à jour.", "success")
        return redirect(url_for("admin.permissions"))
    return render_template("permissions.html", roles=roles, perms=perms)


# ------------------------------------------------------------------ Journaux
def _filtered_logs():
    q = AuditLog.query
    username = request.args.get("username", "").strip()
    result = request.args.get("result", "").strip()
    date_from = request.args.get("date_from", "").strip()
    date_to = request.args.get("date_to", "").strip()
    if username:
        q = q.filter(AuditLog.username == username)
    if result in ("ALLOWED", "DENIED"):
        q = q.filter(AuditLog.result == result)
    try:
        if date_from:
            q = q.filter(AuditLog.timestamp >= datetime.strptime(date_from, "%Y-%m-%d"))
        if date_to:
            q = q.filter(AuditLog.timestamp < datetime.strptime(date_to, "%Y-%m-%d") + timedelta(days=1))
    except ValueError:
        abort(400)
    return q.order_by(AuditLog.id.desc())


@bp.route("/logs")
@permission_required("manage_accounts")
def logs():
    rows = _filtered_logs().limit(300).all()
    top_denied = (db.session.query(AuditLog.username, func.count(AuditLog.id))
                  .filter(AuditLog.result == "DENIED").group_by(AuditLog.username)
                  .order_by(func.count(AuditLog.id).desc()).limit(5).all())
    return render_template("logs.html", logs=rows, top_denied=top_denied, args=request.args)


def _safe_cell(value):
    """Neutralise l'injection de formules CSV (=, +, -, @)."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@") else text


@bp.route("/logs/export.csv")
@permission_required("manage_accounts")
def export_csv():
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "timestamp", "user", "action", "resource", "result", "reason", "ip"])
    for r in _filtered_logs().all():
        writer.writerow([r.id, r.timestamp, _safe_cell(r.username), _safe_cell(r.action),
                         _safe_cell(r.resource), r.result, r.reason or "", r.ip_address or ""])
    log_event(current_user, "export_logs_csv", "audit_logs", "ALLOWED")
    return Response(buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=security_logs.csv"})


@bp.route("/logs/export.pdf")
@permission_required("manage_accounts")
def export_pdf():
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Table, TableStyle

    data = [["ID", "Date", "Utilisateur", "Action", "Ressource", "Résultat", "Raison"]]
    for r in _filtered_logs().limit(500).all():
        data.append([r.id, r.timestamp.strftime("%Y-%m-%d %H:%M:%S") if r.timestamp else "",
                     r.username, r.action, r.resource, r.result, r.reason or ""])
    out = io.BytesIO()
    doc = SimpleDocTemplate(out, pagesize=landscape(A4), title="CyberCampus - Security Logs")
    styles = getSampleStyleSheet()
    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#212529")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
    ]))
    doc.build([Paragraph("CyberCampus - Journaux de sécurité", styles["Title"]), table])
    log_event(current_user, "export_logs_pdf", "audit_logs", "ALLOWED")
    return Response(out.getvalue(), mimetype="application/pdf",
                    headers={"Content-Disposition": "attachment; filename=security_logs.pdf"})
