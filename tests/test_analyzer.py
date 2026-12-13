"""
tests/test_analyzer.py
----------------------
Unit tests for the Deadline Collision Detector covering analysis logic,
priority recommendations, input validation, task management, and JSON persistence.
"""

from datetime import datetime
from pathlib import Path
import sys
import tempfile
import unittest

# Ensure project root is importable when running unittest from any directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from analyzer import analyze_workload
from models import Task, validate_daily_study_hours, validate_task_inputs
from priority_engine import recommend_priorities
from storage import TaskStorage
from task_manager import TaskManager


class TestDeadlineAnalyzer(unittest.TestCase):
    """Covers the 8 core test scenarios for deadline and workload analysis."""

    def setUp(self):
        self.now = datetime(2026, 12, 4, 12, 0)

    def test_1_future_deadline_task(self):
        """1. A task with a future deadline is tracked as upcoming and manageable."""
        task = Task("Algorithms Homework", "Assignment", "2026-12-09 12:00", 6.0)
        result = analyze_workload([task], daily_study_hours=4.0, period_days=7, now=self.now)

        self.assertEqual(result["pending_count"], 1)
        self.assertEqual(result["overdue_count"], 0)
        self.assertEqual(result["upcoming_count"], 1)
        self.assertEqual(result["overall_status"], "Manageable")
        self.assertEqual(result["indicator_color"], "green")

    def test_2_overdue_task(self):
        """2. An incomplete task past its deadline is flagged as Overdue (red)."""
        overdue = Task("Missed Lab Quiz", "Quiz", "2026-12-03 18:00", 2.0)
        result = analyze_workload([overdue], daily_study_hours=4.0, period_days=7, now=self.now)

        self.assertEqual(result["overdue_count"], 1)
        self.assertTrue(result["has_overdue"])
        self.assertEqual(result["overall_status"], "Overdue")
        self.assertEqual(result["indicator_color"], "red")
        self.assertEqual(result["task_statuses"][overdue.task_id][0], "Overdue")

    def test_3_multiple_nearby_deadlines_cluster(self):
        """3. Multiple tasks due within 48 hours of each other form a Deadline Cluster."""
        t1 = Task("Physics Lab", "Assignment", "2026-12-08 12:00", 3.0)
        t2 = Task("Calculus Quiz", "Quiz", "2026-12-09 09:00", 2.5)
        result = analyze_workload([t1, t2], daily_study_hours=4.0, period_days=7, now=self.now)

        self.assertEqual(len(result["clusters"]), 1)
        self.assertEqual(result["clusters"][0]["total_hours"], 5.5)
        self.assertFalse(result["has_workload_conflict"])
        self.assertEqual(result["overall_status"], "Deadline Approaching")
        self.assertEqual(result["indicator_color"], "orange")
        self.assertTrue(any("Deadline Cluster" in w for w in result["warnings"]))

    def test_4_workload_exceeds_available_hours(self):
        """4. Workload exceeding available study hours triggers a Workload Conflict."""
        t1 = Task("Semester Project", "Project", "2026-12-07 12:00", 14.0)
        t2 = Task("Midterm Review", "Exam", "2026-12-08 12:00", 8.0)
        # 4 days until 2026-12-08 * 3 hrs/day = 12 hrs available vs 22 hrs needed
        result = analyze_workload([t1, t2], daily_study_hours=3.0, period_days=7, now=self.now)

        self.assertTrue(result["has_workload_conflict"])
        self.assertEqual(result["overall_status"], "Workload Conflict")
        self.assertEqual(result["indicator_color"], "red")
        self.assertEqual(result["period_workload_hours"], 22.0)
        self.assertEqual(result["period_available_hours"], 21.0)
        self.assertTrue(any("Workload Conflict" in e for e in result["explanations"]))

    def test_5_manageable_workload(self):
        """5. Workload fitting within available study hours is classified Manageable."""
        t1 = Task("Essay Draft", "Assignment", "2026-12-07 12:00", 4.0)
        t2 = Task("Reading Notes", "Other", "2026-12-11 12:00", 3.0)
        result = analyze_workload([t1, t2], daily_study_hours=4.0, period_days=7, now=self.now)

        self.assertFalse(result["has_workload_conflict"])
        self.assertEqual(result["overall_status"], "Manageable")
        self.assertEqual(result["indicator_color"], "green")
        self.assertEqual(result["workload_balance_hours"], 21.0)

    def test_6_completed_task_excluded_from_workload(self):
        """6. Completed tasks must not add to pending workload or trigger overdue."""
        done_task = Task(
            "Old Completed Exam",
            "Exam",
            "2026-12-01 10:00",
            20.0,
            completed=True,
        )
        pending_task = Task("Short Quiz", "Quiz", "2026-12-10 12:00", 2.0)
        result = analyze_workload(
            [done_task, pending_task], daily_study_hours=4.0, period_days=7, now=self.now
        )

        self.assertEqual(result["total_count"], 2)
        self.assertEqual(result["completed_count"], 1)
        self.assertEqual(result["pending_count"], 1)
        self.assertEqual(result["overdue_count"], 0)
        self.assertEqual(result["period_workload_hours"], 2.0)
        self.assertEqual(result["overall_status"], "Manageable")

    def test_7_invalid_input_raises_value_error(self):
        """7. Invalid names, dates, study hours, and unrealistic values raise ValueError."""
        with self.assertRaises(ValueError):
            validate_task_inputs("", "Assignment", "2026-12-10 12:00", 3.0)

        with self.assertRaises(ValueError):
            validate_task_inputs("Valid Name", "InvalidType", "2026-12-10 12:00", 3.0)

        with self.assertRaises(ValueError):
            validate_task_inputs("Valid Name", "Quiz", "2026-02-30 12:00", 3.0)

        with self.assertRaises(ValueError):
            validate_task_inputs("Valid Name", "Quiz", "2026-12-10 12:00", -2.0)

        with self.assertRaises(ValueError):
            validate_task_inputs("Valid Name", "Project", "2026-12-10 12:00", 999.0)

        with self.assertRaises(ValueError):
            validate_daily_study_hours(0)

        with self.assertRaises(ValueError):
            validate_daily_study_hours(25)

    def test_8_empty_task_list(self):
        """8. An empty task list returns zero counts and Manageable status."""
        result = analyze_workload([], daily_study_hours=4.0, period_days=7, now=self.now)

        self.assertEqual(result["total_count"], 0)
        self.assertEqual(result["pending_count"], 0)
        self.assertEqual(result["completed_count"], 0)
        self.assertEqual(result["overdue_count"], 0)
        self.assertEqual(result["period_workload_hours"], 0.0)
        self.assertEqual(result["overall_status"], "Manageable")
        self.assertEqual(result["indicator_color"], "green")


