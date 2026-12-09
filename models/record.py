from extensions import db


class StudentRecord(db.Model):
    __tablename__ = "student_records"
    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    semester = db.Column(db.Integer, nullable=False)
    academic_information = db.Column(db.Text)
    owner = db.relationship("User", foreign_keys=[owner_id])
