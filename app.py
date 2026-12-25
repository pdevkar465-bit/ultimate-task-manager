
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, date, timedelta
import calendar
import json
import os

# ================= CONFIGURATION =================

FILE = "ultimate_tasks.json"

BG = "#111827"
PANEL = "#1F2937"
CARD = "#273449"
ACCENT = "#7C6CFF"
WHITE = "#F9FAFB"
MUTED = "#9CA3AF"
GREEN = "#22C55E"
RED = "#EF4444"
ORANGE = "#F59E0B"

tasks = []
selected_date = date.today()
current_month = date.today().replace(day=1)
active_filter = "All"
reminded = set()

# ================= DATA MANAGEMENT =================

def load_data():
    global tasks

    if os.path.exists(FILE):
        try:
            with open(FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)

            if isinstance(loaded, list):
                tasks = [
                    t for t in loaded
                    if isinstance(t, dict)
                    and all(k in t for k in (
                        "name", "deadline", "time",
                        "priority", "done"
                    ))
                ]
        except (json.JSONDecodeError, OSError):
            tasks = []

def save_data():
    try:
        with open(FILE, "w", encoding="utf-8") as f:
            json.dump(tasks, f, indent=4)
    except OSError as error:
        messagebox.showerror("Save Error", str(error))

def get_deadline(task):
    try:
        return datetime.strptime(
            task["deadline"] + " " + task["time"],
            "%Y-%m-%d %H:%M"
        )
    except (ValueError, KeyError, TypeError):
        return None

def task_due_today(task):
    return task.get("deadline") == date.today().isoformat()

def task_in_week(task):
    d = get_deadline(task)
    today = date.today()

    return (
        d is not None
        and today <= d.date() <= today + timedelta(days=6)
    )

def task_in_month(task):
    d = get_deadline(task)
    today = date.today()

    return (
        d is not None
        and d.year == today.year
        and d.month == today.month
    )

# ================= UI HELPERS =================

def make_button(parent, text, command, color=ACCENT):
    btn = tk.Button(
        parent,
        text=text,
        command=command,
        bg=color,
        fg=WHITE,
        activebackground=color,
        activeforeground=WHITE,
        font=("Arial", 10, "bold"),
        relief="flat",
        bd=0,
        padx=12,
        pady=9,
        cursor="hand2"
    )

    def on_enter(event):
        btn.config(bg="#5145CD")

    def on_leave(event):
        btn.config(bg=color)

    btn.bind("<Enter>", on_enter)
    btn.bind("<Leave>", on_leave)

    return btn

# ================= TASK ACTIONS =================

def add_task():
    name = title_entry.get().strip()
    deadline = date_entry.get().strip()
    task_time = time_entry.get().strip()
    level = priority_var.get()

    if not name:
        messagebox.showwarning(
            "Warning", "Enter a task name."
        )
        return

    try:
        datetime.strptime(deadline, "%Y-%m-%d")
        datetime.strptime(task_time, "%H:%M")
    except ValueError:
        messagebox.showwarning(
            "Invalid Date",
            "Date: YYYY-MM-DD\nTime: HH:MM"
        )
        return

    tasks.append({
        "name": name,
        "deadline": deadline,
        "time": task_time,
        "priority": level,
        "done": False
    })

    title_entry.delete(0, tk.END)
    save_data()
    refresh_all()

def delete_task():
    selection = task_tree.selection()

    if not selection:
        messagebox.showinfo(
            "Select Task", "Select a task first."
        )
        return

    index = int(
        task_tree.item(selection[0], "values")[0]
    )

    if messagebox.askyesno(
        "Confirm", "Delete this task?"
    ):
        tasks.pop(index)
        save_data()
        refresh_all()

def toggle_task():
    selection = task_tree.selection()

    if not selection:
        messagebox.showinfo(
            "Select Task", "Select a task first."
        )
        return

    index = int(
        task_tree.item(selection[0], "values")[0]
    )

    tasks[index]["done"] = not tasks[index]["done"]

    save_data()
    refresh_all()

