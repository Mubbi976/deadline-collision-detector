"""
gui.py
------
Modern, beginner-friendly Tkinter graphical user interface for the
Deadline Collision Detector - Student Workload Conflict Analyzer.
"""

from datetime import datetime, timedelta
import tkinter as tk
from tkinter import messagebox, ttk

from analyzer import analyze_workload, format_time_remaining
from models import TASK_TYPES
from priority_engine import recommend_priorities
from task_manager import TaskManager

PERIOD_OPTIONS = {
    "Next 3 Days": 3,
    "Next 7 Days": 7,
    "Next 14 Days": 14,
    "Next 30 Days": 30,
    "All Upcoming": None,
}

COLORS = {
    "sidebar_bg": "#1E293B",
    "sidebar_active": "#334155",
    "sidebar_hover": "#283548",
    "sidebar_text": "#F8FAFC",
    "sidebar_muted": "#94A3B8",
    "main_bg": "#F1F5F9",
    "card_bg": "#FFFFFF",
    "border": "#CBD5E1",
    "text_primary": "#0F172A",
    "text_muted": "#475569",
    "accent": "#2563EB",
    "accent_hover": "#1D4ED8",
    "green_fg": "#15803D",
    "green_bg": "#DCFCE7",
    "orange_fg": "#B45309",
    "orange_bg": "#FEF3C7",
    "red_fg": "#B91C1C",
    "red_bg": "#FEE2E2",
    "gray_fg": "#475569",
    "gray_bg": "#E2E8F0",
}


