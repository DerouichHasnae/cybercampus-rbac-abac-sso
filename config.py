import os


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///cybercampus.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Cookies de session durcis
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = False      # passer à True derrière HTTPS en production
    PERMANENT_SESSION_LIFETIME = 3600  # 1 heure

    # Protection CSRF : active par défaut. Pour des tests Postman : set CSRF_ENABLED=0 (jamais en production)
    CSRF_ENABLED = os.environ.get("CSRF_ENABLED", "1") != "0"
    DEMO_MODE = os.environ.get("DEMO_MODE", "1") == "1"   # page de démonstration des refus

    # Keycloak / OpenID Connect
    KEYCLOAK_ENABLED = os.environ.get("KEYCLOAK_ENABLED", "0") == "1"
    KEYCLOAK_SERVER_URL = os.environ.get("KEYCLOAK_SERVER_URL", "http://localhost:8080")
    KEYCLOAK_REALM = os.environ.get("KEYCLOAK_REALM", "cybercampus")
    KEYCLOAK_CLIENT_ID = os.environ.get("KEYCLOAK_CLIENT_ID", "cybercampus-flask")
    KEYCLOAK_CLIENT_SECRET = os.environ.get("KEYCLOAK_CLIENT_SECRET", "")


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    CSRF_ENABLED = False
    SECRET_KEY = "test-secret"