def edit_task():
    selection = task_tree.selection()

    if not selection:
        messagebox.showinfo(
            "Select Task", "Select a task first."
        )
        return

    index = int(
        task_tree.item(selection[0], "values")[0]
    )

    task = tasks[index]

    window = tk.Toplevel(root)
    window.title("Edit Task")
    window.geometry("370x390")
    window.configure(bg=PANEL)
    window.transient(root)
    window.grab_set()

    def add_field(label, value):
        tk.Label(
            window,
            text=label,
            bg=PANEL,
            fg=WHITE
        ).pack(pady=(8, 2))

        entry = tk.Entry(
            window,
            width=35,
            bg=CARD,
            fg=WHITE,
            insertbackground=WHITE
        )
        entry.insert(0, value)
        entry.pack(pady=3, ipady=5)

        return entry

    name = add_field("Task Name", task["name"])
    deadline = add_field(
        "Deadline (YYYY-MM-DD)",
        task["deadline"]
    )
    task_time = add_field(
        "Time (HH:MM)",
        task["time"]
    )

    tk.Label(
        window,
        text="Priority",
        bg=PANEL,
        fg=WHITE
    ).pack(pady=5)

    level = ttk.Combobox(
        window,
        values=["High", "Medium", "Low"],
        state="readonly"
    )
    level.set(task["priority"])
    level.pack()

    def save_edit():
        try:
            datetime.strptime(
                deadline.get(), "%Y-%m-%d"
            )
            datetime.strptime(
                task_time.get(), "%H:%M"
            )
        except ValueError:
            messagebox.showerror(
                "Error", "Invalid date or time."
            )
            return

        if not name.get().strip():
            messagebox.showerror(
                "Error", "Task name cannot be empty."
            )
            return

        task["name"] = name.get().strip()
        task["deadline"] = deadline.get()
        task["time"] = task_time.get()
        task["priority"] = level.get()

        save_data()
        window.destroy()
        refresh_all()

    make_button(
        window, "SAVE CHANGES", save_edit
    ).pack(pady=20)

# ================= FILTER AND SEARCH =================

def visible_tasks():
    result = []

    for i, task in enumerate(tasks):

        if active_filter == "Today":
            if not task_due_today(task):
                continue

        elif active_filter == "This Week":
            if not task_in_week(task):
                continue

        elif active_filter == "This Month":
            if not task_in_month(task):
                continue

        elif active_filter == "Pending":
            if task["done"]:
                continue

        elif active_filter == "Completed":
            if not task["done"]:
                continue

        result.append((i, task))

    return result

def set_filter(value):
    global active_filter

    active_filter = value
    filter_label.config(text="View: " + value)

    refresh_tasks()

def insert_task(index, task):
    status = (
        "Completed" if task["done"] else "Pending"
    )

    task_tree.insert(
        "",
        "end",
        values=(
            index,
            task["name"],
            task["deadline"],
            task["time"],
            task["priority"],
            status
        ),
        tags=(task["priority"],)
    )

def refresh_tasks():
    task_tree.delete(*task_tree.get_children())

    query = search_var.get().lower()

    for index, task in visible_tasks():
        if query and query not in task["name"].lower():
            continue

        insert_task(index, task)

def search_tasks(*args):
    refresh_tasks()

# ================= DASHBOARD =================

def refresh_dashboard():
    total = len(tasks)
    completed = sum(t["done"] for t in tasks)
    pending = total - completed

    overdue = sum(
        not t["done"]
        and get_deadline(t) is not None
        and get_deadline(t) < datetime.now()
        for t in tasks
    )

    stats_total.config(text=str(total))
    stats_completed.config(text=str(completed))
    stats_pending.config(text=str(pending))
    stats_overdue.config(text=str(overdue))

    percent = (
        int(completed / total * 100)
        if total else 0
    )

    progress_bar["value"] = percent
    progress_text.config(
        text=f"{percent}% completed"
    )

def refresh_all():
    refresh_tasks()
    refresh_dashboard()
    draw_calendar()

# ================= CALENDAR =================