class DeadlineCollisionApp:
    """Main Tkinter application controller and window layout."""

    def __init__(self, root, task_manager=None):
        self.root = root
        self.task_manager = task_manager or TaskManager()
        self.editing_task_id = None
        self.current_view = "dashboard"
        self.last_analysis = None
        self.last_priority = None

        self._configure_window()
        self._configure_styles()
        self._build_layout()
        self.refresh_all()

        if self.task_manager.load_warning:
            self.root.after(
                200,
                lambda: messagebox.showwarning(
                    "Data Recovery Notice", self.task_manager.load_warning
                ),
            )

    def _configure_window(self):
        self.root.title("Deadline Collision Detector - Student Workload Conflict Analyzer")
        self.root.geometry("1240x760")
        self.root.minsize(1060, 680)
        self.root.configure(bg=COLORS["main_bg"])

    def _configure_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "App.TFrame",
            background=COLORS["main_bg"],
        )
        style.configure(
            "Card.TFrame",
            background=COLORS["card_bg"],
        )
        style.configure(
            "Treeview",
            background="#FFFFFF",
            foreground=COLORS["text_primary"],
            fieldbackground="#FFFFFF",
            rowheight=28,
            font=("Segoe UI", 9),
        )
        style.configure(
            "Treeview.Heading",
            background="#E2E8F0",
            foreground=COLORS["text_primary"],
            font=("Segoe UI", 9, "bold"),
            relief="flat",
        )
        style.map(
            "Treeview",
            background=[("selected", "#DBEAFE")],
            foreground=[("selected", "#1E3A8A")],
        )

    def _build_layout(self):
        self.root.grid_columnconfigure(1, weight=1)
        self.root.grid_rowconfigure(1, weight=1)

        self._build_sidebar()
        self._build_header()
        self._build_content_container()

    def _build_sidebar(self):
        sidebar = tk.Frame(self.root, bg=COLORS["sidebar_bg"], width=230)
        sidebar.grid(row=0, column=0, rowspan=2, sticky="nsew")
        sidebar.grid_propagate(False)

        brand_frame = tk.Frame(sidebar, bg=COLORS["sidebar_bg"], padx=18, pady=20)
        brand_frame.pack(fill="x")

        tk.Label(
            brand_frame,
            text="Deadline Collision\nDetector",
            bg=COLORS["sidebar_bg"],
            fg=COLORS["sidebar_text"],
            font=("Segoe UI", 14, "bold"),
            justify="left",
            anchor="w",
        ).pack(anchor="w")

        tk.Label(
            brand_frame,
            text="Student Workload Analyzer",
            bg=COLORS["sidebar_bg"],
            fg=COLORS["sidebar_muted"],
            font=("Segoe UI", 9),
            anchor="w",
        ).pack(anchor="w", pady=(4, 0))

        tk.Frame(sidebar, bg="#334155", height=1).pack(fill="x", padx=16, pady=(0, 12))

        self.nav_buttons = {}
        nav_items = [
            ("dashboard", "Dashboard Overview"),
            ("tasks", "Manage Tasks"),
            ("analysis", "Conflict & Priority"),
        ]

        for key, label in nav_items:
            btn = tk.Button(
                sidebar,
                text=f"  {label}",
                bg=COLORS["sidebar_bg"],
                fg=COLORS["sidebar_text"],
                activebackground=COLORS["sidebar_active"],
                activeforeground="#FFFFFF",
                relief="flat",
                bd=0,
                anchor="w",
                padx=16,
                pady=10,
                font=("Segoe UI", 10, "bold"),
                cursor="hand2",
                command=lambda k=key: self.switch_view(k),
            )
            btn.pack(fill="x", padx=10, pady=3)
            self.nav_buttons[key] = btn

        quick_add_btn = tk.Button(
            sidebar,
            text="+ Add New Task",
            bg=COLORS["accent"],
            fg="#FFFFFF",
            activebackground=COLORS["accent_hover"],
            activeforeground="#FFFFFF",
            relief="flat",
            bd=0,
            pady=10,
            font=("Segoe UI", 10, "bold"),
            cursor="hand2",
            command=self.open_new_task_form,
        )
        quick_add_btn.pack(fill="x", padx=16, pady=(18, 10))

        # Status indicator legend at bottom of sidebar
        legend = tk.Frame(sidebar, bg="#263347", padx=14, pady=12)
        legend.pack(side="bottom", fill="x", padx=14, pady=16)

        tk.Label(
            legend,
            text="Status Legend",
            bg="#263347",
            fg="#E2E8F0",
            font=("Segoe UI", 9, "bold"),
            anchor="w",
        ).pack(anchor="w", pady=(0, 6))

        legend_rows = [
            ("#22C55E", "Manageable"),
            ("#F59E0B", "Deadline Approaching"),
            ("#EF4444", "Conflict / Overdue"),
            ("#94A3B8", "Completed"),
        ]
        for dot_color, label_text in legend_rows:
            row = tk.Frame(legend, bg="#263347")
            row.pack(fill="x", pady=2)
            tk.Label(
                row,
                text="●",
                bg="#263347",
                fg=dot_color,
                font=("Segoe UI", 10),
            ).pack(side="left")
            tk.Label(
                row,
                text=label_text,
                bg="#263347",
                fg="#CBD5E1",
                font=("Segoe UI", 9),
            ).pack(side="left", padx=(6, 0))

    def _build_header(self):
        header = tk.Frame(
            self.root,
            bg=COLORS["card_bg"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=20,
            pady=12,
        )
        header.grid(row=0, column=1, sticky="ew")

        left_box = tk.Frame(header, bg=COLORS["card_bg"])
        left_box.pack(side="left", fill="y")

        self.header_title_var = tk.StringVar(value="Dashboard Overview")
        self.header_subtitle_var = tk.StringVar(
            value="Monitor deadlines, study capacity, and workload collisions"
        )

        tk.Label(
            left_box,
            textvariable=self.header_title_var,
            bg=COLORS["card_bg"],
            fg=COLORS["text_primary"],
            font=("Segoe UI", 14, "bold"),
        ).pack(anchor="w")
        tk.Label(
            left_box,
            textvariable=self.header_subtitle_var,
            bg=COLORS["card_bg"],
            fg=COLORS["text_muted"],
            font=("Segoe UI", 9),
        ).pack(anchor="w")

        controls = tk.Frame(header, bg=COLORS["card_bg"])
        controls.pack(side="right")

        tk.Label(
            controls,
            text="Study hrs/day:",
            bg=COLORS["card_bg"],
            fg=COLORS["text_primary"],
            font=("Segoe UI", 9, "bold"),
        ).grid(row=0, column=0, padx=(0, 6))

        self.header_study_hours_var = tk.StringVar(
            value=str(self.task_manager.daily_study_hours)
        )
        study_entry = ttk.Entry(
            controls, textvariable=self.header_study_hours_var, width=6
        )
        study_entry.grid(row=0, column=1, padx=(0, 12))

        tk.Label(
            controls,
            text="Window:",
            bg=COLORS["card_bg"],
            fg=COLORS["text_primary"],
            font=("Segoe UI", 9, "bold"),
        ).grid(row=0, column=2, padx=(0, 6))

        self.period_var = tk.StringVar(value="Next 7 Days")
        period_combo = ttk.Combobox(
            controls,
            textvariable=self.period_var,
            values=list(PERIOD_OPTIONS.keys()),
            state="readonly",
            width=13,
        )
        period_combo.grid(row=0, column=3, padx=(0, 10))
        period_combo.bind("<<ComboboxSelected>>", lambda _e: self.run_analysis_action())

        analyze_btn = tk.Button(
            controls,
            text="Analyze Workload",
            bg=COLORS["accent"],
            fg="#FFFFFF",
            activebackground=COLORS["accent_hover"],
            activeforeground="#FFFFFF",
            relief="flat",
            padx=12,
            pady=6,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2",
            command=self.run_analysis_action,
        )
        analyze_btn.grid(row=0, column=4)

    def _build_content_container(self):
        self.content_area = tk.Frame(self.root, bg=COLORS["main_bg"], padx=18, pady=16)
        self.content_area.grid(row=1, column=1, sticky="nsew")
        self.content_area.grid_rowconfigure(0, weight=1)
        self.content_area.grid_columnconfigure(0, weight=1)

        self.views = {}
        self.views["dashboard"] = self._build_dashboard_view()
        self.views["tasks"] = self._build_tasks_view()
        self.views["analysis"] = self._build_analysis_view()

        self.switch_view("dashboard")

    # ------------------------------------------------------------------
    # View 1: Dashboard Overview
    # ------------------------------------------------------------------
    def _build_dashboard_view(self):
        frame = tk.Frame(self.content_area, bg=COLORS["main_bg"])
        frame.grid(row=0, column=0, sticky="nsew")
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(3, weight=1)

        # Status banner
        self.status_banner = tk.Frame(
            frame,
            bg=COLORS["green_bg"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=16,
            pady=12,
        )
        self.status_banner.grid(row=0, column=0, sticky="ew", pady=(0, 12))

        self.banner_badge_var = tk.StringVar(value="STATUS: MANAGEABLE")
        self.banner_detail_var = tk.StringVar(value="")

        self.banner_badge_lbl = tk.Label(
            self.status_banner,
            textvariable=self.banner_badge_var,
            bg=COLORS["green_bg"],
            fg=COLORS["green_fg"],
            font=("Segoe UI", 11, "bold"),
            anchor="w",
        )
        self.banner_badge_lbl.pack(anchor="w")

        self.banner_detail_lbl = tk.Label(
            self.status_banner,
            textvariable=self.banner_detail_var,
            bg=COLORS["green_bg"],
            fg=COLORS["text_primary"],
            font=("Segoe UI", 9),
            anchor="w",
            wraplength=920,
            justify="left",
        )
        self.banner_detail_lbl.pack(anchor="w", pady=(4, 0))

        # KPI Cards Row
        kpi_row = tk.Frame(frame, bg=COLORS["main_bg"])
        kpi_row.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        for i in range(5):
            kpi_row.grid_columnconfigure(i, weight=1)

        self.kpi_vars = {
            "total": tk.StringVar(value="0"),
            "pending": tk.StringVar(value="0"),
            "completed": tk.StringVar(value="0"),
            "overdue": tk.StringVar(value="0"),
            "workload": tk.StringVar(value="0h / 0h"),
        }
        kpi_defs = [
            ("total", "Total Tasks", COLORS["text_primary"]),
            ("pending", "Pending Tasks", COLORS["accent"]),
            ("completed", "Completed Tasks", COLORS["green_fg"]),
            ("overdue", "Overdue Tasks", COLORS["red_fg"]),
            ("workload", "Period Work / Capacity", COLORS["text_primary"]),
        ]
        self.kpi_value_labels = {}
        for idx, (key, title, fg_color) in enumerate(kpi_defs):
            card = tk.Frame(
                kpi_row,
                bg=COLORS["card_bg"],
                highlightbackground=COLORS["border"],
                highlightthickness=1,
                padx=14,
                pady=10,
            )
            pad_right = 0 if idx == len(kpi_defs) - 1 else 10
            card.grid(row=0, column=idx, sticky="ew", padx=(0, pad_right))

            tk.Label(
                card,
                text=title,
                bg=COLORS["card_bg"],
                fg=COLORS["text_muted"],
                font=("Segoe UI", 9),
            ).pack(anchor="w")
            val_lbl = tk.Label(
                card,
                textvariable=self.kpi_vars[key],
                bg=COLORS["card_bg"],
                fg=fg_color,
                font=("Segoe UI", 16, "bold"),
            )
            val_lbl.pack(anchor="w", pady=(2, 0))
            self.kpi_value_labels[key] = val_lbl

        # Middle split: Priority Recommendation & Conflict Warnings
        mid_row = tk.Frame(frame, bg=COLORS["main_bg"])
        mid_row.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        mid_row.grid_columnconfigure(0, weight=1)
        mid_row.grid_columnconfigure(1, weight=1)

        # Left Card: Priority Recommendation
        prio_card = tk.Frame(
            mid_row,
            bg=COLORS["card_bg"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=14,
            pady=12,
        )
        prio_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        tk.Label(
            prio_card,
            text="Priority Recommendation (Rule-Based)",
            bg=COLORS["card_bg"],
            fg=COLORS["text_primary"],
            font=("Segoe UI", 11, "bold"),
        ).pack(anchor="w")

        self.start_first_var = tk.StringVar(value="")
        tk.Label(
            prio_card,
            textvariable=self.start_first_var,
            bg="#EFF6FF",
            fg="#1E3A8A",
            font=("Segoe UI", 9, "bold"),
            padx=10,
            pady=8,
            wraplength=420,
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(8, 8))

        self.top_priorities_text = tk.Text(
            prio_card,
            height=5,
            bg=COLORS["card_bg"],
            fg=COLORS["text_primary"],
            relief="flat",
            font=("Segoe UI", 9),
            wrap="word",
        )
        self.top_priorities_text.pack(fill="both", expand=True)
        self.top_priorities_text.configure(state="disabled")

        # Right Card: Conflict Warnings & Explanations
        warn_card = tk.Frame(
            mid_row,
            bg=COLORS["card_bg"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=14,
            pady=12,
        )
        warn_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))

        tk.Label(
            warn_card,
            text="Workload Warnings & Explanations (Why)",
            bg=COLORS["card_bg"],
            fg=COLORS["text_primary"],
            font=("Segoe UI", 11, "bold"),
        ).pack(anchor="w")

        self.dash_warnings_text = tk.Text(
            warn_card,
            height=8,
            bg=COLORS["card_bg"],
            fg=COLORS["text_primary"],
            relief="flat",
            font=("Segoe UI", 9),
            wrap="word",
        )
        self.dash_warnings_text.pack(fill="both", expand=True, pady=(8, 0))
        self.dash_warnings_text.configure(state="disabled")

        # Bottom Card: Upcoming Deadlines Table
        upcoming_card = tk.Frame(
            frame,
            bg=COLORS["card_bg"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=14,
            pady=12,
        )
        upcoming_card.grid(row=3, column=0, sticky="nsew")
        upcoming_card.grid_rowconfigure(1, weight=1)
        upcoming_card.grid_columnconfigure(0, weight=1)

        top_bar = tk.Frame(upcoming_card, bg=COLORS["card_bg"])
        top_bar.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        tk.Label(
            top_bar,
            text="Pending Deadlines Timeline",
            bg=COLORS["card_bg"],
            fg=COLORS["text_primary"],
            font=("Segoe UI", 11, "bold"),
        ).pack(side="left")

        tk.Button(
            top_bar,
            text="Open Task Manager →",
            bg="#E2E8F0",
            fg=COLORS["text_primary"],
            relief="flat",
            padx=10,
            pady=4,
            font=("Segoe UI", 8, "bold"),
            cursor="hand2",
            command=lambda: self.switch_view("tasks"),
        ).pack(side="right")

        cols = ("name", "type", "deadline", "hours", "remaining", "status")
        self.dash_tree = ttk.Treeview(
            upcoming_card, columns=cols, show="headings", selectmode="browse"
        )
        headings = {
            "name": ("Task Name", 260),
            "type": ("Type", 95),
            "deadline": ("Deadline", 135),
            "hours": ("Est. Hours", 85),
            "remaining": ("Time Remaining", 140),
            "status": ("Status Indicator", 150),
        }
        for col, (text, width) in headings.items():
            self.dash_tree.heading(col, text=text)
            self.dash_tree.column(col, width=width, anchor="w")

        self._configure_tree_tags(self.dash_tree)
        self.dash_tree.grid(row=1, column=0, sticky="nsew")

        scroll = ttk.Scrollbar(
            upcoming_card, orient="vertical", command=self.dash_tree.yview
        )
        self.dash_tree.configure(yscrollcommand=scroll.set)
        scroll.grid(row=1, column=1, sticky="ns")

        return frame

    # ------------------------------------------------------------------
    # View 2: Manage Tasks (Table + Add/Edit Form)
    # ------------------------------------------------------------------
    def _build_tasks_view(self):
        frame = tk.Frame(self.content_area, bg=COLORS["main_bg"])
        frame.grid(row=0, column=0, sticky="nsew")
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(1, weight=1)

        # Action toolbar
        toolbar = tk.Frame(
            frame,
            bg=COLORS["card_bg"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=12,
            pady=10,
        )
        toolbar.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))

        btn_specs = [
            ("Add Task", COLORS["accent"], "#FFFFFF", self.open_new_task_form),
            ("Edit Selected", "#E2E8F0", COLORS["text_primary"], self.edit_selected_task),
            ("Delete Selected", "#FEE2E2", COLORS["red_fg"], self.delete_selected_task),
            ("Mark Completed", "#DCFCE7", COLORS["green_fg"], self.toggle_selected_complete),
            ("Analyze", "#0F172A", "#FFFFFF", self.run_analysis_action),
        ]
        for text, bg, fg, cmd in btn_specs:
            tk.Button(
                toolbar,
                text=text,
                bg=bg,
                fg=fg,
                relief="flat",
                padx=12,
                pady=6,
                font=("Segoe UI", 9, "bold"),
                cursor="hand2",
                command=cmd,
            ).pack(side="left", padx=(0, 8))

        filter_box = tk.Frame(toolbar, bg=COLORS["card_bg"])
        filter_box.pack(side="right")
        tk.Label(
            filter_box,
            text="Filter:",
            bg=COLORS["card_bg"],
            fg=COLORS["text_muted"],
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left", padx=(0, 6))

        self.task_filter_var = tk.StringVar(value="All Tasks")
        filter_combo = ttk.Combobox(
            filter_box,
            textvariable=self.task_filter_var,
            values=["All Tasks", "Pending", "Completed", "Overdue"],
            state="readonly",
            width=13,
        )
        filter_combo.pack(side="left")
        filter_combo.bind("<<ComboboxSelected>>", lambda _e: self._populate_task_table())

        # Left: Task Table Card
        table_card = tk.Frame(
            frame,
            bg=COLORS["card_bg"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=12,
            pady=12,
        )
        table_card.grid(row=1, column=0, sticky="nsew", padx=(0, 12))
        table_card.grid_rowconfigure(0, weight=1)
        table_card.grid_columnconfigure(0, weight=1)

        cols = ("name", "type", "deadline", "hours", "remaining", "completion", "status")
        self.tasks_tree = ttk.Treeview(
            table_card, columns=cols, show="headings", selectmode="browse"
        )
        headings = {
            "name": ("Task Name", 210),
            "type": ("Type", 85),
            "deadline": ("Deadline", 125),
            "hours": ("Hours", 65),
            "remaining": ("Time Left", 115),
            "completion": ("State", 85),
            "status": ("Analysis Status", 130),
        }
        for col, (text, width) in headings.items():
            self.tasks_tree.heading(col, text=text)
            self.tasks_tree.column(col, width=width, anchor="w")

        self._configure_tree_tags(self.tasks_tree)
        self.tasks_tree.bind("<Double-1>", lambda _e: self.edit_selected_task())
        self.tasks_tree.grid(row=0, column=0, sticky="nsew")

        scroll = ttk.Scrollbar(
            table_card, orient="vertical", command=self.tasks_tree.yview
        )
        self.tasks_tree.configure(yscrollcommand=scroll.set)
        scroll.grid(row=0, column=1, sticky="ns")

        # Right: Add/Edit Task Form Card
        form_card = tk.Frame(
            frame,
            bg=COLORS["card_bg"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=16,
            pady=14,
            width=330,
        )
        form_card.grid(row=1, column=1, sticky="ns")
        form_card.grid_propagate(False)

        self.form_title_var = tk.StringVar(value="Add New Academic Task")
        tk.Label(
            form_card,
            textvariable=self.form_title_var,
            bg=COLORS["card_bg"],
            fg=COLORS["text_primary"],
            font=("Segoe UI", 11, "bold"),
        ).pack(anchor="w", pady=(0, 10))

        self.task_name_var = tk.StringVar()
        self.task_type_var = tk.StringVar(value=TASK_TYPES[0])
        self.task_deadline_var = tk.StringVar(
            value=(datetime.now() + timedelta(days=2)).strftime("%Y-%m-%d 23:59")
        )
        self.task_hours_var = tk.StringVar(value="3.0")
        self.form_study_hours_var = tk.StringVar(
            value=str(self.task_manager.daily_study_hours)
        )

        self._add_form_field(form_card, "Task Name", self.task_name_var)

        tk.Label(
            form_card,
            text="Task Type",
            bg=COLORS["card_bg"],
            fg=COLORS["text_primary"],
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w", pady=(6, 2))
        ttk.Combobox(
            form_card,
            textvariable=self.task_type_var,
            values=list(TASK_TYPES),
            state="readonly",
        ).pack(fill="x")

        self._add_form_field(
            form_card, "Deadline (YYYY-MM-DD HH:MM)", self.task_deadline_var
        )

        quick_date_row = tk.Frame(form_card, bg=COLORS["card_bg"])
        quick_date_row.pack(fill="x", pady=(4, 2))
        for days, label in [(1, "+1 Day"), (3, "+3 Days"), (7, "+7 Days")]:
            tk.Button(
                quick_date_row,
                text=label,
                bg="#E2E8F0",
                fg=COLORS["text_primary"],
                relief="flat",
                padx=8,
                pady=2,
                font=("Segoe UI", 8),
                cursor="hand2",
                command=lambda d=days: self.task_deadline_var.set(
                    (datetime.now() + timedelta(days=d)).strftime("%Y-%m-%d 23:59")
                ),
            ).pack(side="left", padx=(0, 6))

        self._add_form_field(
            form_card, "Estimated Completion Hours", self.task_hours_var
        )
        self._add_form_field(
            form_card, "Available Study Hours / Day", self.form_study_hours_var
        )

        self.form_error_var = tk.StringVar(value="")
        tk.Label(
            form_card,
            textvariable=self.form_error_var,
            bg=COLORS["card_bg"],
            fg=COLORS["red_fg"],
            font=("Segoe UI", 8, "bold"),
            wraplength=290,
            justify="left",
        ).pack(anchor="w", pady=(10, 6))

        btn_row = tk.Frame(form_card, bg=COLORS["card_bg"])
        btn_row.pack(fill="x", pady=(6, 0))

        tk.Button(
            btn_row,
            text="Save Task",
            bg=COLORS["accent"],
            fg="#FFFFFF",
            activebackground=COLORS["accent_hover"],
            activeforeground="#FFFFFF",
            relief="flat",
            padx=14,
            pady=8,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2",
            command=self.save_task_from_form,
        ).pack(side="left", fill="x", expand=True, padx=(0, 6))

        tk.Button(
            btn_row,
            text="Clear",
            bg="#E2E8F0",
            fg=COLORS["text_primary"],
            relief="flat",
            padx=12,
            pady=8,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2",
            command=self.reset_form,
        ).pack(side="left")

        return frame

    # ------------------------------------------------------------------
    # View 3: Detailed Conflict Analysis & Priority Ranking
    # ------------------------------------------------------------------
    def _build_analysis_view(self):
        frame = tk.Frame(self.content_area, bg=COLORS["main_bg"])
        frame.grid(row=0, column=0, sticky="nsew")
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(0, weight=1)
        frame.grid_rowconfigure(1, weight=1)

        report_card = tk.Frame(
            frame,
            bg=COLORS["card_bg"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=14,
            pady=12,
        )
        report_card.grid(row=0, column=0, sticky="nsew", pady=(0, 12))
        report_card.grid_rowconfigure(1, weight=1)
        report_card.grid_columnconfigure(0, weight=1)

        tk.Label(
            report_card,
            text="Step-by-Step Workload Conflict & Collision Report",
            bg=COLORS["card_bg"],
            fg=COLORS["text_primary"],
            font=("Segoe UI", 11, "bold"),
        ).grid(row=0, column=0, sticky="w", pady=(0, 8))

        self.analysis_report_text = tk.Text(
            report_card,
            bg="#F8FAFC",
            fg=COLORS["text_primary"],
            relief="flat",
            font=("Consolas", 9),
            wrap="word",
            padx=10,
            pady=10,
        )
        self.analysis_report_text.grid(row=1, column=0, sticky="nsew")
        report_scroll = ttk.Scrollbar(
            report_card, orient="vertical", command=self.analysis_report_text.yview
        )
        self.analysis_report_text.configure(yscrollcommand=report_scroll.set)
        report_scroll.grid(row=1, column=1, sticky="ns")

        # Bottom: Priority Ranking Table
        prio_card = tk.Frame(
            frame,
            bg=COLORS["card_bg"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            padx=14,
            pady=12,
        )
        prio_card.grid(row=1, column=0, sticky="nsew")
        prio_card.grid_rowconfigure(1, weight=1)
        prio_card.grid_columnconfigure(0, weight=1)

        tk.Label(
            prio_card,
            text="Transparent Priority Ranking (Deadline Proximity + Estimated Hours)",
            bg=COLORS["card_bg"],
            fg=COLORS["text_primary"],
            font=("Segoe UI", 11, "bold"),
        ).grid(row=0, column=0, sticky="w", pady=(0, 8))

        cols = ("rank", "name", "type", "deadline", "hours", "score", "label", "reason")
        self.priority_tree = ttk.Treeview(
            prio_card, columns=cols, show="headings", selectmode="browse"
        )
        headings = {
            "rank": ("Rank", 50),
            "name": ("Task Name", 190),
            "type": ("Type", 85),
            "deadline": ("Deadline", 125),
            "hours": ("Work (h)", 70),
            "score": ("Score", 65),
            "label": ("Priority", 110),
            "reason": ("Rule-Based Breakdown", 320),
        }
        for col, (text, width) in headings.items():
            self.priority_tree.heading(col, text=text)
            self.priority_tree.column(col, width=width, anchor="w")

        self.priority_tree.grid(row=1, column=0, sticky="nsew")
        prio_scroll = ttk.Scrollbar(
            prio_card, orient="vertical", command=self.priority_tree.yview
        )
        self.priority_tree.configure(yscrollcommand=prio_scroll.set)
        prio_scroll.grid(row=1, column=1, sticky="ns")

        return frame

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _add_form_field(self, parent, label_text, variable):
        tk.Label(
            parent,
            text=label_text,
            bg=COLORS["card_bg"],
            fg=COLORS["text_primary"],
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w", pady=(8, 2))
        ttk.Entry(parent, textvariable=variable).pack(fill="x")

    def _configure_tree_tags(self, tree):
        tree.tag_configure("green", background="#F0FDF4", foreground="#14532D")
        tree.tag_configure("orange", background="#FFFBEB", foreground="#92400E")
        tree.tag_configure("red", background="#FEF2F2", foreground="#991B1B")
        tree.tag_configure("gray", background="#F1F5F9", foreground="#64748B")

    def switch_view(self, view_key):
        self.current_view = view_key
        self.views[view_key].tkraise()

        titles = {
            "dashboard": (
                "Dashboard Overview",
                "Monitor deadlines, study capacity, and workload collisions",
            ),
            "tasks": (
                "Manage Academic Tasks",
                "Add, edit, delete, or complete tasks and save changes automatically",
            ),
            "analysis": (
                "Conflict Analysis & Priority Engine",
                "Detailed rule-based workload math, deadline clusters, and start-first ranking",
            ),
        }
        title, subtitle = titles[view_key]
        self.header_title_var.set(title)
        self.header_subtitle_var.set(subtitle)

        for key, btn in self.nav_buttons.items():
            if key == view_key:
                btn.configure(bg=COLORS["sidebar_active"], fg="#FFFFFF")
            else:
                btn.configure(bg=COLORS["sidebar_bg"], fg=COLORS["sidebar_text"])

    def open_new_task_form(self):
        self.reset_form()
        self.switch_view("tasks")

    def reset_form(self):
        self.editing_task_id = None
        self.form_title_var.set("Add New Academic Task")
        self.task_name_var.set("")
        self.task_type_var.set(TASK_TYPES[0])
        self.task_deadline_var.set(
            (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%d 23:59")
        )
        self.task_hours_var.set("3.0")
        self.form_study_hours_var.set(str(self.task_manager.daily_study_hours))
        self.form_error_var.set("")

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    def run_analysis_action(self):
        try:
            self.task_manager.set_daily_study_hours(self.header_study_hours_var.get())
        except ValueError as exc:
            messagebox.showerror("Invalid Study Hours", str(exc))
            self.header_study_hours_var.set(str(self.task_manager.daily_study_hours))
            return

        self.form_study_hours_var.set(str(self.task_manager.daily_study_hours))
        self.refresh_all()

    def save_task_from_form(self):
        self.form_error_var.set("")
        try:
            # Validate and persist daily study hours first
            self.task_manager.set_daily_study_hours(self.form_study_hours_var.get())
            self.header_study_hours_var.set(str(self.task_manager.daily_study_hours))

            name = self.task_name_var.get()
            task_type = self.task_type_var.get()
            deadline = self.task_deadline_var.get()
            hours = self.task_hours_var.get()

            if self.editing_task_id is None:
                self.task_manager.add_task(name, task_type, deadline, hours)
            else:
                self.task_manager.edit_task(
                    self.editing_task_id, name, task_type, deadline, hours
                )
        except ValueError as exc:
            self.form_error_var.set(str(exc))
            messagebox.showerror("Validation Error", str(exc))
            return

        self.reset_form()
        self.refresh_all()

    def _get_selected_task_id(self):
        selection = self.tasks_tree.selection()
        if not selection:
            messagebox.showinfo("No Task Selected", "Please select a task from the table first.")
            return None
        return selection[0]

    def edit_selected_task(self):
        task_id = self._get_selected_task_id()
        if not task_id:
            return
        task = self.task_manager.get_task_by_id(task_id)
        if not task:
            return

        self.editing_task_id = task.task_id
        self.form_title_var.set(f"Edit Task: {task.name[:24]}")
        self.task_name_var.set(task.name)
        self.task_type_var.set(task.task_type)
        self.task_deadline_var.set(task.deadline)
        self.task_hours_var.set(str(task.estimated_hours))
        self.form_study_hours_var.set(str(self.task_manager.daily_study_hours))
        self.form_error_var.set("")

    def delete_selected_task(self):
        task_id = self._get_selected_task_id()
        if not task_id:
            return
        task = self.task_manager.get_task_by_id(task_id)
        if not task:
            return

        confirmed = messagebox.askyesno(
            "Confirm Delete",
            f"Are you sure you want to delete '{task.name}'?",
        )
        if not confirmed:
            return

        self.task_manager.delete_task(task_id)
        if self.editing_task_id == task_id:
            self.reset_form()
        self.refresh_all()

    def toggle_selected_complete(self):
        task_id = self._get_selected_task_id()
        if not task_id:
            return
        self.task_manager.toggle_completed(task_id)
        self.refresh_all()

    # ------------------------------------------------------------------
    # Refresh Views
    # ------------------------------------------------------------------
    def refresh_all(self):
        now = datetime.now()
        period_days = PERIOD_OPTIONS.get(self.period_var.get(), 7)
        tasks = self.task_manager.get_all_tasks()

        self.last_analysis = analyze_workload(
            tasks,
            daily_study_hours=self.task_manager.daily_study_hours,
            period_days=period_days,
            now=now,
        )
        self.last_priority = recommend_priorities(tasks, reference_time=now)

        self._refresh_dashboard(now)
        self._populate_task_table(now)
        self._refresh_analysis_view()

    def _refresh_dashboard(self, now):
        result = self.last_analysis
        color_key = result["indicator_color"]
        bg_map = {
            "green": COLORS["green_bg"],
            "orange": COLORS["orange_bg"],
            "red": COLORS["red_bg"],
        }
        fg_map = {
            "green": COLORS["green_fg"],
            "orange": COLORS["orange_fg"],
            "red": COLORS["red_fg"],
        }

        banner_bg = bg_map[color_key]
        banner_fg = fg_map[color_key]
        self.status_banner.configure(bg=banner_bg)
        self.banner_badge_lbl.configure(bg=banner_bg, fg=banner_fg)
        self.banner_detail_lbl.configure(bg=banner_bg)

        self.banner_badge_var.set(f"SCHEDULE STATUS: {result['overall_status'].upper()}")
        self.banner_detail_var.set(result["explanations"][0])

        self.kpi_vars["total"].set(str(result["total_count"]))
        self.kpi_vars["pending"].set(str(result["pending_count"]))
        self.kpi_vars["completed"].set(str(result["completed_count"]))
        self.kpi_vars["overdue"].set(str(result["overdue_count"]))
        self.kpi_vars["workload"].set(
            f"{result['period_workload_hours']}h / {result['period_available_hours']}h"
        )

        # Priority summary card
        self.start_first_var.set(self.last_priority["summary"])
        self.top_priorities_text.configure(state="normal")
        self.top_priorities_text.delete("1.0", "end")
        ranked = self.last_priority["ranked_tasks"]
        if not ranked:
            self.top_priorities_text.insert("end", "No pending tasks currently require action.")
        else:
            for idx, item in enumerate(ranked[:4], start=1):
                t = item["task"]
                self.top_priorities_text.insert(
                    "end",
                    f"{idx}. [{item['priority_label']}] {t.name} — {item['reason']}\n",
                )
        self.top_priorities_text.configure(state="disabled")

        # Warnings card
        self.dash_warnings_text.configure(state="normal")
        self.dash_warnings_text.delete("1.0", "end")
        for idx, text in enumerate(result["explanations"], start=1):
            self.dash_warnings_text.insert("end", f"• {text}\n\n")
        self.dash_warnings_text.configure(state="disabled")

        # Pending Deadlines Tree
        for row_id in self.dash_tree.get_children():
            self.dash_tree.delete(row_id)

        pending_tasks = self.task_manager.get_pending_tasks()
        for task in pending_tasks:
            hours_left = (task.deadline_dt - now).total_seconds() / 3600.0
            status_text, tag = result["task_statuses"].get(
                task.task_id, ("Manageable", "green")
            )
            self.dash_tree.insert(
                "",
                "end",
                iid=task.task_id,
                values=(
                    task.name,
                    task.task_type,
                    task.deadline,
                    f"{task.estimated_hours}h",
                    format_time_remaining(hours_left),
                    status_text,
                ),
                tags=(tag,),
            )

    def _populate_task_table(self, now=None):
        now = now or datetime.now()
        result = self.last_analysis
        for row_id in self.tasks_tree.get_children():
            self.tasks_tree.delete(row_id)

        selected_filter = self.task_filter_var.get()
        for task in self.task_manager.get_all_tasks():
            hours_left = (task.deadline_dt - now).total_seconds() / 3600.0
            is_overdue = not task.completed and hours_left < 0

            if selected_filter == "Pending" and task.completed:
                continue
            if selected_filter == "Completed" and not task.completed:
                continue
            if selected_filter == "Overdue" and not is_overdue:
                continue

            completion_label = "Completed" if task.completed else "Pending"
            time_left_str = (
                "Done" if task.completed else format_time_remaining(hours_left)
            )
            status_text, tag = result["task_statuses"].get(
                task.task_id, ("Manageable", "green")
            )

            self.tasks_tree.insert(
                "",
                "end",
                iid=task.task_id,
                values=(
                    task.name,
                    task.task_type,
                    task.deadline,
                    f"{task.estimated_hours}h",
                    time_left_str,
                    completion_label,
                    status_text,
                ),
                tags=(tag,),
            )

    def _refresh_analysis_view(self):
        result = self.last_analysis
        lines = [
            "=== WORKLOAD & DEADLINE COLLISION REPORT ===",
            f"Analysis Window     : {self.period_var.get()}",
            f"Daily Study Capacity: {result['daily_study_hours']} hours/day",
            f"Pending Tasks       : {result['pending_count']} "
            f"(Completed excluded: {result['completed_count']})",
            f"Period Workload     : {result['period_workload_hours']} hours",
            f"Available Study Time: {result['period_available_hours']} hours",
            f"Time Balance        : {result['workload_balance_hours']:+.2f} hours",
            f"Overall Status      : {result['overall_status']}",
            "",
            "--- Why This Result Was Generated ---",
        ]
        for msg in result["explanations"]:
            lines.append(f" * {msg}")

        if result["period_tasks"]:
            lines.append("")
            lines.append("--- Cumulative Deadline Capacity Check ---")
            lines.append(
                f"{'Task':<26} {'Deadline':<17} {'Cum.Work':>9} {'Avail':>8} {'Balance':>9}"
            )
            lines.append("-" * 74)
            for item in result["period_tasks"]:
                t = item["task"]
                balance = round(
                    item["available_until_deadline"] - item["cumulative_workload"], 2
                )
                lines.append(
                    f"{t.name[:25]:<26} {t.deadline:<17} "
                    f"{item['cumulative_workload']:>8.1f}h "
                    f"{item['available_until_deadline']:>7.1f}h "
                    f"{balance:>+8.1f}h"
                )

        if result["clusters"]:
            lines.append("")
            lines.append("--- Detected Deadline Clusters (<= 48h apart) ---")
            for idx, cluster in enumerate(result["clusters"], start=1):
                lines.append(
                    f" Cluster {idx}: {', '.join(cluster['task_names'])} "
                    f"| Span: {cluster['span_hours']}h | Combined Work: {cluster['total_hours']}h"
                )

        self.analysis_report_text.configure(state="normal")
        self.analysis_report_text.delete("1.0", "end")
        self.analysis_report_text.insert("1.0", "\n".join(lines))
        self.analysis_report_text.configure(state="disabled")

        for row_id in self.priority_tree.get_children():
            self.priority_tree.delete(row_id)

        for idx, item in enumerate(self.last_priority["ranked_tasks"], start=1):
            t = item["task"]
            self.priority_tree.insert(
                "",
                "end",
                values=(
                    f"#{idx}",
                    t.name,
                    t.task_type,
                    t.deadline,
                    f"{t.estimated_hours}h",
                    item["score"],
                    item["priority_label"],
                    item["reason"],
                ),
            )


def run_app():
    """Initialize the Tk root window and start the GUI main loop."""
    root = tk.Tk()
    DeadlineCollisionApp(root)
    root.mainloop()
