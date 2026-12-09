import pyotp
from flask import (Blueprint, current_app, flash, redirect, render_template,
                   request, session, url_for)
from flask_login import current_user, login_required, login_user, logout_user

from extensions import db
from models.user import User
from security.audit import log_event
from security.authentication import authenticate

bp = Blueprint("auth", __name__)

DASHBOARDS = {
    "Admin": "admin.dashboard",
    "Teacher": "teacher.dashboard",
    "Student": "student.dashboard",
    "Visitor": "visitor.dashboard",
}


def _finish_login(user, method="password"):
    session.clear()
    login_user(user)
    session.permanent = True
    log_event(user, f"login_{method}", "session", "ALLOWED")
    return redirect(url_for("auth.dashboard"))


@bp.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("auth.dashboard"))
    return redirect(url_for("auth.login"))


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        user, error = authenticate(username, request.form.get("password", ""))
        if error:
            log_event(None, "login", "session", "DENIED", error, username=username)
            messages = {
                "locked": "Trop de tentatives. Réessayez dans quelques minutes.",
                "not_active": "Ce compte n'est pas actif.",
                "invalid": "Identifiants invalides.",
            }
            flash(messages[error], "danger")
            return render_template("login.html", sso=current_app.config["KEYCLOAK_ENABLED"]), 401
        if user.totp_enabled:
            session.clear()
            session["pre_2fa_user"] = user.id
            return redirect(url_for("auth.login_2fa"))
        return _finish_login(user)
    return render_template("login.html", sso=current_app.config["KEYCLOAK_ENABLED"])


@bp.route("/login/2fa", methods=["GET", "POST"])
def login_2fa():
    uid = session.get("pre_2fa_user")
    if not uid:
        return redirect(url_for("auth.login"))
    user = db.session.get(User, uid)
    if request.method == "POST":
        code = request.form.get("code", "").strip()
        if user and pyotp.TOTP(user.totp_secret).verify(code, valid_window=1):
            return _finish_login(user, "2fa")
        log_event(None, "login_2fa", "session", "DENIED", "bad_code",
                  username=user.username if user else None)
        flash("Code invalide.", "danger")
        return render_template("login_2fa.html"), 401
    return render_template("login_2fa.html")


@bp.route("/2fa/setup", methods=["GET", "POST"])
@login_required
def setup_2fa():
    if request.method == "POST":
        secret = session.get("new_totp_secret")
        code = request.form.get("code", "").strip()
        if secret and pyotp.TOTP(secret).verify(code, valid_window=1):
            current_user.totp_secret = secret
            current_user.totp_enabled = True
            db.session.commit()
            session.pop("new_totp_secret", None)
            log_event(current_user, "enable_2fa", "account", "ALLOWED")
            flash("2FA activée.", "success")
            return redirect(url_for("auth.dashboard"))
        flash("Code invalide.", "danger")
    secret = session.setdefault("new_totp_secret", pyotp.random_base32())
    uri = pyotp.TOTP(secret).provisioning_uri(name=current_user.username, issuer_name="CyberCampus")
    return render_template("setup_2fa.html", secret=secret, uri=uri)


@bp.route("/dashboard")
@login_required
def dashboard():
    endpoint = DASHBOARDS.get(current_user.role_name)
    if not endpoint:
        return redirect(url_for("auth.login"))
    return redirect(url_for(endpoint))


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    log_event(current_user, "logout", "session", "ALLOWED")
    logout_user()
    session.clear()
    flash("Vous êtes déconnecté.", "info")
    return redirect(url_for("auth.login"))