def change_month(amount):
    global current_month

    month = current_month.month + amount
    year = current_month.year

    if month < 1:
        month = 12
        year -= 1

    elif month > 12:
        month = 1
        year += 1

    current_month = date(year, month, 1)

    draw_calendar()

def show_day(day):
    global selected_date

    selected_date = day

    day_title.config(
        text=day.strftime("%A, %d %B %Y")
    )

    day_list.delete(0, tk.END)

    found = False

    for task in tasks:
        if task["deadline"] == day.isoformat():

            status = (
                "✓" if task["done"] else "○"
            )

            day_list.insert(
                tk.END,
                f"{status} {task['name']} ({task['time']})"
            )

            found = True

    if not found:
        day_list.insert(
            tk.END, "No tasks for this day."
        )

    draw_calendar()

def draw_calendar():
    for widget in calendar_grid.winfo_children():
        widget.destroy()

    month_title.config(
        text=current_month.strftime("%B %Y")
    )

    weekdays = [
        "Mon", "Tue", "Wed",
        "Thu", "Fri", "Sat", "Sun"
    ]

    for col, name in enumerate(weekdays):
        tk.Label(
            calendar_grid,
            text=name,
            bg=PANEL,
            fg=MUTED,
            font=("Arial", 9, "bold")
        ).grid(
            row=0, column=col,
            padx=3, pady=5
        )

    weeks = calendar.monthcalendar(
        current_month.year,
        current_month.month
    )

    for row, week in enumerate(weeks, 1):

        for col, day in enumerate(week):

            if day == 0:
                continue

            d = date(
                current_month.year,
                current_month.month,
                day
            )

            has_task = any(
                t["deadline"] == d.isoformat()
                for t in tasks
            )

            bg = (
                ACCENT if d == selected_date
                else GREEN if has_task
                else CARD
            )

            btn = tk.Button(
                calendar_grid,
                text=f"{day}{' •' if has_task else ''}",
                bg=bg,
                fg=WHITE,
                activebackground=ACCENT,
                relief="flat",
                width=5,
                height=2,
                command=lambda chosen=d: show_day(chosen)
            )

            btn.grid(
                row=row,
                column=col,
                padx=3,
                pady=3
            )

# ================= REMINDERS =================

def check_reminders():
    now = datetime.now()

    for index, task in enumerate(tasks):

        deadline = get_deadline(task)

        if deadline is None or task["done"]:
            continue

        if deadline <= now and index not in reminded:

            reminded.add(index)

            messagebox.showinfo(
                "Task Reminder",
                f"Task: {task['name']}\n"
                f"Deadline: {task['deadline']} "
                f"{task['time']}"
            )

    root.after(15000, check_reminders)

# ================= MAIN WINDOW =================

load_data()

root = tk.Tk()
root.title("Ultimate Task Manager")
root.geometry("1100x760")
root.minsize(850, 650)
root.configure(bg=BG)

# ================= STYLE =================

style = ttk.Style()
style.theme_use("clam")

style.configure(
    "Treeview",
    background=PANEL,
    foreground=WHITE,
    fieldbackground=PANEL,
    rowheight=32,
    borderwidth=0
)

style.configure(
    "Treeview.Heading",
    background=BG,
    foreground=WHITE,
    font=("Arial", 10, "bold")
)

style.map(
    "Treeview",
    background=[("selected", ACCENT)],
    foreground=[("selected", WHITE)]
)

style.configure(
    "Horizontal.TProgressbar",
    troughcolor=PANEL,
    background=GREEN
)

# ================= HEADER =================

header = tk.Frame(root, bg=BG)
header.pack(fill="x", padx=25, pady=18)

tk.Label(
    header,
    text="ULTIMATE TASK MANAGER",
    bg=BG,
    fg=WHITE,
    font=("Arial", 22, "bold")
).pack(side="left")

tk.Label(
    header,
    text=date.today().strftime("%A, %d %B %Y"),
    bg=BG,
    fg=MUTED,
    font=("Arial", 11)
).pack(side="right")

# ================= TABS =================

notebook = ttk.Notebook(root)
notebook.pack(
    fill="both",
    expand=True,
    padx=20,
    pady=10
)

