from app.models.admin import Admin
from app.models.teacher import Teacher
from app.models.student import Student
from app.models.lab import Lab
from app.models.equipment import Equipment
from app.models.reservation import Reservation

CurrentAccount = Student | Teacher | Admin

ROLE_MODEL_MAP: dict[str, type[Student] | type[Teacher] | type[Admin]] = {
    "student": Student,
    "teacher": Teacher,
    "admin": Admin,
}

__all__ = [
    "Admin",
    "Teacher",
    "Student",
    "Lab",
    "Equipment",
    "Reservation",
    "CurrentAccount",
    "ROLE_MODEL_MAP",
]
