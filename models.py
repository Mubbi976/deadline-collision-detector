"""
models.py
---------
Defines the Task data model and input validation functions for the
Deadline Collision Detector application.
"""

from datetime import datetime
import math
import uuid

TASK_TYPES = ("Assignment", "Quiz", "Exam", "Project", "Other")
DATETIME_FORMAT = "%Y-%m-%d %H:%M"
MAX_ESTIMATED_HOURS = 200.0
MAX_DAILY_STUDY_HOURS = 24.0


def parse_deadline(deadline_str):
    """
    Parse a deadline string in 'YYYY-MM-DD HH:MM' format into a datetime object.
    Raises ValueError with a helpful explanation if the format or date is invalid.
    """
    if not isinstance(deadline_str, str) or not deadline_str.strip():
        raise ValueError(
            "Deadline cannot be empty. Please use the format YYYY-MM-DD HH:MM "
            "(for example: 2026-12-10 23:59)."
        )

    cleaned = deadline_str.strip()
    try:
        return datetime.strptime(cleaned, DATETIME_FORMAT)
    except ValueError as exc:
        raise ValueError(
            f"Invalid deadline '{cleaned}'. Use YYYY-MM-DD HH:MM with a valid "
            "calendar date and 24-hour time (for example: 2026-12-10 23:59)."
        ) from exc


def validate_task_inputs(name, task_type, deadline_str, estimated_hours):
    """
    Validate all fields required to create or update an academic task.
    Returns a tuple of cleaned values: (name, task_type, deadline_str, estimated_hours).
    Raises ValueError if any input is missing, malformed, or unrealistic.
    """
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Task name cannot be empty.")

    cleaned_name = name.strip()
    if len(cleaned_name) > 120:
        raise ValueError("Task name is too long (maximum 120 characters).")

    if task_type not in TASK_TYPES:
        allowed = ", ".join(TASK_TYPES)
        raise ValueError(f"Invalid task type '{task_type}'. Choose one of: {allowed}.")

    deadline_dt = parse_deadline(deadline_str)
    cleaned_deadline = deadline_dt.strftime(DATETIME_FORMAT)

    try:
        hours = float(estimated_hours)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "Estimated completion hours must be a valid number (for example: 3.5)."
        ) from exc

    if not math.isfinite(hours) or hours <= 0:
        raise ValueError("Estimated completion hours must be greater than 0.")
    if hours > MAX_ESTIMATED_HOURS:
        raise ValueError(
            f"Estimated completion hours ({hours}) seem unrealistic for a single task. "
            f"Please enter a value up to {MAX_ESTIMATED_HOURS:.0f} hours."
        )

    return cleaned_name, task_type, cleaned_deadline, round(hours, 2)


def validate_daily_study_hours(hours):
    """
    Validate available study hours per day.
    Returns a rounded float or raises ValueError if invalid.
    """
    try:
        value = float(hours)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "Available study hours per day must be a valid number (for example: 4.0)."
        ) from exc

    if not math.isfinite(value) or value <= 0:
        raise ValueError("Available study hours per day must be greater than 0.")
    if value > MAX_DAILY_STUDY_HOURS:
        raise ValueError(
            f"Available study hours per day cannot exceed {MAX_DAILY_STUDY_HOURS:.0f} hours."
        )

    return round(value, 2)


class Task:
    """Represents a single academic task (assignment, quiz, exam, project, or other)."""

    def __init__(
        self,
        name,
        task_type,
        deadline,
        estimated_hours,
        completed=False,
        task_id=None,
        created_at=None,
    ):
        cleaned_name, cleaned_type, cleaned_deadline, cleaned_hours = validate_task_inputs(
            name, task_type, deadline, estimated_hours
        )
        self.task_id = task_id or uuid.uuid4().hex[:8]
        self.name = cleaned_name
        self.task_type = cleaned_type
        self.deadline = cleaned_deadline
        self.estimated_hours = cleaned_hours
        self.completed = bool(completed)
        self.created_at = created_at or datetime.now().strftime(DATETIME_FORMAT)

    @property
    def deadline_dt(self):
        """Return the task deadline as a datetime object."""
        return datetime.strptime(self.deadline, DATETIME_FORMAT)

    def is_overdue(self, reference_time=None):
        """Return True if the task is incomplete and its deadline has passed."""
        if self.completed:
            return False
        now = reference_time or datetime.now()
        return self.deadline_dt < now

    def to_dict(self):
        """Convert the Task object into a JSON-serializable dictionary."""
        return {
            "task_id": self.task_id,
            "name": self.name,
            "task_type": self.task_type,
            "deadline": self.deadline,
            "estimated_hours": self.estimated_hours,
            "completed": self.completed,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data):
        """Create a Task object from a dictionary loaded from JSON."""
        if not isinstance(data, dict):
            raise ValueError("Task entry must be a JSON object.")

        return cls(
            name=data.get("name", ""),
            task_type=data.get("task_type", "Other"),
            deadline=data.get("deadline", ""),
            estimated_hours=data.get("estimated_hours", 0),
            completed=data.get("completed", False),
            task_id=data.get("task_id"),
            created_at=data.get("created_at"),
        )
