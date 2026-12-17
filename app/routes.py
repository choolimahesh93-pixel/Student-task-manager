import logging
from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for

from app.database import (
    check_db_health,
    create_task,
    delete_task,
    list_tasks,
    toggle_task,
)

logger = logging.getLogger(__name__)

main_bp = Blueprint("main", __name__)

MAX_TITLE_LENGTH = 200


def _dashboard_context() -> dict:
    """Build template context with task list and summary counts."""
    tasks = list_tasks()
    total_count = len(tasks)
    completed_count = sum(1 for task in tasks if task["completed"])
    pending_count = total_count - completed_count
    return {
        "tasks": tasks,
        "total_count": total_count,
        "completed_count": completed_count,
        "pending_count": pending_count,
    }


@main_bp.get("/")
def index():
    """Render the Student Task Manager dashboard."""
    return render_template("index.html", **_dashboard_context())


@main_bp.post("/tasks")
def add_task():
    """Validate and create a new task."""
    raw_title = request.form.get("title", "")
    title = raw_title.strip()

    if not title:
        logger.warning("Rejected empty task submission")
        return (
            render_template(
                "index.html",
                error_message="Task title cannot be empty. Please enter a task.",
                **_dashboard_context(),
            ),
            400,
        )

    if len(title) > MAX_TITLE_LENGTH:
        logger.warning("Rejected task submission exceeding %d characters", MAX_TITLE_LENGTH)
        return (
            render_template(
                "index.html",
                error_message=f"Task title must be {MAX_TITLE_LENGTH} characters or fewer.",
                **_dashboard_context(),
            ),
            400,
        )

    task_id = create_task(title)
    logger.info("Created task id=%s title=%r", task_id, title)
    flash("Task added successfully.", "success")
    return redirect(url_for("main.index"))


@main_bp.post("/tasks/<int:task_id>/toggle")
def toggle_task_route(task_id: int):
    """Toggle a task between pending and completed."""
    new_state = toggle_task(task_id)
    if new_state is None:
        logger.warning("Toggle requested for missing task id=%s", task_id)
        return (
            render_template(
                "index.html",
                error_message=f"Task #{task_id} was not found.",
                **_dashboard_context(),
            ),
            404,
        )

    status_label = "completed" if new_state else "pending"
    logger.info("Toggled task id=%s to %s", task_id, status_label)
    flash(f"Task marked as {status_label}.", "success")
    return redirect(url_for("main.index"))


@main_bp.post("/tasks/<int:task_id>/delete")
def delete_task_route(task_id: int):
    """Delete a task by ID."""
    deleted = delete_task(task_id)
    if not deleted:
        logger.warning("Delete requested for missing task id=%s", task_id)
        return (
            render_template(
                "index.html",
                error_message=f"Task #{task_id} was not found.",
                **_dashboard_context(),
            ),
            404,
        )

    logger.info("Deleted task id=%s", task_id)
    flash("Task deleted.", "success")
    return redirect(url_for("main.index"))


@main_bp.get("/health")
def health():
    """Return service health status as JSON."""
    try:
        check_db_health()
        return jsonify({"status": "healthy", "database": "connected"}), 200
    except Exception:
        logger.exception("Health check failed")
        return jsonify({"status": "unhealthy", "database": "error"}), 503
