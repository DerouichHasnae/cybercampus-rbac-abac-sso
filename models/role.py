from extensions import db
from models.permission import Permission, role_permissions


class Role(db.Model):
    __tablename__ = "roles"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(32), unique=True, nullable=False)
    permissions = db.relationship(Permission, secondary=role_permissions, lazy="joined")

    def has_permission(self, perm_name):
        return any(p.name == perm_name for p in self.permissions)
