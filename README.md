# Deadline Collision Detector – Student Workload Conflict Analyzer

A beginner-friendly, practical Python desktop application designed for a university open-ended Python lab. It helps students track academic deadlines, calculate required study workload against daily study capacity, detect deadline clusters and bottlenecks, and get transparent rule-based priority recommendations.

---

## 1. Problem Statement

University students frequently juggle overlapping assignments, quizzes, exams, and projects. Without analyzing cumulative study time against upcoming deadlines, students often underestimate total required effort, discover hidden bottlenecks too late, and miss deadlines.

## 2. Objectives

- Provide an intuitive Tkinter GUI to manage academic tasks (add, view, edit, delete, and mark completed).
- Persist all tasks and daily study capacity locally in a human-readable JSON file (`data/tasks.json`).
- Analyze pending tasks by sorting deadlines and comparing required hours against available study time.
- Detect **Overdue** tasks, **Workload Conflicts** (period overload and deadline bottlenecks), and **Deadline Clusters** (tasks grouped tightly together).
- Explain **why** every conflict or warning occurred using exact numerical comparisons.
- Recommend which task to start first using a transparent rule-based priority formula.

---

## 3. Technology Stack

- **Language:** Python 3
- **GUI:** Tkinter (`tkinter` & `tkinter.ttk`)
- **Persistence:** `json` + `pathlib`
- **Date/Time Calculations:** `datetime`
- **Testing:** `unittest`
- **External Dependencies:** None (100% Python standard library)

---

## 4. Project Structure & Module Explanations

```text
DeadlineCollisionDetector/
│
├── main.py              # Entry point that launches the Tkinter GUI application
├── models.py            # Task class, constants, and input validation functions
├── storage.py           # JSON load/save logic with graceful corrupted-file recovery
├── task_manager.py      # CRUD operations (Add, Edit, Delete, Complete) + auto-save
├── analyzer.py          # Workload conflict, bottleneck, overdue, and cluster detection
├── priority_engine.py   # Rule-based priority scoring & "Start First" recommendation
├── gui.py               # Modern Tkinter dashboard, task manager view, and analysis view
├── data/
│   └── tasks.json       # Persistent JSON storage for tasks and daily study hours
├── tests/
│   └── test_analyzer.py # Unit tests covering all core analysis and edge-case scenarios
├── README.md            # Academic & technical documentation
└── requirements.txt     # Confirms Python built-in modules only
```

### Module Responsibilities

- **`models.py`**: Defines the `Task` class (`task_id`, `name`, `task_type`, `deadline`, `estimated_hours`, `completed`, `created_at`) along with `parse_deadline()`, `validate_task_inputs()`, and `validate_daily_study_hours()`.
- **`storage.py`**: Implements `TaskStorage` to read and write `data/tasks.json`. Handles missing files cleanly and backs up corrupted JSON files before resetting to an empty list.
- **`task_manager.py`**: Implements `TaskManager`, wrapping task creation, editing, deletion, completion toggling, filtering, and automatic persistence via `TaskStorage`.
- **`analyzer.py`**: Implements `analyze_workload()` and `detect_deadline_clusters()`. Evaluates pending tasks only, sorts by deadline, detects overdue items, computes cumulative workload at every deadline, and generates clear plain-English explanations.
- **`priority_engine.py`**: Implements `score_task_priority()` and `recommend_priorities()` using deadline proximity + estimated completion hours + completion status.
- **`gui.py`**: Builds `DeadlineCollisionApp` with a sidebar navigation bar, header controls (daily study hours & analysis window), color-coded Dashboard Overview, Task Manager with add/edit form, and Conflict & Priority Analysis view.
- **`main.py`**: Starts `run_app()`.

---

## 5. Algorithm Explanation

### Workload & Collision Detection Algorithm (`analyze_workload`)

1. **Filter & Sort**: Separate completed tasks (excluded from active workload) from pending tasks. Sort pending tasks by `deadline_dt` ascending.
2. **Time Remaining & Overdue Check**: For each pending task, calculate `hours_remaining = (deadline - now) / 3600`. If `< 0`, mark as **Overdue**. Otherwise include in upcoming tasks; filter those within `period_days` (e.g., 3, 7, 14, 30 days, or all upcoming).
3. **Period Capacity Check**:
   - `period_workload = sum(task.estimated_hours)`
   - `period_available = period_days * daily_study_hours`
   - If `period_workload > period_available`, classify as **Workload Conflict**.
4. **Cumulative Deadline Bottleneck Check**:
   - Iterate through sorted upcoming tasks in the window:
     - `cumulative_workload += task.estimated_hours`
     - `available_until_deadline = (hours_remaining / 24.0) * daily_study_hours`
     - If `cumulative_workload > available_until_deadline`, record a **Deadline Bottleneck** (even if the full week looks okay overall, an early deadline can still collide).
5. **Deadline Cluster Detection (`detect_deadline_clusters`)**:
   - Walk consecutive sorted upcoming tasks. Whenever the gap between consecutive deadlines is `<= 48` hours, group them into a cluster. Any group of 2+ tasks is reported as a **Deadline Cluster**.