dashboard = tk.Frame(notebook, bg=BG)
task_page = tk.Frame(notebook, bg=BG)
calendar_page = tk.Frame(notebook, bg=BG)

notebook.add(dashboard, text="Dashboard")
notebook.add(task_page, text="My Tasks")
notebook.add(calendar_page, text="Calendar")

# ================= DASHBOARD =================

tk.Label(
    dashboard,
    text="Your Overview",
    bg=BG,
    fg=WHITE,
    font=("Arial", 20, "bold")
).pack(anchor="w", padx=20, pady=20)

cards = tk.Frame(dashboard, bg=BG)
cards.pack(fill="x", padx=15)

def create_card(parent, title, color):
    card = tk.Frame(
        parent,
        bg=PANEL,
        padx=20,
        pady=18
    )

    card.pack(
        side="left",
        fill="both",
        expand=True,
        padx=7
    )

    tk.Label(
        card,
        text=title,
        bg=PANEL,
        fg=MUTED,
        font=("Arial", 10)
    ).pack()

    value = tk.Label(
        card,
        text="0",
        bg=PANEL,
        fg=color,
        font=("Arial", 25, "bold")
    )

    value.pack(pady=8)

    return value

stats_total = create_card(
    cards, "TOTAL TASKS", WHITE
)

stats_completed = create_card(
    cards, "COMPLETED", GREEN
)

stats_pending = create_card(
    cards, "PENDING", ORANGE
)

stats_overdue = create_card(
    cards, "OVERDUE", RED
)

tk.Label(
    dashboard,
    text="Overall Progress",
    bg=BG,
    fg=WHITE,
    font=("Arial", 14, "bold")
).pack(anchor="w", padx=25, pady=(30, 8))

progress_text = tk.Label(
    dashboard,
    text="0%",
    bg=BG,
    fg=GREEN,
    font=("Arial", 12, "bold")
)

progress_text.pack(anchor="w", padx=25)

progress_bar = ttk.Progressbar(
    dashboard,
    length=600,
    mode="determinate",
    style="Horizontal.TProgressbar"
)

progress_bar.pack(
    fill="x",
    padx=25,
    pady=10
)

tk.Label(
    dashboard,
    text="Manage your tasks and deadlines from the tabs above.",
    bg=BG,
    fg=MUTED,
    font=("Arial", 11)
).pack(pady=30)

# ================= TASK PAGE =================

tk.Label(
    task_page,
    text="Manage Your Tasks",
    bg=BG,
    fg=WHITE,
    font=("Arial", 19, "bold")
).pack(anchor="w", padx=20, pady=15)

form = tk.Frame(
    task_page,
    bg=PANEL,
    padx=12,
    pady=12
)

form.pack(fill="x", padx=15)

tk.Label(
    form,
    text="Task Name",
    bg=PANEL,
    fg=WHITE
).grid(row=0, column=0)

title_entry = tk.Entry(form, width=24)
title_entry.grid(
    row=1, column=0,
    padx=5, pady=5
)

tk.Label(
    form,
    text="Deadline (YYYY-MM-DD)",
    bg=PANEL,
    fg=WHITE
).grid(row=0, column=1)

date_entry = tk.Entry(form, width=18)
date_entry.grid(
    row=1, column=1,
    padx=5, pady=5
)

date_entry.insert(
    0, date.today().isoformat()
)

tk.Label(
    form,
    text="Time (HH:MM)",
    bg=PANEL,
    fg=WHITE
).grid(row=0, column=2)

time_entry = tk.Entry(form, width=10)
time_entry.grid(
    row=1, column=2,
    padx=5, pady=5
)

time_entry.insert(0, "18:00")

tk.Label(
    form,
    text="Priority",
    bg=PANEL,
    fg=WHITE
).grid(row=0, column=3)

priority_var = tk.StringVar(value="Medium")

ttk.Combobox(
    form,
    textvariable=priority_var,
    values=["High", "Medium", "Low"],
    state="readonly",
    width=10
).grid(
    row=1, column=3,
    padx=5, pady=5
)

