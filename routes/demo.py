"""Page de démonstration : lance de VRAIES requêtes interdites pour montrer les refus.
Aucune règle n'est contournée : chaque bouton appelle la route normale, protégée côté serveur."""
from flask import Blueprint, abort, current_app, render_template
from flask_login import login_required

bp = Blueprint("demo", __name__)

# (titre, méthode, url, données, résultat attendu selon l'utilisateur)
SCENARIOS = [
    ("RBAC — Publier une note", "post", "/teacher/grades/publish",
     {"student_id": 4, "course_id": 2, "grade": 18}, "Étudiant/Visiteur : 403 · Enseignant du cours 2 : succès"),
    ("RBAC — Modifier une note", "post", "/teacher/grades/1/edit",
     {"grade": 20}, "Étudiant/Visiteur : 403 · teacher01 : succès"),
    ("RBAC — Gérer les comptes", "get", "/admin/users", {}, "Seul l'Admin est autorisé"),
    ("ABAC propriétaire — Mon dossier (n°1)", "get", "/records/1", {}, "student01 : 200 · student02 : 403"),
    ("ABAC propriétaire — Dossier d'un autre (n°2)", "get", "/records/2", {}, "student01 : 403 · student02 : 200"),
    ("ABAC semestre — Cours S3 (n°2)", "get", "/courses/2", {}, "student01 : 200 · student02 : 403"),
    ("ABAC semestre — Cours S4 (n°3)", "get", "/courses/3", {}, "student01 : 403 · student02 : 200"),
    ("Visiteur — Journaux de sécurité", "get", "/admin/logs", {}, "Admin seulement"),
]


@bp.route("/demo")
@login_required
def demo():
    if not current_app.config["DEMO_MODE"]:
        abort(404)
    return render_template("demo.html", scenarios=SCENARIOS)
