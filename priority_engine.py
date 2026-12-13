"""
priority_engine.py
------------------
Transparent, rule-based priority recommendation engine.
Scores pending tasks using deadline proximity, estimated completion hours,
and completion status — without any AI claims.
"""

from datetime import datetime


def score_task_priority(task, reference_time=None):
    """
    Calculate a transparent rule-based priority score for a single task.

    Rules:
    - Completed tasks receive a score of 0 and are excluded from active priority.
    - Overdue tasks receive 100 base points plus extra points for hours overdue
      and estimated workload so missed deadlines are addressed immediately.
    - Upcoming tasks receive:
        * Urgency Score (up to 60 points) based on hours remaining.
        * Workload Score (up to 40 points) = min(40, estimated_hours * 3.0).
    """
    now = reference_time or datetime.now()
    hours_remaining = (task.deadline_dt - now).total_seconds() / 3600.0

    if task.completed:
        return {
            "task": task,
            "score": 0.0,
            "urgency_score": 0.0,
            "workload_score": 0.0,
            "priority_label": "Completed",
            "hours_remaining": round(hours_remaining, 2),
            "reason": "Task is already completed.",
        }

    workload_score = min(40.0, round(task.estimated_hours * 3.0, 1))

    if hours_remaining < 0:
        overdue_hours = abs(hours_remaining)
        urgency_score = round(100.0 + min(50.0, overdue_hours * 0.5), 1)
        total_score = round(urgency_score + workload_score, 1)
        return {
            "task": task,
            "score": total_score,
            "urgency_score": urgency_score,
            "workload_score": workload_score,
            "priority_label": "Critical (Overdue)",
            "hours_remaining": round(hours_remaining, 2),
            "reason": (
                f"Overdue by {overdue_hours:.1f}h and requires {task.estimated_hours}h "
                f"of work (Score: {total_score})."
            ),
        }

    if hours_remaining <= 24:
        urgency_score = 60.0
    elif hours_remaining <= 48:
        urgency_score = 45.0
    elif hours_remaining <= 72:
        urgency_score = 35.0
    elif hours_remaining <= 168:
        urgency_score = 25.0
    else:
        urgency_score = max(5.0, round(25.0 * (168.0 / hours_remaining), 1))

    total_score = round(urgency_score + workload_score, 1)

    if total_score >= 75:
        label = "Critical"
    elif total_score >= 50:
        label = "High"
    elif total_score >= 30:
        label = "Medium"
    else:
        label = "Low"

    return {
        "task": task,
        "score": total_score,
        "urgency_score": urgency_score,
        "workload_score": workload_score,
        "priority_label": label,
        "hours_remaining": round(hours_remaining, 2),
        "reason": (
            f"Due in {hours_remaining:.1f}h ({urgency_score} urgency pts) + "
            f"{task.estimated_hours}h work ({workload_score} workload pts) = {total_score} pts."
        ),
    }


def recommend_priorities(tasks, reference_time=None):
    """
    Rank all pending tasks from highest priority to lowest priority and return
    both the ranked list and a top 'Start First' recommendation.
    """
    now = reference_time or datetime.now()
    pending_tasks = [task for task in tasks if not task.completed]

    scored = [score_task_priority(task, reference_time=now) for task in pending_tasks]
    scored.sort(key=lambda item: (-item["score"], item["hours_remaining"]))

    if not scored:
        return {
            "ranked_tasks": [],
            "start_first": None,
            "summary": "No pending tasks to prioritize. Add a task or enjoy your free time!",
        }

    top = scored[0]
    top_task = top["task"]
    if top["hours_remaining"] < 0:
        summary = (
            f"Start '{top_task.name}' ({top_task.task_type}) immediately — it is overdue "
            f"by {abs(top['hours_remaining']):.1f} hours and needs {top_task.estimated_hours}h "
            f"(Priority Score: {top['score']})."
        )
    else:
        summary = (
            f"Start '{top_task.name}' ({top_task.task_type}) first — due in "
            f"{top['hours_remaining']:.1f} hours with {top_task.estimated_hours}h estimated "
            f"work (Priority Score: {top['score']}/100: {top['urgency_score']} urgency + "
            f"{top['workload_score']} workload)."
        )

    return {
        "ranked_tasks": scored,
        "start_first": top,
        "summary": summary,
    }