make_button(
    form, "Add Task", add_task
).grid(
    row=1, column=4,
    padx=8
)

# ================= SEARCH AND FILTER =================

toolbar = tk.Frame(task_page, bg=BG)
toolbar.pack(
    fill="x",
    padx=15,
    pady=10
)

search_var = tk.StringVar()

search_entry = tk.Entry(
    toolbar,
    textvariable=search_var,
    font=("Arial", 11),
    width=25
)

search_entry.pack(
    side="left",
    padx=5,
    ipady=5
)

search_var.trace_add(
    "write", search_tasks
)

filter_var = tk.StringVar(value="All")

filter_menu = ttk.Combobox(
    toolbar,
    textvariable=filter_var,
    values=[
        "All",
        "Today",
        "This Week",
        "This Month",
        "Pending",
        "Completed"
    ],
    state="readonly",
    width=14
)

filter_menu.pack(
    side="left",
    padx=5
)

filter_menu.bind(
    "<<ComboboxSelected>>",
    lambda event: set_filter(filter_var.get())
)

filter_label = tk.Label(
    toolbar,
    text="View: All",
    bg=BG,
    fg=MUTED
)

filter_label.pack(
    side="left",
    padx=10
)

# ================= TASK TABLE =================

columns = (
    "id", "name", "deadline",
    "time", "priority", "status"
)

task_tree = ttk.Treeview(
    task_page,
    columns=columns,
    show="headings",
    height=10
)

headings = {
    "id": "ID",
    "name": "Task",
    "deadline": "Deadline",
    "time": "Time",
    "priority": "Priority",
    "status": "Status"
}

for col, heading in headings.items():
    task_tree.heading(col, text=heading)

    task_tree.column(
        col,
        width=55 if col == "id" else 140,
        anchor="center"
    )

task_tree.pack(
    fill="both",
    expand=True,
    padx=15,
    pady=8
)

task_tree.tag_configure(
    "High", foreground="#FF7777"
)

task_tree.tag_configure(
    "Medium", foreground="#FFC66D"
)

task_tree.tag_configure(
    "Low", foreground="#8BE9A8"
)

# ================= TASK BUTTONS =================

actions = tk.Frame(task_page, bg=BG)
actions.pack(pady=12)

make_button(
    actions,
    "Complete / Undo",
    toggle_task,
    GREEN
).pack(side="left", padx=5)

make_button(
    actions,
    "Edit Task",
    edit_task
).pack(side="left", padx=5)

make_button(
    actions,
    "Delete Task",
    delete_task,
    RED
).pack(side="left", padx=5)

# ================= CALENDAR PAGE =================

tk.Label(
    calendar_page,
    text="Monthly Calendar",
    bg=BG,
    fg=WHITE,
    font=("Arial", 20, "bold")
).pack(pady=15)

month_bar = tk.Frame(
    calendar_page,
    bg=BG
)

month_bar.pack()

make_button(
    month_bar,
    "Previous",
    lambda: change_month(-1)
).pack(side="left", padx=10)

month_title = tk.Label(
    month_bar,
    text="",
    bg=BG,
    fg=WHITE,
    font=("Arial", 16, "bold"),
    width=18
)

month_title.pack(side="left", padx=10)

make_button(
    month_bar,
    "Next",
    lambda: change_month(1)
).pack(side="left", padx=10)

calendar_grid = tk.Frame(
    calendar_page,
    bg=PANEL,
    padx=10,
    pady=10
)

calendar_grid.pack(pady=15)

day_title = tk.Label(
    calendar_page,
    text="",
    bg=BG,
    fg=WHITE,
    font=("Arial", 14, "bold")
)

day_title.pack(pady=8)

day_list = tk.Listbox(
    calendar_page,
    bg=PANEL,
    fg=WHITE,
    font=("Arial", 11),
    relief="flat",
    height=7
)

day_list.pack(
    fill="x",
    padx=30,
    pady=10
)

# ================= START APP =================

show_day(selected_date)
refresh_all()
check_reminders()

root.mainloop()
