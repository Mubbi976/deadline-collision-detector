"""
storage.py
----------
Handles reading and writing task data and study-hour settings in JSON format.
Safely handles missing or corrupted JSON files so the application never crashes
on startup.
"""

import json
from pathlib import Path
import shutil

from models import Task, validate_daily_study_hours

DEFAULT_DAILY_STUDY_HOURS = 4.0
DEFAULT_DATA_FILE = Path(__file__).resolve().parent / "data" / "tasks.json"


class TaskStorage:
    """Manages persistent JSON storage for tasks and daily study hours."""

    def __init__(self, file_path=None):
        self.file_path = Path(file_path) if file_path else DEFAULT_DATA_FILE

    def load_data(self):
        """
        Load tasks and daily study hours from the JSON file.

        Returns:
            tuple: (tasks_list, daily_study_hours, warning_message_or_none)
        """
        if not self.file_path.exists():
            return [], DEFAULT_DAILY_STUDY_HOURS, None

        try:
            with self.file_path.open("r", encoding="utf-8") as file:
                raw_data = json.load(file)
        except (json.JSONDecodeError, OSError) as exc:
            backup_note = self._backup_corrupted_file()
            warning = (
                f"Could not read saved data ({exc}). "
                f"Started with an empty task list.{backup_note}"
            )
            return [], DEFAULT_DAILY_STUDY_HOURS, warning

        daily_hours = DEFAULT_DAILY_STUDY_HOURS
        if isinstance(raw_data, dict):
            raw_tasks = raw_data.get("tasks", [])
            raw_hours = raw_data.get("daily_study_hours", DEFAULT_DAILY_STUDY_HOURS)
            try:
                daily_hours = validate_daily_study_hours(raw_hours)
            except ValueError:
                daily_hours = DEFAULT_DAILY_STUDY_HOURS
        elif isinstance(raw_data, list):
            # Support a plain JSON list of tasks for simplicity.
            raw_tasks = raw_data
        else:
            backup_note = self._backup_corrupted_file()
            return (
                [],
                DEFAULT_DAILY_STUDY_HOURS,
                f"Saved file had an unexpected format. Started fresh.{backup_note}",
            )

        if not isinstance(raw_tasks, list):
            backup_note = self._backup_corrupted_file()
            return (
                [],
                daily_hours,
                f"Task list in JSON was invalid. Started with an empty list.{backup_note}",
            )

        tasks = []
        skipped_count = 0
        for item in raw_tasks:
            try:
                tasks.append(Task.from_dict(item))
            except ValueError:
                skipped_count += 1

        warning = None
        if skipped_count > 0:
            warning = (
                f"Loaded {len(tasks)} valid task(s); skipped {skipped_count} "
                "invalid or corrupted task record(s)."
            )

        return tasks, daily_hours, warning

    def save_data(self, tasks, daily_study_hours):
        """Save all tasks and the daily study hours setting to the JSON file."""
        validated_hours = validate_daily_study_hours(daily_study_hours)
        self.file_path.parent.mkdir(parents=True, exist_ok=True)

        payload = {
            "daily_study_hours": validated_hours,
            "tasks": [task.to_dict() for task in tasks],
        }

        with self.file_path.open("w", encoding="utf-8") as file:
            json.dump(payload, file, indent=2)

    def _backup_corrupted_file(self):
        """Copy a corrupted JSON file to a .bak file before resetting."""
        try:
            if self.file_path.exists():
                backup_path = self.file_path.with_suffix(".json.bak")
                shutil.copy2(self.file_path, backup_path)
                return f" Backup saved to '{backup_path.name}'."
        except OSError:
            pass
        return ""
