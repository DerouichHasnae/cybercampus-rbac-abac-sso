"""Vérification des identifiants + protection simple contre la force brute."""
import time

from models.user import User

MAX_ATTEMPTS = 5
LOCK_SECONDS = 300
_failed = {}  # username -> (compteur, timestamp du dernier échec)


def _is_locked(username):
    count, last = _failed.get(username, (0, 0))
    if count >= MAX_ATTEMPTS and time.time() - last < LOCK_SECONDS:
        return True
    if count >= MAX_ATTEMPTS:
        _failed.pop(username, None)
    return False


def reset_failures():
    _failed.clear()


def authenticate(username, password):
    """Retourne (user, erreur). erreur ∈ {None, 'locked', 'invalid', 'not_active'}."""
    username = (username or "").strip()
    if _is_locked(username):
        return None, "locked"
    user = User.query.filter_by(username=username).first()
    # Même message pour utilisateur inconnu / mauvais mot de passe (pas d'énumération de comptes)
    if user is None or not user.check_password(password or ""):
        count, _ = _failed.get(username, (0, 0))
        _failed[username] = (count + 1, time.time())
        return None, "invalid"
    _failed.pop(username, None)
    if user.account_status != "active":
        return None, "not_active"
    return user, None
