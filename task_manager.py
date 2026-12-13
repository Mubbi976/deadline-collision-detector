"""
task_manager.py
---------------
Provides CRUD operations (Add, View, Edit, Delete, Complete) for academic tasks
and keeps changes synchronized with JSON storage.
"""

from models import Task, validate_daily_study_hours, validate_task_inputs
from storage import TaskStorage


class TaskManager:
    """Manages academic tasks and available daily study hours."""

    def __init__(self, storage=None):
        self.storage = storage or TaskStorage()
        self.tasks, self.daily_study_hours, self.load_warning = self.storage.load_data()

    def reload(self):
        """Reload tasks and settings from JSON storage."""
        self.tasks, self.daily_study_hours, self.load_warning = self.storage.load_data()
        return self.tasks

    def save(self):
        """Persist current tasks and daily study hours to JSON storage."""
        self.storage.save_data(self.tasks, self.daily_study_hours)

    def add_task(self, name, task_type, deadline_str, estimated_hours):
        """Create, store, and save a new academic task."""
        new_task = Task(
            name=name,
            task_type=task_type,
            deadline=deadline_str,
            estimated_hours=estimated_hours,
            completed=False,
        )
        self.tasks.append(new_task)
        self.save()
        return new_task

    def edit_task(self, task_id, name, task_type, deadline_str, estimated_hours):
        """Validate and update an existing task, then save to JSON."""
        task = self.get_task_by_id(task_id)
        if task is None:
            raise ValueError(f"Task with ID '{task_id}' was not found.")

        cleaned_name, cleaned_type, cleaned_deadline, cleaned_hours = validate_task_inputs(
            name, task_type, deadline_str, estimated_hours
        )
        task.name = cleaned_name
        task.task_type = cleaned_type
        task.deadline = cleaned_deadline
        task.estimated_hours = cleaned_hours
        self.save()
        return task

    def delete_task(self, task_id):
        """Delete a task by its ID and save changes. Returns True if removed."""
        for index, task in enumerate(self.tasks):
            if task.task_id == task_id:
                self.tasks.pop(index)
                self.save()
                return True
        raise ValueError(f"Task with ID '{task_id}' was not found.")

    def mark_completed(self, task_id, completed=True):
        """Set a task's completion status and save changes."""
        task = self.get_task_by_id(task_id)
        if task is None:
            raise ValueError(f"Task with ID '{task_id}' was not found.")

        task.completed = bool(completed)
        self.save()
        return task

    def toggle_completed(self, task_id):
        """Toggle a task between pending and completed."""
        task = self.get_task_by_id(task_id)
        if task is None:
            raise ValueError(f"Task with ID '{task_id}' was not found.")

        task.completed = not task.completed
        self.save()
        return task

    def set_daily_study_hours(self, hours):
        """Validate, update, and persist available study hours per day."""
        self.daily_study_hours = validate_daily_study_hours(hours)
        self.save()
        return self.daily_study_hours

    def get_task_by_id(self, task_id):
        """Find and return a task matching task_id, or None."""
        for task in self.tasks:
            if task.task_id == task_id:
                return task
        return None

    def get_all_tasks(self):
        """Return all tasks sorted by deadline ascending."""
        return sorted(self.tasks, key=lambda task: task.deadline_dt)

    def get_pending_tasks(self):
        """Return all incomplete tasks sorted by deadline ascending."""
        pending = [task for task in self.tasks if not task.completed]
        return sorted(pending, key=lambda task: task.deadline_dt)

    def get_completed_tasks(self):
        """Return all completed tasks sorted by deadline ascending."""
        completed = [task for task in self.tasks if task.completed]
        return sorted(completed, key=lambda task: task.deadline_dt)
