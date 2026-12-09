"""RBAC : le rôle de l'utilisateur possède-t-il la permission ?
Les permissions sont lues dans SQLite : l'admin peut les modifier sans toucher au code."""


def user_has_permission(user, permission_name):
    if user is None or user.role is None:
        return False
    return user.role.has_permission(permission_name)
