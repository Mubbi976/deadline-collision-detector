"""
analyzer.py
-----------
Implements the rule-based workload analysis and deadline collision detection
algorithms. Explains WHY conflicts, clusters, or overdue warnings occur.
"""

from datetime import datetime

from models import validate_daily_study_hours

DEFAULT_PERIOD_DAYS = 7
CLUSTER_WINDOW_HOURS = 48.0
APPROACHING_HOURS = 48.0


def format_time_remaining(hours_remaining):
    """Return a readable string describing time remaining or overdue duration."""
    abs_hours = abs(hours_remaining)
    days = int(abs_hours // 24)
    hours = abs_hours % 24

    if days > 0:
        span = f"{days}d {hours:.1f}h"
    else:
        span = f"{hours:.1f}h"

    if hours_remaining < 0:
        return f"Overdue by {span}"
    return f"{span} left"


def detect_deadline_clusters(upcoming_details, cluster_window_hours=CLUSTER_WINDOW_HOURS):
    """
    Identify groups of two or more sorted upcoming tasks whose consecutive
    deadlines fall within `cluster_window_hours` of each other.
    """
    if len(upcoming_details) < 2:
        return []

    clusters = []
    current_group = [upcoming_details[0]]

    for item in upcoming_details[1:]:
        previous_task = current_group[-1]["task"]
        current_task = item["task"]
        gap_hours = (
            current_task.deadline_dt - previous_task.deadline_dt
        ).total_seconds() / 3600.0

        if gap_hours <= cluster_window_hours:
            current_group.append(item)
        else:
            if len(current_group) >= 2:
                clusters.append(_build_cluster_summary(current_group))
            current_group = [item]

    if len(current_group) >= 2:
        clusters.append(_build_cluster_summary(current_group))

    return clusters


def _build_cluster_summary(group):
    """Build a dictionary summarizing a cluster of nearby deadlines."""
    first_dt = group[0]["task"].deadline_dt
    last_dt = group[-1]["task"].deadline_dt
    span_hours = round((last_dt - first_dt).total_seconds() / 3600.0, 1)
    total_hours = round(sum(entry["task"].estimated_hours for entry in group), 2)
    task_ids = [entry["task"].task_id for entry in group]
    task_names = [entry["task"].name for entry in group]

    return {
        "tasks": [entry["task"] for entry in group],
        "task_ids": task_ids,
        "task_names": task_names,
        "start_deadline": group[0]["task"].deadline,
        "end_deadline": group[-1]["task"].deadline,
        "span_hours": span_hours,
        "total_hours": total_hours,
    }


def analyze_workload(
    tasks,
    daily_study_hours,
    period_days=DEFAULT_PERIOD_DAYS,
    now=None,
    cluster_window_hours=CLUSTER_WINDOW_HOURS,
    approaching_hours=APPROACHING_HOURS,
):
    """
    Analyze pending tasks against available study hours and detect conflicts.

    Steps:
    1. Separate completed tasks from pending tasks (completed tasks do not add
       to active workload).
    2. Sort pending tasks by deadline ascending.
    3. Calculate time remaining before each deadline and identify overdue tasks.
    4. Filter upcoming tasks within the selected time period.
    5. Compare both total period workload and cumulative workload at each
       deadline against available study hours.
    6. Detect deadline clusters where multiple tasks fall close together.
    7. Produce clear explanations describing WHY conflicts were detected.
    """
    daily_hours = validate_daily_study_hours(daily_study_hours)

    if period_days is not None:
        try:
            period_days = float(period_days)
        except (TypeError, ValueError) as exc:
            raise ValueError("Analysis time period must be a positive number of days.") from exc
        if period_days <= 0:
            raise ValueError("Analysis time period must be greater than 0 days.")

    reference_time = now or datetime.now()

    completed_tasks = [task for task in tasks if task.completed]
    pending_tasks = sorted(
        [task for task in tasks if not task.completed],
        key=lambda task: task.deadline_dt,
    )

    overdue_details = []
    upcoming_all_details = []
    period_details = []

    for task in pending_tasks:
        hours_remaining = (task.deadline_dt - reference_time).total_seconds() / 3600.0
        days_remaining = hours_remaining / 24.0
        detail = {
            "task": task,
            "hours_remaining": round(hours_remaining, 2),
            "days_remaining": round(days_remaining, 3),
            "time_remaining_text": format_time_remaining(hours_remaining),
        }

        if hours_remaining < 0:
            overdue_details.append(detail)
        else:
            upcoming_all_details.append(detail)
            if period_days is None or hours_remaining <= period_days * 24.0:
                period_details.append(detail)

    # Calculate total workload in the selected period
    period_workload_hours = round(
        sum(entry["task"].estimated_hours for entry in period_details), 2
    )

    if period_days is not None:
        period_available_hours = round(period_days * daily_hours, 2)
    elif period_details:
        furthest_days = max(entry["days_remaining"] for entry in period_details)
        period_available_hours = round(furthest_days * daily_hours, 2)
    else:
        period_available_hours = 0.0

    # Cumulative deadline-by-deadline check catches early bottlenecks
    bottlenecks = []
    conflict_task_ids = set()
    cumulative_workload = 0.0

    for entry in period_details:
        task = entry["task"]
        cumulative_workload = round(cumulative_workload + task.estimated_hours, 2)
        available_until_deadline = round(entry["days_remaining"] * daily_hours, 2)
        deficit = round(cumulative_workload - available_until_deadline, 2)

        entry["cumulative_workload"] = cumulative_workload
        entry["available_until_deadline"] = available_until_deadline
        entry["deficit"] = deficit

        if deficit > 0:
            conflict_task_ids.add(task.task_id)
            bottlenecks.append(
                {
                    "task": task,
                    "cumulative_workload": cumulative_workload,
                    "available_until_deadline": available_until_deadline,
                    "deficit": deficit,
                    "hours_remaining": entry["hours_remaining"],
                }
            )

    has_period_overload = (
        len(period_details) > 0 and period_workload_hours > period_available_hours
    )
    if has_period_overload:
        for entry in period_details:
            conflict_task_ids.add(entry["task"].task_id)

    has_workload_conflict = has_period_overload or len(bottlenecks) > 0

    # Detect clusters of closely spaced deadlines
    clusters = detect_deadline_clusters(
        period_details, cluster_window_hours=cluster_window_hours
    )
    cluster_task_ids = set()
    for cluster in clusters:
        cluster_task_ids.update(cluster["task_ids"])

    approaching_tasks = [
        entry for entry in period_details if entry["hours_remaining"] <= approaching_hours
    ]

    # Determine overall dashboard status and color indicator
    has_overdue = len(overdue_details) > 0
    if has_workload_conflict and has_overdue:
        overall_status = "Workload Conflict & Overdue"
        indicator_color = "red"
    elif has_workload_conflict:
        overall_status = "Workload Conflict"
        indicator_color = "red"
    elif has_overdue:
        overall_status = "Overdue"
        indicator_color = "red"
    elif len(approaching_tasks) > 0 or len(clusters) > 0:
        overall_status = "Deadline Approaching"
        indicator_color = "orange"
    else:
        overall_status = "Manageable"
        indicator_color = "green"

    # Generate clear explanations explaining WHY conflicts/warnings occurred
    warnings = []
    explanations = []

    if has_overdue:
        overdue_names = ", ".join(entry["task"].name for entry in overdue_details)
        overdue_hours = round(
            sum(entry["task"].estimated_hours for entry in overdue_details), 2
        )
        msg = (
            f"Overdue Tasks ({len(overdue_details)}): {overdue_names} passed their "
            f"deadline(s) and remain incomplete ({overdue_hours} est. hrs)."
        )
        warnings.append(msg)
        explanations.append(msg)

    if has_period_overload:
        deficit = round(period_workload_hours - period_available_hours, 2)
        period_label = (
            f"next {int(period_days) if period_days.is_integer() else period_days} day(s)"
            if period_days is not None
            else "upcoming schedule"
        )
        msg = (
            f"Workload Conflict ({period_label}): Pending tasks require "
            f"{period_workload_hours} hours, but at {daily_hours} hrs/day you only have "
            f"{period_available_hours} available study hours — a deficit of {deficit} hours."
        )
        warnings.append(msg)
        explanations.append(msg)

    for item in bottlenecks:
        task = item["task"]
        msg = (
            f"Deadline Bottleneck at '{task.name}' (due {task.deadline}): "
            f"Cumulative work up to this deadline is {item['cumulative_workload']} hours, "
            f"exceeding the {item['available_until_deadline']} study hours available in "
            f"{item['hours_remaining']:.1f}h by {item['deficit']} hours."
        )
        if not has_period_overload:
            warnings.append(msg)
        explanations.append(msg)

    for cluster in clusters:
        names = ", ".join(cluster["task_names"])
        msg = (
            f"Deadline Cluster: {len(cluster['tasks'])} tasks ({names}) are due within "
            f"{cluster['span_hours']:.1f} hours of each other ({cluster['start_deadline']} "
            f"to {cluster['end_deadline']}), combining for {cluster['total_hours']} hours of work."
        )
        warnings.append(msg)
        explanations.append(msg)

    if not explanations:
        if len(pending_tasks) == 0:
            explanations.append(
                "Manageable: There are no pending tasks. Completed tasks are excluded "
                "from active workload calculations."
            )
        elif len(period_details) == 0:
            explanations.append(
                "Manageable: No pending tasks fall inside the selected analysis period."
            )
        else:
            surplus = round(period_available_hours - period_workload_hours, 2)
            explanations.append(
                f"Manageable: Your {period_workload_hours} hours of pending work fit "
                f"within your {period_available_hours} available study hours "
                f"({surplus} hours of buffer remaining)."
            )

    # Per-task status indicators for table display
    task_statuses = {}
    for task in tasks:
        if task.completed:
            task_statuses[task.task_id] = ("Completed", "gray")

    for entry in overdue_details:
        task_statuses[entry["task"].task_id] = ("Overdue", "red")

    for entry in upcoming_all_details:
        tid = entry["task"].task_id
        if tid in conflict_task_ids:
            task_statuses[tid] = ("Workload Conflict", "red")
        elif tid in cluster_task_ids or entry["hours_remaining"] <= approaching_hours:
            task_statuses[tid] = ("Deadline Approaching", "orange")
        else:
            task_statuses[tid] = ("Manageable", "green")

    return {
        "reference_time": reference_time,
        "daily_study_hours": daily_hours,
        "period_days": period_days,
        "total_count": len(tasks),
        "pending_count": len(pending_tasks),
        "completed_count": len(completed_tasks),
        "overdue_count": len(overdue_details),
        "upcoming_count": len(upcoming_all_details),
        "period_task_count": len(period_details),
        "period_workload_hours": period_workload_hours,
        "period_available_hours": period_available_hours,
        "workload_balance_hours": round(period_available_hours - period_workload_hours, 2),
        "overall_status": overall_status,
        "indicator_color": indicator_color,
        "has_workload_conflict": has_workload_conflict,
        "has_overdue": has_overdue,
        "overdue_tasks": overdue_details,
        "upcoming_tasks": upcoming_all_details,
        "period_tasks": period_details,
        "bottlenecks": bottlenecks,
        "clusters": clusters,
        "warnings": warnings,
        "explanations": explanations,
        "task_statuses": task_statuses,
    }
