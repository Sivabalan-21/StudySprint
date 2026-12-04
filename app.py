"""StudySprint - Intelligent Student Productivity Assistant (Streamlit frontend)."""

from datetime import date

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from database import add_task, delete_task, get_tasks, init_db, update_task_status

st.set_page_config(page_title="StudySprint", page_icon="📚", layout="wide")

# ----------------------------------------------------------------------------
# Constants
# ----------------------------------------------------------------------------
PAGES = ["Dashboard", "Add Task", "Manage Tasks"]
PRIORITIES = ["High", "Medium", "Low"]
PRIORITY_RANK = {"High": 0, "Medium": 1, "Low": 2}

# Urgency categories, most urgent first. "Completed" always sorts last.
URGENCY_RANK = {"Overdue": 0, "Critical": 1, "Urgent": 2, "Upcoming": 3, "Completed": 4}

PRIMARY = "#4F46E5"
COLORS = {
    "Overdue": "#EF4444",
    "Critical": "#F97316",
    "Urgent": "#EAB308",
    "Upcoming": "#3B82F6",
    "Completed": "#22C55E",
    "Pending": PRIMARY,
}
PRIORITY_COLORS = {"High": "#EF4444", "Medium": "#EAB308", "Low": "#22C55E"}
STATUS_CELL_STYLE = {
    "Overdue": "background-color:#FEE2E2;color:#991B1B;font-weight:600",
    "Critical": "background-color:#FFEDD5;color:#9A3412;font-weight:600",
    "Urgent": "background-color:#FEF9C3;color:#854D0E;font-weight:600",
    "Upcoming": "background-color:#DBEAFE;color:#1E40AF;font-weight:600",
    "Completed": "background-color:#DCFCE7;color:#166534;font-weight:600",
}

CSS = """
<style>
.block-container {padding-top: 2rem;}
.ss-hero {background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 100%);
          padding: 1.4rem 1.8rem; border-radius: 16px; margin-bottom: 1.2rem;}
.ss-hero h1 {color: #FFFFFF; margin: 0; padding: 0; font-size: 2.2rem;}
.ss-hero p {color: #E0E7FF; margin: 0.3rem 0 0 0; font-size: 1rem;}
.ss-card {background: #FFFFFF; border-radius: 14px; padding: 1rem 1.2rem;
          box-shadow: 0 2px 10px rgba(15, 23, 42, 0.10);}
.ss-label {color: #64748B; font-size: 0.85rem; font-weight: 600;
           text-transform: uppercase; letter-spacing: 0.04em;}
.ss-value {font-size: 2.2rem; font-weight: 700; line-height: 1.2;}
.ss-caption {color: #94A3B8; font-size: 0.8rem;}
</style>
"""


# ----------------------------------------------------------------------------
# Task logic
# ----------------------------------------------------------------------------
def classify(deadline_text, completed, today):
    """Return (days_left, urgency) for a task.

    days_left is None if the stored deadline cannot be parsed.
    """
    try:
        days_left = (date.fromisoformat(deadline_text) - today).days
    except (TypeError, ValueError):
        days_left = None

    if completed:
        return days_left, "Completed"
    if days_left is None:
        return None, "Upcoming"
    if days_left < 0:
        return days_left, "Overdue"
    if days_left <= 1:
        return days_left, "Critical"
    if days_left <= 3:
        return days_left, "Urgent"
    return days_left, "Upcoming"


def days_label(days_left, completed):
    """Human readable remaining time."""
    if completed or days_left is None:
        return "—"
    if days_left < 0:
        overdue = -days_left
        return f"{overdue} day{'s' if overdue != 1 else ''} overdue"
    if days_left == 0:
        return "Today"
    if days_left == 1:
        return "Tomorrow"
    return f"{days_left} days"


def load_tasks():
    """Fetch tasks from the database and add urgency information.

    Pending tasks come first, sorted by urgency, deadline and priority;
    completed tasks are listed last.
    """
    today = date.today()
    tasks = []
    for row in get_tasks():
        completed = row.get("status") == "Completed"
        days_left, urgency = classify(row.get("deadline"), completed, today)
        tasks.append(
            {
                **row,
                "completed": completed,
                "days_left": days_left,
                "urgency": urgency,
                "days_text": days_label(days_left, completed),
            }
        )
    tasks.sort(
        key=lambda t: (
            URGENCY_RANK[t["urgency"]],
            t["deadline"] or "",
            PRIORITY_RANK.get(t["priority"], len(PRIORITY_RANK)),
            t["id"],
        )
    )
    return tasks


def compute_stats(tasks):
    total = len(tasks)
    completed = sum(1 for t in tasks if t["completed"])
    overdue = sum(1 for t in tasks if t["urgency"] == "Overdue")
    return {
        "total": total,
        "completed": completed,
        "pending": total - completed,
        "overdue": overdue,
        "percent": (completed / total * 100) if total else 0.0,
    }