6. **Visual Status Classification**:
   - **Red**: Any Overdue task or Workload Conflict.
   - **Orange**: No conflict/overdue, but at least one deadline is within 48 hours or part of a Deadline Cluster.
   - **Green**: Otherwise **Manageable**.

### Priority Recommendation Formula (`priority_engine.py`)

- **Completed tasks**: Score `0` (excluded).
- **Overdue tasks**: `100 + min(50, overdue_hours * 0.5) + min(40, estimated_hours * 3.0)` -> labeled `Critical (Overdue)`.
- **Upcoming tasks**:
  - `Urgency Score` (max 60): `60` (`<=24h`), `45` (`<=48h`), `35` (`<=72h`), `25` (`<=168h`), or scaled `max(5, 25 * 168 / hours_remaining)`.
  - `Workload Score` (max 40): `min(40, estimated_hours * 3.0)`.
  - `Total Score = Urgency Score + Workload Score`.

---

## 6. Flowchart Description

```text
[Start Application]
        |
        v
[Load data/tasks.json via TaskStorage]
  |-- Missing/Corrupt? --> [Recover safely with empty list + notice]
        |
        v
[Display Dashboard & Task Table]
        |
        v
[User Action: Add / Edit / Delete / Complete / Set Study Hours / Analyze]
        |
        v
[Validate Inputs (models.py)] -- Invalid? --> [Show Clear Error Message]
        | Valid
        v
[Save Updated Data to JSON (storage.py)]
        |
        v
[Run analyze_workload() & recommend_priorities()]
        |
        +--> Overdue or Workload > Available? --> [RED: Conflict / Overdue + WHY]
        +--> Cluster or <= 48h Approaching?   --> [ORANGE: Approaching + WHY]
        +--> Otherwise                        --> [GREEN: Manageable + Buffer]
        |
        v
[Update KPIs, Color Indicators, Warnings, & Priority Ranking]
```

---

## 7. Important Functions Explained

| Module | Function / Method | Purpose |
| --- | --- | --- |
| `models.py` | `validate_task_inputs()` | Ensures non-empty task name, valid type, valid `YYYY-MM-DD HH:MM` date, and positive realistic hours (`<= 200`). |
| `models.py` | `validate_daily_study_hours()` | Ensures study hours/day are finite and between `> 0` and `<= 24`. |
| `storage.py` | `TaskStorage.load_data()` | Loads saved JSON tasks and study hours; backs up and recovers safely if JSON is corrupted. |
| `task_manager.py` | `TaskManager.add_task()` / `edit_task()` / `delete_task()` | Modifies the task list and immediately persists changes to `data/tasks.json`. |
| `analyzer.py` | `analyze_workload()` | Runs sorting, overdue checks, period and cumulative capacity checks, cluster detection, and generates explanations. |
| `analyzer.py` | `detect_deadline_clusters()` | Finds groups of 2+ upcoming tasks due within 48 hours of each other. |
| `priority_engine.py` | `recommend_priorities()` | Ranks pending tasks using transparent urgency + workload scoring and identifies the "Start First" task. |

---

## 8. Sample Test Cases & Expected Output

| # | Scenario | Expected Output |
| --- | --- | --- |
| 1 | Single task due in 5 days (6h work, 4h/day) | Status: **Manageable** (Green), `pending_count = 1` |
| 2 | Incomplete task whose deadline already passed | Status: **Overdue** (Red), `overdue_count = 1` |
| 3 | Two tasks due 21 hours apart (5.5h total, 4h/day, 4+ days away) | Status: **Deadline Approaching** (Orange), 1 **Deadline Cluster** detected |
| 4 | Two tasks totaling 22h due within 4 days (3h/day = 12h available) | Status: **Workload Conflict** (Red), deficit explanation shown |
| 5 | Two tasks totaling 7h over 7 days (4h/day = 28h available) | Status: **Manageable** (Green), +21.0h buffer |
| 6 | Overdue 20h task marked `completed=True` + 2h upcoming task | Excluded from workload/overdue; Status: **Manageable** (Green), workload `2.0h` |
| 7 | Empty name, invalid date `2026-02-30`, negative hours, or >24 study hrs/day | Raises `ValueError` with descriptive message |
| 8 | Empty task list `[]` | Status: **Manageable** (Green), all counts `0` |

---

## 9. How to Run on Windows (VS Code & Terminal)

### Prerequisites
- Python 3.8 or higher installed on Windows (Tkinter is included with standard Python on Windows).
- VS Code (optional, recommended for editing and running).

### Steps
1. Open the `DeadlineCollisionDetector` folder in VS Code or Command Prompt / PowerShell.
2. Run the application:
   ```powershell
   python main.py
   ```
3. Run the automated unit tests:
   ```powershell
   python -m unittest discover -s tests -v
   ```

---

## 10. Limitations & Future Improvements

### Limitations
- Assumes uniform daily study hours across weekdays and weekends.
- Does not break large tasks into calendar time-blocks automatically.
- Uses a single local JSON file (single-user desktop mode).

### Possible Future Improvements
- Custom study hours per day of the week (e.g., more hours on weekends).
- Export weekly study plans to CSV or iCalendar (`.ics`).
- Built-in Pomodoro / study timer integration.
- Course/subject color tags and semester GPA weightings.
