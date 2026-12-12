"""User domain data model."""

from dataclasses import dataclass

from app.domain.enums import UserRole


@dataclass
class User:
    """Represents a university user (Student, Faculty, or Admin) using the booking system."""

    id: int | None
    name: str
    email: str
    role: UserRole
    password_hash: str = ""
