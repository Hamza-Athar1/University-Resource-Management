"""Shared domain enums for user roles, resource types, and booking statuses."""

from enum import Enum


class UserRole(str, Enum):
    """Roles supported in the solo MVP (simulated via demo login)."""

    STUDENT = "STUDENT"
    ADMIN = "ADMIN"


class ResourceType(str, Enum):
    """The three bookable university resource categories."""

    CLASSROOM = "CLASSROOM"
    LABORATORY = "LABORATORY"
    PROJECTOR = "PROJECTOR"


class BookingStatus(str, Enum):
    """Lifecycle states of a reservation."""

    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"
