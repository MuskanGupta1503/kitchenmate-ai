
from datetime import timedelta
from backend.database.db import get_connection

DEFAULT_GOALS = {
    "calories": 2000,
    "protein": 50,
    "fiber": 25,
}


def get_nutrition_goals():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT key, value
            FROM user_preferences
            WHERE key IN (
                'nutrition_goal_calories',
                'nutrition_goal_protein',
                'nutrition_goal_fiber'
            )
        """).fetchall()

    goals = DEFAULT_GOALS.copy()

    mapping = {
        "nutrition_goal_calories": "calories",
        "nutrition_goal_protein": "protein",
        "nutrition_goal_fiber": "fiber",
    }

    for row in rows:
        try:
            goals[mapping[row["key"]]] = float(row["value"])
        except (ValueError, KeyError):
            pass

    return goals


def save_nutrition_goals(calories, protein, fiber):
    values = {
        "nutrition_goal_calories": calories,
        "nutrition_goal_protein": protein,
        "nutrition_goal_fiber": fiber,
    }

    with get_connection() as conn:
        for key, value in values.items():
            conn.execute("""
                INSERT INTO user_preferences (key, value)
                VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET
                    value = excluded.value
            """, (key, str(value)))

    return True


def get_weekly_nutrition(start_date):
    end_date = start_date + timedelta(days=6)

    with get_connection() as conn:
        rows = conn.execute("""
            SELECT
                mpi.meal_date,
                mpi.meal_type,
                mpi.servings,
                r.name AS recipe_name,
                rn.total_calories,
                rn.total_protein_g,
                rn.total_carbs_g,
                rn.total_fat_g,
                rn.total_fiber_g,
                rn.servings AS nutrition_servings

            FROM meal_plan_items mpi
            JOIN recipes r ON r.id = mpi.recipe_id

            LEFT JOIN recipe_nutrition rn
                ON rn.recipe_id = r.id

            WHERE mpi.meal_date BETWEEN ? AND ?
              AND mpi.meal_plan_id = (
                  SELECT id
                  FROM meal_plans
                  WHERE status = 'active'
                    AND start_date <= mpi.meal_date
                    AND end_date >= mpi.meal_date
                  ORDER BY id DESC
                  LIMIT 1
              )

            ORDER BY mpi.meal_date
        """, (start_date.isoformat(), end_date.isoformat())).fetchall()

    metrics = [
        "calories", "protein", "carbs", "fat", "fiber"
    ]

    days = {}

    for offset in range(7):
        current = start_date + timedelta(days=offset)
        days[current.isoformat()] = {
            "date": current,
            "meals": 0,
            "missing": 0,
            **{metric: 0.0 for metric in metrics}
        }

    for row in rows:
        day = days[row["meal_date"]]
        day["meals"] += 1

        if (
            row["total_calories"] is None
            or not row["nutrition_servings"]
        ):
            day["missing"] += 1
            continue

        factor = (
            float(row["servings"] or 1)
            / float(row["nutrition_servings"])
        )

        day["calories"] += row["total_calories"] * factor
        day["protein"] += row["total_protein_g"] * factor
        day["carbs"] += row["total_carbs_g"] * factor
        day["fat"] += row["total_fat_g"] * factor
        day["fiber"] += row["total_fiber_g"] * factor

    daily = list(days.values())

    totals = {
        metric: sum(day[metric] for day in daily)
        for metric in metrics
    }

    planned_days = sum(1 for day in daily if day["meals"] > 0)

    averages = {
        metric: (
            totals[metric] / planned_days if planned_days else 0
        )
        for metric in metrics
    }

    return {
        "start_date": start_date,
        "end_date": end_date,
        "days": daily,
        "totals": totals,
        "averages": averages,
        "planned_days": planned_days,
        "missing": sum(day["missing"] for day in daily),
    }
