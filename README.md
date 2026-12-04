# StudySprint

**An Intelligent Student Productivity Assistant**

StudySprint is a Streamlit web app that helps students plan study tasks, track deadlines and focus on what needs attention first.

## Problem Statement

Students juggle assignments, quizzes and projects across several subjects. Deadlines are easy to lose track of, and plain to-do lists don't show which task needs attention first. As a result, work is often finished late or in a rush.

## Project Objectives

- Provide one place to record study tasks with a subject, deadline and priority.
- Automatically rank pending tasks by how urgent their deadlines are.
- Give a clear view of progress through metrics and charts.
- Keep all data stored locally, with no accounts or API keys.

## Key Features

- **Dashboard:** metric cards for total, completed, pending and overdue tasks and completion percentage, plus four Plotly charts and a priority queue of pending tasks.
- **Add Task:** form with title (required), subject, description, deadline date picker and priority (High, Medium, Low).
- **Manage Tasks:** table of all tasks with filters (All, Pending, Overdue, Completed), a Mark Completed button and a Delete button with confirmation.
- **Intelligent prioritization:** every task gets an urgency label based on the days left until its deadline.
- **Clear feedback:** success and error messages, and friendly messages when no tasks exist.

## Technology Stack

| Area | Technology |
|------|------------|
| Language | Python 3 |
| Frontend | Streamlit |
| Data handling | pandas |
| Charts | Plotly |
| Database | SQLite (built-in `sqlite3`) |

## Project Architecture

```
study/
├── app.py            # Streamlit UI, urgency logic and dashboard charts
├── database.py       # SQLite data layer (all database operations)
├── requirements.txt  # Python dependencies
├── README.md
├── .gitignore
└── studysprint.db    # Created automatically on first run (not committed)
```

- **`app.py`** handles the interface and the prioritization logic. It never runs SQL directly.
- **`database.py`** is the only module that touches SQLite. It uses parameterized queries and exposes `init_db()`, `add_task()`, `get_tasks()`, `update_task_status()` and `delete_task()`.
- **`studysprint.db`** holds a single `tasks` table: `id`, `title`, `subject`, `description`, `deadline`, `priority`, `status` (default `Pending`) and `created_at`.

## Installation

Requires Python 3.11 or newer (needed by the Streamlit 1.68 release the app was developed and tested with).

```bash
# 1. Open the project folder
cd study

# 2. Create a virtual environment
python -m venv venv

# 3. Activate it
venv\Scripts\activate          # Windows
source venv/bin/activate       # macOS / Linux

# 4. Install dependencies
pip install -r requirements.txt
```

## How to Run

```bash
streamlit run app.py
```

Streamlit opens the app in your browser, usually at `http://localhost:8501`. The database file `studysprint.db` is created automatically on the first run.

## How Intelligent Task Prioritization Works

For each task, the app compares the deadline with today's date to get the days remaining, then assigns a status:

| Status | Rule |
|--------|------|
| **Overdue** | Deadline has passed and the task is still pending |
| **Critical** | Due today or tomorrow |
| **Urgent** | Due in 2 to 3 days |
| **Upcoming** | Due in more than 3 days |
| **Completed** | Task is marked done (always shown as Completed) |

Pending tasks are sorted by urgency (Overdue first), then by earliest deadline, then by priority (High, Medium, Low). Completed tasks are listed last. The Dashboard's **Priority Queue** shows this ordering for pending tasks.

## Future Improvements

- Edit existing tasks.
- Reminders and notifications for approaching deadlines.
- Recurring tasks and study-session timers.
- Search and filter by subject or priority.
- User accounts and cloud storage.
- Export tasks to CSV or calendar formats.
