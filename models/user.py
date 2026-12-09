from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db, login_manager
from models.role import Role


class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    full_name = db.Column(db.String(120))
    password_hash = db.Column(db.String(256), nullable=False)
    role_id = db.Column(db.Integer, db.ForeignKey("roles.id"), nullable=False)
    semester = db.Column(db.Integer, nullable=True)        # étudiants
    department = db.Column(db.String(64), nullable=True)   # enseignants
    account_status = db.Column(db.String(16), nullable=False, default="active")  # active|inactive|suspended
    keycloak_subject = db.Column(db.String(128), unique=True, nullable=True)
    totp_secret = db.Column(db.String(64), nullable=True)
    totp_enabled = db.Column(db.Boolean, default=False)

    role = db.relationship(Role, lazy="joined")

    def set_password(self, password):
        # Hachage sécurisé (scrypt par défaut avec Werkzeug 3)
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def role_name(self):
        return self.role.name if self.role else None


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))