def tasks_to_table(tasks, include_description=False):
    """Convert task dicts into a display-ready DataFrame."""
    rows = []
    for t in tasks:
        row = {
            "ID": t["id"],
            "Title": t["title"],
            "Subject": t["subject"],
        }
        if include_description:
            row["Description"] = t["description"] or ""
        row.update(
            {
                "Deadline": t["deadline"],
                "Time Left": t["days_text"],
                "Priority": t["priority"],
                "Status": t["urgency"],
            }
        )
        rows.append(row)
    return pd.DataFrame(rows)


def style_status(value):
    return STATUS_CELL_STYLE.get(value, "")


def show_table(tasks, include_description=False):
    table = tasks_to_table(tasks, include_description)
    st.dataframe(
        table.style.map(style_status, subset=["Status"]),
        hide_index=True,
        width="stretch",
    )


# ----------------------------------------------------------------------------
# UI helpers
# ----------------------------------------------------------------------------
def flash(kind, message):
    """Store a message that survives the next st.rerun()."""
    st.session_state["flash"] = (kind, message)


def show_flash():
    item = st.session_state.pop("flash", None)
    if item:
        kind, message = item
        if kind == "success":
            st.success(message, icon="✅")
        else:
            st.error(message, icon="🚫")


def hero(title, subtitle):
    st.markdown(
        f'<div class="ss-hero"><h1>{title}</h1><p>{subtitle}</p></div>',
        unsafe_allow_html=True,
    )


def metric_card(label, value, accent, caption=""):
    st.markdown(
        f'<div class="ss-card" style="border-top:4px solid {accent}">'
        f'<div class="ss-label">{label}</div>'
        f'<div class="ss-value" style="color:{accent}">{value}</div>'
        f'<div class="ss-caption">{caption}</div></div>',
        unsafe_allow_html=True,
    )


