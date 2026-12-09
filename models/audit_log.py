from datetime import datetime, timezone

from extensions import db


class AuditLog(db.Model):
    __tablename__ = "audit_logs"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, nullable=True)
    username = db.Column(db.String(64))
    action = db.Column(db.String(64), nullable=False)
    resource = db.Column(db.String(128))
    result = db.Column(db.String(16), nullable=False)  # ALLOWED | DENIED
    reason = db.Column(db.String(64))
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    ip_address = db.Column(db.String(64))
