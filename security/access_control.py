"""Point d'entrée UNIQUE : Access = Authentification ∧ RBAC ∧ ABAC."""
from dataclasses import dataclass
from functools import wraps

from flask import abort, g
from flask_login import current_user

from extensions import login_manager
from models.course import Course
from models.grade import Grade
from models.record import StudentRecord
from security.abac import check_abac, check_account_status
from security.audit import log_event
from security.rbac import user_has_permission


@dataclass
class Decision:
    allowed: bool
    reason: str

    def __bool__(self):
        return self.allowed


def authorize(user, permission, resource=None, roles=None):
    # 1. Authentification
    if user is None or not user.is_authenticated:
        return Decision(False, "not_authenticated")
    # 2. ABAC règle 3 : compte actif (valable pour TOUTES les routes protégées)
    if not check_account_status(user):
        return Decision(False, "account_not_active")
    # 3. Restriction de rôle (ex. tableau de bord réservé à un profil)
    if roles and user.role_name not in roles:
        return Decision(False, "role_mismatch")
    # 4. RBAC
    if not user_has_permission(user, permission):
        return Decision(False, "rbac_denied")
    # 5. ABAC sur les attributs de la ressource
    if resource is not None and not check_abac(user, permission, resource):
        return Decision(False, "abac_denied")
    return Decision(True, "ok")


def resource_label(resource):
    if isinstance(resource, StudentRecord):
        return f"record:{resource.id}"
    if isinstance(resource, Course):
        return f"course:{resource.id}"
    if isinstance(resource, Grade):
        return f"grade:{resource.id or 'new'}"
    return "-"


def permission_required(permission, loader=None, roles=None):
    """Décorateur à placer sous @app.route / @bp.route.
    loader(**kwargs) -> ressource (peut faire abort(404))."""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            # Non authentifié : on ne charge PAS la ressource (évite de révéler son existence via 404)
            if not current_user.is_authenticated:
                log_event(None, permission, fn.__name__, "DENIED", "not_authenticated")
                return login_manager.unauthorized()
            resource = loader(**kwargs) if loader else None
            g.resource = resource
            decision = authorize(current_user, permission, resource, roles)
            label = resource_label(resource) if resource is not None else fn.__name__
            log_event(current_user, permission, label,
                      "ALLOWED" if decision else "DENIED", decision.reason)
            if not decision:
                g.denial_reason = decision.reason
                if decision.reason == "not_authenticated":
                    return login_manager.unauthorized()   # redirection vers /login (ou 401 pour /api)
                abort(403)
            return fn(*args, **kwargs)
        return wrapper
    return decorator