class TestPriorityAndPersistence(unittest.TestCase):
    """Additional tests for rule-based priority scoring, TaskManager, and JSON storage."""

    def test_priority_engine_recommends_most_urgent_heavy_task(self):
        now = datetime(2026, 12, 4, 12, 0)
        urgent = Task("Final Exam", "Exam", "2026-12-05 10:00", 8.0)
        later = Task("Optional Reading", "Other", "2026-12-15 10:00", 1.5)
        done = Task("Done Task", "Quiz", "2026-12-04 14:00", 5.0, completed=True)

        rec = recommend_priorities([later, done, urgent], reference_time=now)
        self.assertEqual(len(rec["ranked_tasks"]), 2)
        self.assertEqual(rec["start_first"]["task"].task_id, urgent.task_id)

    def test_task_manager_crud_and_json_persistence(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            json_path = Path(tmp_dir) / "tasks.json"
            storage = TaskStorage(json_path)
            manager = TaskManager(storage=storage)

            added = manager.add_task("Lab 1", "Assignment", "2026-12-12 23:59", 4.5)
            manager.set_daily_study_hours(5.0)
            manager.edit_task(added.task_id, "Lab 1 Revised", "Project", "2026-12-13 20:00", 6.0)
            manager.mark_completed(added.task_id, True)

            reloaded = TaskManager(storage=TaskStorage(json_path))
            self.assertEqual(reloaded.daily_study_hours, 5.0)
            self.assertEqual(len(reloaded.get_all_tasks()), 1)
            loaded_task = reloaded.get_all_tasks()[0]
            self.assertEqual(loaded_task.name, "Lab 1 Revised")
            self.assertTrue(loaded_task.completed)

            reloaded.delete_task(loaded_task.task_id)
            self.assertEqual(len(reloaded.get_all_tasks()), 0)

    def test_corrupted_json_handled_gracefully(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            json_path = Path(tmp_dir) / "tasks.json"
            json_path.write_text("{broken json!!!", encoding="utf-8")

            storage = TaskStorage(json_path)
            tasks, daily_hours, warning = storage.load_data()
            self.assertEqual(tasks, [])
            self.assertEqual(daily_hours, 4.0)
            self.assertIsNotNone(warning)


if __name__ == "__main__":
    unittest.main(verbosity=2)
