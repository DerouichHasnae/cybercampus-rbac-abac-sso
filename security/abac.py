"""ABAC : règles basées sur les attributs (utilisateur, ressource, contexte)."""
from extensions import db
from models.course import Course
from models.grade import Grade
from models.record import StudentRecord
from models.user import User


# ---------- Règle 3 : statut du compte ----------
def check_account_status(user):
    return user.account_status == "active"


# ---------- Règle 1 : propriétaire du dossier ----------
def check_owner_access(user, record):
    if user.role_name == "Admin":
        return True
    if user.role_name == "Student":
        return user.id == record.owner_id
    if user.role_name == "Teacher":
        # Enseignant : uniquement les dossiers des étudiants du semestre où il enseigne
        return db.session.query(Course.id).filter(
            Course.teacher_id == user.id, Course.semester == record.semester
        ).first() is not None
    return False


# ---------- Règle 2 : semestre concerné ----------
def check_semester_access(user, course):
    if user.role_name == "Admin":
        return True
    if user.role_name == "Student":
        return user.semester == course.semester
    if user.role_name == "Teacher":
        return course.teacher_id == user.id
    if user.role_name == "Visitor":
        return bool(course.is_public)   # le visiteur ne voit que les cours publics
    return False


# ---------- Règles sur les notes ----------
def check_grade_write(user, grade):
    """Publier/modifier : réservé aux enseignants (jamais l'Admin, même si la matrice RBAC est modifiée).
    L'enseignant doit enseigner le cours ET l'étudiant doit être du même semestre."""
    if user.role_name != "Teacher":
        return False
    course = db.session.get(Course, grade.course_id)
    student = db.session.get(User, grade.student_id)
    if course is None or student is None:
        return False
    return (course.teacher_id == user.id
            and student.role_name == "Student"
            and student.semester == course.semester)


def check_grade_read(user, grade):
    if user.role_name == "Admin":
        return True
    if user.role_name == "Student":
        return grade.student_id == user.id and bool(grade.published)
    return False


def check_abac(user, permission, resource):
    """Aiguillage selon le type de ressource."""
    if isinstance(resource, Course):
        return check_semester_access(user, resource)
    if isinstance(resource, StudentRecord):
        return check_owner_access(user, resource)
    if isinstance(resource, Grade):
        if permission in ("publish_grades", "edit_grades"):
            return check_grade_write(user, resource)
        return check_grade_read(user, resource)
    return True
