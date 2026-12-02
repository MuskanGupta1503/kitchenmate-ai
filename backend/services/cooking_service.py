import json
from datetime import datetime

from backend.database.db import get_connection
from backend.services.recipe_service import get_recipe


VALID_SESSION_STATUSES = {
    "planned", "in_progress", "paused", "completed"
}

VALID_TASK_STATUSES = {
    "pending", "in_progress", "completed", "skipped"
}


def create_cooking_session(recipe_id):
    recipe = get_recipe(recipe_id)

    if not recipe:
        raise ValueError("Recipe not found.")

    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO cooking_sessions (recipe_id, status, current_step)
            VALUES (?, 'planned', 0)
            """,
            (recipe_id,)
        )
        session_id = cursor.lastrowid

    return get_cooking_session(session_id)


def get_cooking_session(session_id):
    with get_connection() as conn:
        session = conn.execute(
            "SELECT * FROM cooking_sessions WHERE id = ?",
            (session_id,)
        ).fetchone()

        if not session:
            return None

        tasks = conn.execute(
            """
            SELECT * FROM cooking_tasks
            WHERE session_id = ?
            ORDER BY id
            """,
            (session_id,)
        ).fetchall()

    return {
        "session": dict(session),
        "tasks": [
            {
                **dict(task),
                "depends_on": (
                    json.loads(task["depends_on"])
                    if task["depends_on"] else []
                )
            }
            for task in tasks
        ]
    }




def get_task_elapsed_seconds(task, now=None):
    """Calculate accumulated elapsed time, including the active interval."""

    now = now or datetime.now()
    elapsed = int(task.get("elapsed_seconds") or 0)

    if task.get("started_at"):
        started = datetime.fromisoformat(task["started_at"])
        elapsed += max(0, int((now - started).total_seconds()))

    return elapsed


def get_task_remaining_seconds(task):
    """Estimate remaining time using actual elapsed time."""

    estimate = int(task.get("duration_minutes") or 0) * 60
    elapsed = get_task_elapsed_seconds(task)

    return max(0, estimate - elapsed)


def add_cooking_task(
    session_id,
    task_name,
    duration_minutes,
    depends_on=None
):
    if not task_name or not task_name.strip():
        raise ValueError("Task name cannot be empty.")

    if duration_minutes < 0:
        raise ValueError("Duration cannot be negative.")

    dependencies = depends_on or []

    with get_connection() as conn:
        session = conn.execute(
            "SELECT id FROM cooking_sessions WHERE id = ?",
            (session_id,)
        ).fetchone()

        if not session:
            raise ValueError("Cooking session not found.")

        cursor = conn.execute(
            """
            INSERT INTO cooking_tasks (
                session_id, task_name, duration_minutes,
                status, depends_on
            )
            VALUES (?, ?, ?, 'pending', ?)
            """,
            (
                session_id,
                task_name.strip(),
                duration_minutes,
                json.dumps(dependencies)
            )
        )

        return cursor.lastrowid


def update_session_status(session_id, status):
    """Update session status and correctly pause/resume active task timers."""

    if status not in VALID_SESSION_STATUSES:
        raise ValueError("Invalid session status.")

    now = datetime.now()
    now_string = now.isoformat(timespec="seconds")

    with get_connection() as conn:
        session = conn.execute(
            "SELECT id FROM cooking_sessions WHERE id = ?",
            (session_id,)
        ).fetchone()

        if not session:
            raise ValueError("Cooking session not found.")

        if status == "paused":
            active_tasks = conn.execute(
                """
                SELECT id, started_at, elapsed_seconds
                FROM cooking_tasks
                WHERE session_id = ? AND status = 'in_progress'
                """,
                (session_id,)
            ).fetchall()

            for task in active_tasks:
                elapsed = int(task["elapsed_seconds"] or 0)

                if task["started_at"]:
                    started = datetime.fromisoformat(task["started_at"])
                    elapsed += max(
                        0, int((now - started).total_seconds())
                    )

                conn.execute(
                    """
                    UPDATE cooking_tasks
                    SET elapsed_seconds = ?,
                        started_at = NULL,
                        paused_at = ?
                    WHERE id = ?
                    """,
                    (elapsed, now_string, task["id"])
                )

            conn.execute(
                "UPDATE cooking_sessions SET status = ? WHERE id = ?",
                (status, session_id)
            )

        elif status == "in_progress":
            conn.execute(
                """
                UPDATE cooking_tasks
                SET started_at = ?, paused_at = NULL
                WHERE session_id = ?
                AND status = 'in_progress'
                AND started_at IS NULL
                """,
                (now_string, session_id)
            )

            conn.execute(
                """
                UPDATE cooking_sessions
                SET status = ?, started_at = COALESCE(started_at, ?)
                WHERE id = ?
                """,
                (status, now_string, session_id)
            )

        elif status == "completed":
            conn.execute(
                """
                UPDATE cooking_sessions
                SET status = ?, completed_at = ?
                WHERE id = ?
                """,
                (status, now_string, session_id)
            )

        else:
            conn.execute(
                "UPDATE cooking_sessions SET status = ? WHERE id = ?",
                (status, session_id)
            )

    return True


def update_cooking_task_status(task_id, status):
    if status not in VALID_TASK_STATUSES:
        raise ValueError("Invalid task status.")

    with get_connection() as conn:
        cursor = conn.execute(
            """
            UPDATE cooking_tasks
            SET status = ?
            WHERE id = ?
            """,
            (status, task_id)
        )

        if cursor.rowcount == 0:
            raise ValueError("Cooking task not found.")

    return True


def delete_cooking_session(session_id):
    with get_connection() as conn:
        conn.execute(
            "DELETE FROM cooking_tasks WHERE session_id = ?",
            (session_id,)
        )

        cursor = conn.execute(
            "DELETE FROM cooking_sessions WHERE id = ?",
            (session_id,)
        )

        if cursor.rowcount == 0:
            raise ValueError("Cooking session not found.")

    return True



def create_session_from_recipe(recipe_id):
    """Create a cooking session and persist generated tasks."""

    from backend.services.task_generator import (
        generate_cooking_tasks,
        validate_task_dependencies
    )

    recipe = get_recipe(recipe_id)

    if not recipe:
        raise ValueError("Recipe not found.")

    tasks = generate_cooking_tasks(recipe)
    validate_task_dependencies(tasks)

    session = create_cooking_session(recipe_id)
    session_id = session["session"]["id"]

    task_id_map = {}

    try:
        for index, task in enumerate(tasks):
            actual_dependencies = [
                task_id_map[dependency]
                for dependency in task["depends_on"]
            ]

            task_id = add_cooking_task(
                session_id=session_id,
                task_name=task["task_name"],
                duration_minutes=task["duration_minutes"],
                depends_on=actual_dependencies
            )

            task_id_map[index] = task_id

        return get_cooking_session(session_id)

    except Exception:
        delete_cooking_session(session_id)
        raise



def get_scheduler_state(session_id):
    """Return ready tasks, execution groups and critical-path time."""

    session_data = get_cooking_session(session_id)

    if not session_data:
        raise ValueError("Cooking session not found.")

    tasks = session_data["tasks"]
    task_by_id = {task["id"]: task for task in tasks}

    completed = {
        task["id"]
        for task in tasks
        if task["status"] in ("completed", "skipped")
    }

    unfinished_ids = {
        task["id"]
        for task in tasks
        if task["status"] not in ("completed", "skipped")
    }

    ready = [
        task for task in tasks
        if task["status"] == "pending"
        and set(task["depends_on"]).issubset(completed)
    ]

    # Build parallel execution groups.
    remaining = set(unfinished_ids)
    finished = set(completed)
    execution_groups = []

    while remaining:
        group = sorted(
            task_id for task_id in remaining
            if set(task_by_id[task_id]["depends_on"]).issubset(finished)
        )

        if not group:
            raise ValueError(
                "Invalid dependencies or circular task dependency."
            )

        execution_groups.append(group)
        finished.update(group)
        remaining.difference_update(group)

    # Calculate the longest remaining dependency path.
    memo = {}

    def remaining_duration(task_id):
        if task_id in memo:
            return memo[task_id]

        task = task_by_id[task_id]

        dependency_time = max(
            (
                remaining_duration(dep)
                for dep in task["depends_on"]
                if dep in unfinished_ids
            ),
            default=0
        )

        if task["status"] == "in_progress":
            import math
            task_remaining = math.ceil(
                get_task_remaining_seconds(task) / 60
            )
        else:
            task_remaining = int(task["duration_minutes"] or 0)

        memo[task_id] = task_remaining + dependency_time

        return memo[task_id]

    estimated_remaining = max(
        (
            remaining_duration(task_id)
            for task_id in unfinished_ids
        ),
        default=0
    )

    return {
        "session_id": session_id,
        "ready_tasks": ready,
        "execution_groups": execution_groups,
        "estimated_remaining_minutes": estimated_remaining,
        "completed_count": len(completed),
        "total_tasks": len(tasks),
        "progress_percentage": (
            round(len(completed) / len(tasks) * 100)
            if tasks else 0
        )
    }


def start_cooking_task(task_id):
    """Start a pending task only when its dependencies are complete."""

    with get_connection() as conn:
        task = conn.execute(
            """
            SELECT * FROM cooking_tasks WHERE id = ?
            """,
            (task_id,)
        ).fetchone()

        if not task:
            raise ValueError("Cooking task not found.")

        if task["status"] != "pending":
            raise ValueError("Only pending tasks can be started.")

        dependencies = (
            json.loads(task["depends_on"])
            if task["depends_on"] else []
        )

        for dependency_id in dependencies:
            dependency = conn.execute(
                """
                SELECT status FROM cooking_tasks
                WHERE id = ? AND session_id = ?
                """,
                (dependency_id, task["session_id"])
            ).fetchone()

            if not dependency or dependency["status"] != "completed":
                raise ValueError(
                    "Complete all prerequisite tasks first."
                )

        conn.execute(
            """
            UPDATE cooking_tasks
            SET status = 'in_progress',
                started_at = ?,
                completed_at = NULL,
                paused_at = NULL,
                elapsed_seconds = 0
            WHERE id = ?
            """,
            (
                datetime.now().isoformat(timespec="seconds"),
                task_id
            )
        )

        conn.execute(
            """
            UPDATE cooking_sessions
            SET status = 'in_progress',
                started_at = COALESCE(started_at, ?)
            WHERE id = ?
            """,
            (
                datetime.now().isoformat(timespec="seconds"),
                task["session_id"]
            )
        )

    return True


def complete_cooking_task(task_id):
    """Complete a task that has been started."""

    with get_connection() as conn:
        task = conn.execute(
            """
            SELECT * FROM cooking_tasks WHERE id = ?
            """,
            (task_id,)
        ).fetchone()

        if not task:
            raise ValueError("Cooking task not found.")

        if task["status"] != "in_progress":
            raise ValueError("Only in-progress tasks can be completed.")

        now = datetime.now()
        elapsed = int(task["elapsed_seconds"] or 0)

        if task["started_at"]:
            started = datetime.fromisoformat(task["started_at"])
            elapsed += max(0, int((now - started).total_seconds()))

        conn.execute(
            """
            UPDATE cooking_tasks
            SET status = 'completed',
                elapsed_seconds = ?,
                completed_at = ?,
                started_at = NULL,
                paused_at = NULL
            WHERE id = ?
            """,
            (
                elapsed,
                now.isoformat(timespec="seconds"),
                task_id
            )
        )

        remaining = conn.execute(
            """
            SELECT COUNT(*) AS count
            FROM cooking_tasks
            WHERE session_id = ?
            AND status NOT IN ('completed', 'skipped')
            """,
            (task["session_id"],)
        ).fetchone()["count"]

        if remaining == 0:
            conn.execute(
                """
                UPDATE cooking_sessions
                SET status = 'completed', completed_at = ?
                WHERE id = ?
                """,
                (
                    datetime.now().isoformat(timespec="seconds"),
                    task["session_id"]
                )
            )

    return True


def extend_task_estimate(task_id, additional_minutes):
    """Extend the estimated duration of an active cooking task."""

    if not isinstance(additional_minutes, int) or additional_minutes <= 0:
        raise ValueError("Additional time must be a positive integer.")

    with get_connection() as conn:
        task = conn.execute(
            "SELECT status FROM cooking_tasks WHERE id = ?",
            (task_id,)
        ).fetchone()

        if not task:
            raise ValueError("Cooking task not found.")

        if task["status"] != "in_progress":
            raise ValueError("Only active tasks can be extended.")

        conn.execute(
            """
            UPDATE cooking_tasks
            SET duration_minutes = duration_minutes + ?
            WHERE id = ?
            """,
            (additional_minutes, task_id)
        )

    return True

