import secrets

import click
from flask import Flask, abort, g, jsonify, redirect, render_template, request, session, url_for
from flask_login import current_user

from config import Config
from extensions import db, login_manager
from security.rbac import user_has_permission


def create_app(config_object=Config):
    app = Flask(__name__)
    app.config.from_object(config_object)
    if not app.config["CSRF_ENABLED"] and not app.config.get("TESTING"):
        app.logger.warning("⚠ CSRF DÉSACTIVÉ : à utiliser uniquement pour des tests locaux (Postman).")

    db.init_app(app)
    login_manager.init_app(app)

    import models  # noqa: F401  (enregistre les modèles + user_loader)
    from routes import admin, auth, calendar, courses, demo, sso, student, teacher, visitor
    for module in (auth, courses, calendar, student, teacher, admin, visitor, sso, demo):
        app.register_blueprint(module.bp)
    sso.init_sso(app)

    # ---------- Non authentifié : 401 pour /api, sinon redirection vers /login ----------
    @login_manager.unauthorized_handler
    def unauthorized():
        if request.path.startswith("/api/"):
            return jsonify(error="authentication required"), 401
        return redirect(url_for("auth.login"))

    # ---------- Protection CSRF ----------
    @app.before_request
    def csrf_protect():
        if not app.config["CSRF_ENABLED"]:
            return
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            token = session.get("_csrf")
            sent = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
            if not token or not sent or not secrets.compare_digest(token, sent):
                abort(400, "CSRF token invalide")

    @app.context_processor
    def inject_helpers():
        def csrf_token():
            if "_csrf" not in session:
                session["_csrf"] = secrets.token_hex(16)
            return session["_csrf"]

        def can(permission):   # affichage du menu uniquement (le vrai contrôle est côté serveur)
            return current_user.is_authenticated and user_has_permission(current_user, permission)

        return dict(csrf_token=csrf_token, can=can, demo_mode=app.config["DEMO_MODE"])

    # ---------- En-têtes de sécurité ----------
    @app.after_request
    def security_headers(resp):
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "same-origin"
        resp.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' https://cdn.jsdelivr.net 'unsafe-inline'; "
            "script-src 'self' https://cdn.jsdelivr.net; img-src 'self' data:")
        return resp

    # ---------- Pages d'erreur ----------
    @app.errorhandler(403)
    def forbidden(e):
        reasons = {
            "rbac_denied": "Votre rôle ne possède pas la permission nécessaire (RBAC).",
            "abac_denied": "Les attributs de la ressource ne vous autorisent pas l'accès : propriétaire du dossier, semestre ou enseignant du cours (ABAC).",
            "account_not_active": "Votre compte n'est pas actif (ABAC : statut du compte).",
            "role_mismatch": "Cette page est réservée à un autre profil.",
        }
        reason = g.get("denial_reason")
        return render_template("error.html", code=403, message="Access Denied",
                               detail=reasons.get(reason), reason=reason), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template("error.html", code=404, message="Page introuvable"), 404

    @app.errorhandler(400)
    def bad_request(e):
        return render_template("error.html", code=400, message="Requête invalide"), 400

    # ---------- Commande : flask --app app seed ----------
    @app.cli.command("seed")
    def seed_command():
        """(Ré)initialise la base avec les données de démonstration."""
        from seed import DEMO_PASSWORD, seed
        seed()
        click.echo(f"Base initialisée. Mot de passe de démo : {DEMO_PASSWORD}")

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