def style_figure(fig, title):
    fig.update_layout(
        title=dict(text=title, x=0, font=dict(size=16)),
        height=320,
        margin=dict(l=10, r=10, t=50, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


# ----------------------------------------------------------------------------
# Pages
# ----------------------------------------------------------------------------
def render_dashboard():
    hero("StudySprint", "Your intelligent student productivity assistant")
    show_flash()

    tasks = load_tasks()
    stats = compute_stats(tasks)

    cols = st.columns(5)
    with cols[0]:
        metric_card("Total Tasks", stats["total"], PRIMARY, "All tasks")
    with cols[1]:
        metric_card("Completed", stats["completed"], COLORS["Completed"], "Done")
    with cols[2]:
        metric_card("Pending", stats["pending"], COLORS["Upcoming"], "Still to do")
    with cols[3]:
        metric_card("Overdue", stats["overdue"], COLORS["Overdue"], "Past deadline")
    with cols[4]:
        metric_card("Completion", f"{stats['percent']:.0f}%", "#7C3AED", "Of all tasks")

    st.write("")
    st.progress(stats["percent"] / 100)

    if not tasks:
        st.info("No tasks yet. Open **Add Task** in the sidebar to create your first one.")
        return

    if stats["overdue"]:
        st.warning(
            f"You have {stats['overdue']} overdue task(s). Finish them as soon as possible.",
            icon="⚠️",
        )

    df = pd.DataFrame(tasks)

    # Row 1: completion donut + urgency breakdown
    left, right = st.columns(2)
    with left, st.container(border=True):
        fig = go.Figure(
            go.Pie(
                labels=["Completed", "Pending"],
                values=[stats["completed"], stats["pending"]],
                hole=0.62,
                marker=dict(colors=[COLORS["Completed"], COLORS["Pending"]]),
                sort=False,
            )
        )
        fig.add_annotation(
            text=f"{stats['percent']:.0f}%", showarrow=False, font=dict(size=28)
        )
        st.plotly_chart(style_figure(fig, "Completion Progress"), width="stretch")

    with right, st.container(border=True):
        categories = list(URGENCY_RANK)
        counts = [int((df["urgency"] == c).sum()) for c in categories]
        fig = go.Figure(
            go.Bar(
                x=categories,
                y=counts,
                marker_color=[COLORS[c] for c in categories],
                text=counts,
                textposition="outside",
            )
        )
        fig.update_yaxes(dtick=1, rangemode="tozero")
        st.plotly_chart(style_figure(fig, "Tasks by Urgency"), width="stretch")

    # Row 2: tasks per subject + pending by priority
    left, right = st.columns(2)
    with left, st.container(border=True):
        by_subject = (
            df.assign(state=df["completed"].map({True: "Completed", False: "Pending"}))
            .groupby(["subject", "state"])
            .size()
            .reset_index(name="count")
        )
        fig = px.bar(
            by_subject,
            x="subject",
            y="count",
            color="state",
            color_discrete_map=COLORS,
            labels={"subject": "Subject", "count": "Tasks", "state": "Status"},
        )
        fig.update_yaxes(dtick=1)
        st.plotly_chart(style_figure(fig, "Tasks by Subject"), width="stretch")

    with right, st.container(border=True):
        pending = df[~df["completed"]]
        counts = [int((pending["priority"] == p).sum()) for p in PRIORITIES]
        fig = go.Figure(
            go.Bar(
                x=PRIORITIES,
                y=counts,
                marker_color=[PRIORITY_COLORS[p] for p in PRIORITIES],
                text=counts,
                textposition="outside",
            )
        )
        fig.update_yaxes(dtick=1, rangemode="tozero")
        st.plotly_chart(style_figure(fig, "Pending Tasks by Priority"), width="stretch")

    # Intelligent priority queue
    st.subheader("Priority Queue")
    pending_tasks = [t for t in tasks if not t["completed"]]
    if pending_tasks:
        st.caption("Pending tasks sorted by urgency, then deadline.")
        show_table(pending_tasks)
    else:
        st.success("All tasks are completed. Great work!", icon="🎉")



def render_add_task():
    hero("Add Task", "Plan your next study task")
    show_flash()

    # The counter changes the widget keys, which resets the form after a save.
    n = st.session_state.setdefault("form_n", 0)

    with st.form(f"add_task_form_{n}", border=True):
        title = st.text_input(
            "Task title *",
            max_chars=120,
            key=f"title_{n}",
            placeholder="e.g. Finish calculus assignment",
        )
        col1, col2, col3 = st.columns(3)
        with col1:
            subject = st.text_input(
                "Subject",
                max_chars=60,
                key=f"subject_{n}",
                placeholder="e.g. Mathematics",
            )
        with col2:
            deadline = st.date_input("Deadline", value=date.today(), key=f"deadline_{n}")
        with col3:
            priority = st.selectbox("Priority", PRIORITIES, index=1, key=f"priority_{n}")
        description = st.text_area(
            "Description",
            max_chars=1000,
            key=f"description_{n}",
            placeholder="Optional notes about this task",
        )
        submitted = st.form_submit_button("Add Task", type="primary")

    if not submitted:
        return

    title = title.strip()
    if not title:
        st.error("Task title is required.", icon="🚫")
        return

    task_id = add_task(
        title=title,
        subject=subject.strip() or "General",
        deadline=deadline.isoformat(),
        priority=priority,
        description=description.strip() or None,
    )
    if task_id is None:
        st.error("The task could not be saved. Please try again.", icon="🚫")
        return

    message = f"Task '{title}' was added successfully."
    if deadline < date.today():
        message += " Its deadline has already passed, so it will show as Overdue."
    flash("success", message)
    st.session_state["form_n"] = n + 1
    st.rerun()


def render_manage_tasks():
    hero("Manage Tasks", "Review, complete and delete your tasks")
    show_flash()

    tasks = load_tasks()
    if not tasks:
        st.info("No tasks yet. Open **Add Task** in the sidebar to create your first one.")
        return

    view = st.radio("Show", ["All", "Pending", "Overdue", "Completed"], horizontal=True)
    if view == "Pending":
        visible = [t for t in tasks if not t["completed"]]
    elif view == "Overdue":
        visible = [t for t in tasks if t["urgency"] == "Overdue"]
    elif view == "Completed":
        visible = [t for t in tasks if t["completed"]]
    else:
        visible = tasks

    if not visible:
        st.info(f"No {view.lower()} tasks.")
        return

    show_table(visible, include_description=True)

    st.subheader("Update a Task")
    by_id = {t["id"]: t for t in visible}
    task_id = st.selectbox(
        "Select a task",
        list(by_id),
        format_func=lambda i: (
            f"#{i} · {by_id[i]['title']} ({by_id[i]['subject']}) · {by_id[i]['urgency']}"
        ),
    )
    task = by_id[task_id]

    col_done, col_delete, _ = st.columns([1, 1, 4])
    with col_done:
        if st.button(
            "Mark Completed",
            type="primary",
            disabled=task["completed"],
            key=f"done_{task_id}",
            width="stretch",
        ):
            if update_task_status(task_id):
                flash("success", f"Task '{task['title']}' marked as completed.")
            else:
                flash("error", "The task could not be updated.")
            st.rerun()

    with col_delete:
        with st.popover("Delete", width="stretch"):
            st.write(f"Delete **{task['title']}**? This cannot be undone.")
            if st.button("Confirm delete", key=f"delete_{task_id}"):
                if delete_task(task_id):
                    flash("success", f"Task '{task['title']}' was deleted.")
                else:
                    flash("error", "The task could not be deleted.")
                st.rerun()


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------
def main():
    st.markdown(CSS, unsafe_allow_html=True)

    if not init_db():
        st.error("The database could not be initialized. Check file permissions and restart.")
        st.stop()

    st.sidebar.title("📚 StudySprint")
    page = st.sidebar.radio("Navigation", PAGES, label_visibility="collapsed")
    st.sidebar.caption("Plan smarter. Study better.")

    if page == "Dashboard":
        render_dashboard()
    elif page == "Add Task":
        render_add_task()
    else:
        render_manage_tasks()


main()

