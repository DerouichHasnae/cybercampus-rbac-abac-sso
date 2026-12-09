"""Journalisation des événements de sécurité (table audit_logs)."""
from flask import request

from extensions import db
from models.audit_log import AuditLog


def log_event(user, action, resource, result, reason=None, username=None):
    """Enregistre un événement. `user` peut être None (visiteur non authentifié)."""
    uid = getattr(user, "id", None) if user is not None and getattr(user, "is_authenticated", False) else None
    uname = username or (getattr(user, "username", None) if uid else "anonymous")
    entry = AuditLog(
        user_id=uid,
        username=uname,
        action=action,
        resource=resource,
        result=result,
        reason=reason,
        ip_address=request.remote_addr if request else None,
    )
    db.session.add(entry)
    db.session.commit()
    return entry
