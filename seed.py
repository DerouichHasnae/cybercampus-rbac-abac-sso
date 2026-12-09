"""Données de démonstration : rôles, permissions (matrice RBAC), utilisateurs, cours, dossiers, notes."""
from datetime import date

from extensions import db
from models import (CalendarEvent, Course, Grade, Permission, Role,
                    StudentRecord, User)

DEMO_PASSWORD = "CyberCampus#2026"   # MOT DE PASSE DE DÉMO UNIQUEMENT

PERMISSIONS = {
    "view_courses": "Consulter un cours",
    "publish_grades": "Publier une note",
    "edit_grades": "Modifier une note",
    "view_own_record": "Voir un dossier étudiant",
    "manage_accounts": "Gérer les comptes",
    "view_calendar": "Consulter le calendrier",
}

# Matrice RBAC de départ (cf. section 5 du cahier de charges)
MATRIX = {
    "Admin":   ["view_courses", "view_own_record", "manage_accounts", "view_calendar"],   # consulte les notes, ne les écrit jamais
    "Student": ["view_courses", "view_own_record", "view_calendar"],
    "Teacher": ["view_courses", "publish_grades", "edit_grades", "view_own_record", "view_calendar"],
    "Visitor": ["view_courses", "view_calendar"],
}


def seed():
    db.drop_all()
    db.create_all()

    perms = {n: Permission(name=n, description=d) for n, d in PERMISSIONS.items()}
    db.session.add_all(perms.values())
    roles = {}
    for name, plist in MATRIX.items():
        roles[name] = Role(name=name, permissions=[perms[p] for p in plist])
        db.session.add(roles[name])
    db.session.flush()

    def mk(username, full_name, role, **kw):
        u = User(username=username, full_name=full_name, role_id=roles[role].id, **kw)
        u.set_password(DEMO_PASSWORD)
        db.session.add(u)
        return u

    admin = mk("admin01", "Admin Campus", "Admin")
    t1 = mk("teacher01", "Prof. Informatique", "Teacher", department="Informatique")
    t2 = mk("teacher02", "Prof. Réseaux", "Teacher", department="Réseaux")
    s1 = mk("student01", "Étudiant S3", "Student", semester=3)
    s2 = mk("student02", "Étudiante S4", "Student", semester=4)
    s3 = mk("student03", "Étudiant S3 (inactif)", "Student", semester=3, account_status="inactive")
    mk("visitor01", "Visiteur", "Visitor")
    db.session.flush()

    c1 = Course(title="Algorithmique", semester=3, is_public=True, teacher_id=t1.id,
                description="Structures de données et complexité. (Cours public)")
    c2 = Course(title="Programmation Python", semester=3, is_public=False, teacher_id=t1.id,
                description="Python avancé, POO, tests. (Réservé S3)")
    c3 = Course(title="Réseaux avancés", semester=4, is_public=False, teacher_id=t2.id,
                description="Routage, VLAN, sécurité réseau. (Réservé S4)")
    c4 = Course(title="Introduction à la cybersécurité", semester=4, is_public=True, teacher_id=t2.id,
                description="Panorama de la cybersécurité. (Cours public)")
    db.session.add_all([c1, c2, c3, c4])
    db.session.flush()

    db.session.add_all([
        StudentRecord(owner_id=s1.id, semester=3, academic_information="Dossier de student01 : S3, assidu."),
        StudentRecord(owner_id=s2.id, semester=4, academic_information="Dossier de student02 : S4, bourse."),
        StudentRecord(owner_id=s3.id, semester=3, academic_information="Dossier de student03 : S3."),
    ])
    db.session.add_all([
        Grade(student_id=s1.id, course_id=c1.id, grade=15.5, published=True, teacher_id=t1.id),
        Grade(student_id=s1.id, course_id=c2.id, grade=13.0, published=False, teacher_id=t1.id),
        Grade(student_id=s2.id, course_id=c3.id, grade=14.0, published=True, teacher_id=t2.id),
    ])
    db.session.add_all([
        CalendarEvent(title="Journée portes ouvertes (public)", event_date=date(2027, 1, 15), semester=None),
        CalendarEvent(title="Examens S3", event_date=date(2027, 1, 25), semester=3),
        CalendarEvent(title="Examens S4", event_date=date(2027, 1, 27), semester=4),
        CalendarEvent(title="Rentrée du semestre 2 (public)", event_date=date(2027, 2, 9), semester=None),
    ])
    db.session.commit()
