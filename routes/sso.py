"""SSO Keycloak (OpenID Connect, Authorization Code + PKCE) via Authlib.
Le rôle CyberCampus n'est JAMAIS lu depuis le token : il vient de notre base de données."""
from authlib.integrations.flask_client import OAuth
from flask import Blueprint, current_app, flash, redirect, session, url_for
from flask_login import login_user

from extensions import db
from models.role import Role
from models.user import User
from security.audit import log_event

bp = Blueprint("sso", __name__, url_prefix="/sso")
oauth = OAuth()


def init_sso(app):
    if not app.config["KEYCLOAK_ENABLED"]:
        return
    oauth.init_app(app)
    base = f"{app.config['KEYCLOAK_SERVER_URL']}/realms/{app.config['KEYCLOAK_REALM']}"
    oauth.register(
        name="keycloak",
        client_id=app.config["KEYCLOAK_CLIENT_ID"],
        client_secret=app.config["KEYCLOAK_CLIENT_SECRET"],
        server_metadata_url=f"{base}/.well-known/openid-configuration",
        client_kwargs={"scope": "openid profile email", "code_challenge_method": "S256"},
    )


@bp.route("/login")
def sso_login():
    if not current_app.config["KEYCLOAK_ENABLED"]:
        flash("SSO non activé.", "warning")
        return redirect(url_for("auth.login"))
    return oauth.keycloak.authorize_redirect(url_for("sso.callback", _external=True))


@bp.route("/callback")
def callback():
    if not current_app.config["KEYCLOAK_ENABLED"]:
        return redirect(url_for("auth.login"))
    try:
        token = oauth.keycloak.authorize_access_token()   # vérifie state, nonce, signature, PKCE
    except Exception as exc:
        log_event(None, "login_sso", "keycloak", "DENIED", "token_error")
        flash("Échec de l'authentification SSO.", "danger")
        return redirect(url_for("auth.login"))

    info = token.get("userinfo") or {}
    sub = info.get("sub")
    username = info.get("preferred_username")
    if not sub:
        flash("Réponse SSO invalide.", "danger")
        return redirect(url_for("auth.login"))

    user = User.query.filter_by(keycloak_subject=sub).first()
    if user is None and username:
        # Liaison avec un compte local existant (même identifiant)
        user = User.query.filter_by(username=username).first()
        if user and user.keycloak_subject is None:
            user.keycloak_subject = sub
            db.session.commit()
        elif user:
            user = None
    if user is None:
        # Nouveau compte : rôle le plus faible par défaut (Visitor)
        visitor = Role.query.filter_by(name="Visitor").first()
        user = User(username=username or f"kc_{sub[:8]}", full_name=info.get("name"),
                    password_hash="!", role_id=visitor.id, account_status="active",
                    keycloak_subject=sub)
        db.session.add(user)
        db.session.commit()

    if user.account_status != "active":
        log_event(None, "login_sso", "keycloak", "DENIED", "not_active", username=user.username)
        flash("Ce compte n'est pas actif.", "danger")
        return redirect(url_for("auth.login"))

    session.clear()
    login_user(user)
    session.permanent = True
    log_event(user, "login_sso", "keycloak", "ALLOWED")
    return redirect(url_for("auth.dashboard"))
