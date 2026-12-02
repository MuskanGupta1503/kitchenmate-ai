
from datetime import date, timedelta
import random

from backend.database.db import get_connection
from backend.services.recipe_service import (
    get_recipe,
    get_recipe_matches,
)


MEAL_TYPES = ["breakfast", "lunch", "dinner"]


def get_recipes_for_meal_type(meal_type):
    """Return recipes assigned to a particular meal category."""

    if meal_type not in MEAL_TYPES:
        raise ValueError(f"Unsupported meal type: {meal_type}")

    with get_connection() as conn:
        rows = conn.execute("""
            SELECT r.id
            FROM recipes r
            JOIN recipe_meal_types rmt
                ON r.id = rmt.recipe_id
            WHERE rmt.meal_type = ?
            ORDER BY r.name
        """, (meal_type,)).fetchall()

    return [get_recipe(row["id"]) for row in rows]


def generate_weekly_plan(start_date=None, servings=2):
    """Optimize a weekly plan with shopping and variety constraints."""

    if servings < 1:
        raise ValueError("Servings must be at least 1.")

    if start_date is None:
        start_date = date.today()
    elif isinstance(start_date, str):
        start_date = date.fromisoformat(start_date)

    rng = random.Random(42)
    MAX_WEEKLY_USES = 3

    with get_connection() as conn:
        inventory_rows = conn.execute("""
            SELECT name, quantity, unit
            FROM ingredients
        """).fetchall()

    inventory = {}

    for item in inventory_rows:
        quantity, dimension, _ = _to_base(
            item["quantity"], item["unit"]
        )
        key = (item["name"].strip().lower(), dimension)
        inventory[key] = inventory.get(key, 0) + quantity

    candidates = {}

    for meal_type in MEAL_TYPES:
        recipes = get_recipes_for_meal_type(meal_type)
        if not recipes:
            raise ValueError(f"No recipes found for {meal_type}.")
        candidates[meal_type] = recipes

    recipe_data = {}

    for recipes in candidates.values():
        for recipe in recipes:
            base_servings = recipe.get("servings") or 2
            scale = servings / base_servings
            requirements = []

            for ingredient in recipe.get("ingredients", []):
                quantity, dimension, _ = _to_base(
                    ingredient["quantity"] * scale,
                    ingredient["unit"]
                )
                key = (
                    ingredient["ingredient_name"].strip().lower(),
                    dimension
                )
                requirements.append((key, quantity))

            recipe_data[recipe["id"]] = {
                "recipe": recipe,
                "requirements": requirements,
                "total_time": (
                    (recipe.get("prep_time") or 0)
                    + (recipe.get("cook_time") or 0)
                ),
            }

    slots = []

    for day_number in range(7):
        meal_date = start_date + timedelta(days=day_number)
        for meal_type in MEAL_TYPES:
            slots.append({
                "meal_date": meal_date,
                "meal_type": meal_type,
                "candidates": candidates[meal_type],
            })

    def evaluate(plan):
        required = {}
        usage = {}
        total_time = 0

        for recipe_id in plan:
            data = recipe_data[recipe_id]
            usage[recipe_id] = usage.get(recipe_id, 0) + 1
            total_time += data["total_time"]

            for key, quantity in data["requirements"]:
                required[key] = required.get(key, 0) + quantity

        missing_count = 0
        shortage_ratio_sum = 0

        for key, quantity in required.items():
            shortage = max(
                0, quantity - inventory.get(key, 0)
            )
            if shortage > 0:
                missing_count += 1
                shortage_ratio_sum += shortage / quantity

        repetitions = sum(max(0, count - 1) for count in usage.values())
        unique_recipes = len(usage)

        # Strongly discourage excessive repetition.
        excess_repetition = sum(
            max(0, count - MAX_WEEKLY_USES) ** 2
            for count in usage.values()
        )

        return (
            missing_count * 30
            + shortage_ratio_sum * 10
            + repetitions * 3
            + excess_repetition * 1000
            + total_time * 0.03
            - unique_recipes * 12
        )

    def create_random_plan():
        plan = []
        usage = {}

        for day_number in range(7):
            used_today = set()

            for meal_type in MEAL_TYPES:
                available = [
                    recipe["id"]
                    for recipe in candidates[meal_type]
                    if recipe["id"] not in used_today
                    and usage.get(recipe["id"], 0) < MAX_WEEKLY_USES
                ]

                if not available:
                    raise ValueError(
                        "Could not create a plan within the repetition limit."
                    )

                selected = rng.choice(available)
                plan.append(selected)
                used_today.add(selected)
                usage[selected] = usage.get(selected, 0) + 1

        return plan

    best_plan = None
    best_score = float("inf")

    RESTARTS = 20
    ITERATIONS_PER_RESTART = 400

    for _ in range(RESTARTS):
        current_plan = create_random_plan()
        current_score = evaluate(current_plan)

        for _ in range(ITERATIONS_PER_RESTART):
            index = rng.randrange(len(slots))
            day_start = (index // 3) * 3

            used_today = {
                current_plan[i]
                for i in range(day_start, day_start + 3)
                if i != index
            }

            current_usage = {}
            for i, recipe_id in enumerate(current_plan):
                if i != index:
                    current_usage[recipe_id] = (
                        current_usage.get(recipe_id, 0) + 1
                    )

            alternatives = [
                recipe["id"]
                for recipe in slots[index]["candidates"]
                if recipe["id"] not in used_today
                and current_usage.get(recipe["id"], 0) < MAX_WEEKLY_USES
                and recipe["id"] != current_plan[index]
            ]

            if not alternatives:
                continue

            candidate_plan = current_plan.copy()
            candidate_plan[index] = rng.choice(alternatives)
            candidate_score = evaluate(candidate_plan)

            if candidate_score < current_score:
                current_plan = candidate_plan
                current_score = candidate_score

        if current_score < best_score:
            best_plan = current_plan
            best_score = current_score

    result = []

    for index, recipe_id in enumerate(best_plan):
        slot = slots[index]
        data = recipe_data[recipe_id]
        recipe = data["recipe"]

        total_required = sum(q for _, q in data["requirements"])
        total_available = sum(
            min(inventory.get(key, 0), quantity)
            for key, quantity in data["requirements"]
        )

        coverage = (
            round(total_available / total_required * 100)
            if total_required else 100
        )

        result.append({
            "meal_date": slot["meal_date"].isoformat(),
            "day": slot["meal_date"].strftime("%A"),
            "meal_type": slot["meal_type"],
            "recipe_id": recipe_id,
            "recipe_name": recipe["name"],
            "servings": servings,
            "total_time": data["total_time"],
            "match_percentage": coverage,
            "can_cook_now": coverage == 100,
        })

    return result
def save_meal_plan(start_date, plan_items):
    """Persist a generated weekly plan."""

    if isinstance(start_date, date):
        start_date = start_date.isoformat()

    if not plan_items:
        raise ValueError("Cannot save an empty meal plan.")

    end_date = (
        date.fromisoformat(start_date) + timedelta(days=6)
    ).isoformat()

    with get_connection() as conn:

        cursor = conn.execute("""
            INSERT INTO meal_plans (
                start_date,
                end_date,
                status
            )
            VALUES (?, ?, 'active')
        """, (start_date, end_date))

        plan_id = cursor.lastrowid

        for item in plan_items:
            conn.execute("""
                INSERT INTO meal_plan_items (
                    meal_plan_id,
                    meal_date,
                    meal_type,
                    recipe_id,
                    servings
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                plan_id,
                item["meal_date"],
                item["meal_type"],
                item["recipe_id"],
                item["servings"],
            ))

    return plan_id


def get_meal_plan(plan_id):
    """Retrieve a saved plan with recipe names."""

    with get_connection() as conn:
        plan = conn.execute("""
            SELECT *
            FROM meal_plans
            WHERE id = ?
        """, (plan_id,)).fetchone()

        if not plan:
            return None

        rows = conn.execute("""
            SELECT
                mpi.id,
                mpi.meal_date,
                mpi.meal_type,
                mpi.recipe_id,
                mpi.servings,
                r.name AS recipe_name
            FROM meal_plan_items mpi
            LEFT JOIN recipes r
                ON r.id = mpi.recipe_id
            WHERE mpi.meal_plan_id = ?
            ORDER BY mpi.meal_date,
                CASE mpi.meal_type
                    WHEN 'breakfast' THEN 1
                    WHEN 'lunch' THEN 2
                    WHEN 'dinner' THEN 3
                    ELSE 4
                END
        """, (plan_id,)).fetchall()

    return {
        "plan": dict(plan),
        "items": [dict(row) for row in rows],
    }


def _to_base(quantity, unit):
    """Normalize compatible quantities for aggregation."""

    unit = unit.strip().lower()

    conversions = {
        "kg": ("weight", 1000, "g"),
        "g": ("weight", 1, "g"),
        "l": ("volume", 1000, "ml"),
        "ml": ("volume", 1, "ml"),
        "tbsp": ("spoon", 3, "tsp"),
        "tsp": ("spoon", 1, "tsp"),
        "piece": ("count", 1, "piece"),
        "pieces": ("count", 1, "piece"),
    }

    if unit in conversions:
        dimension, factor, base_unit = conversions[unit]
        return quantity * factor, dimension, base_unit

    # Keep incompatible units separate.
    return quantity, f"unit:{unit}", unit


def generate_shopping_list(plan_id):
    """
    Aggregate ingredient requirements across the entire plan,
    then subtract existing inventory once.
    """

    saved_plan = get_meal_plan(plan_id)

    if not saved_plan:
        raise ValueError("Meal plan not found.")

    requirements = {}

    for item in saved_plan["items"]:

        recipe = get_recipe(item["recipe_id"])

        if not recipe:
            continue

        base_servings = recipe.get("servings") or 2
        scale = item["servings"] / base_servings

        for ingredient in recipe["ingredients"]:

            name = ingredient["ingredient_name"].strip()
            quantity = ingredient["quantity"] * scale
            unit = ingredient["unit"]

            base_quantity, dimension, base_unit = _to_base(
                quantity, unit
            )

            key = (name.lower(), dimension)

            if key not in requirements:
                requirements[key] = {
                    "ingredient_name": name,
                    "required_quantity": 0,
                    "unit": base_unit,
                    "dimension": dimension,
                }

            requirements[key]["required_quantity"] += base_quantity

    with get_connection() as conn:
        inventory = conn.execute("""
            SELECT name, quantity, unit
            FROM ingredients
        """).fetchall()

    inventory_map = {}

    for item in inventory:
        quantity, dimension, base_unit = _to_base(
            item["quantity"], item["unit"]
        )

        key = (item["name"].strip().lower(), dimension)

        inventory_map[key] = (
            inventory_map.get(key, 0) + quantity
        )

    shopping_list = []

    for key, requirement in requirements.items():

        required = requirement["required_quantity"]
        available = inventory_map.get(key, 0)

        to_buy = max(0, required - available)

        shopping_list.append({
            "ingredient_name": requirement["ingredient_name"],
            "required_quantity": round(required, 2),
            "available_quantity": round(available, 2),
            "to_buy": round(to_buy, 2),
            "unit": requirement["unit"],
            "needed": to_buy > 0,
        })

    return sorted(
        shopping_list,
        key=lambda item: (
            not item["needed"],
            item["ingredient_name"].lower()
        )
    )


def get_latest_meal_plan_id():
    """Return the most recently saved meal plan ID."""
    from backend.database.db import get_connection

    with get_connection() as conn:
        row = conn.execute("""
            SELECT id
            FROM meal_plans
            ORDER BY created_at DESC, id DESC
            LIMIT 1
        """).fetchone()

    return row["id"] if row else None


def get_shopping_checks(plan_id):
    """Retrieve persistent shopping checklist selections."""
    from backend.database.db import get_connection

    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS shopping_list_checks (
                plan_id INTEGER NOT NULL,
                ingredient_key TEXT NOT NULL,
                purchased INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (plan_id, ingredient_key),
                FOREIGN KEY(plan_id) REFERENCES meal_plans(id)
                    ON DELETE CASCADE
            )
        """)

        rows = conn.execute("""
            SELECT ingredient_key, purchased
            FROM shopping_list_checks
            WHERE plan_id = ?
        """, (plan_id,)).fetchall()

    return {
        row["ingredient_key"]: bool(row["purchased"])
        for row in rows
    }


def set_shopping_check(plan_id, ingredient_key, purchased):
    """Persist a shopping checklist selection."""
    from backend.database.db import get_connection

    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS shopping_list_checks (
                plan_id INTEGER NOT NULL,
                ingredient_key TEXT NOT NULL,
                purchased INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (plan_id, ingredient_key),
                FOREIGN KEY(plan_id) REFERENCES meal_plans(id)
                    ON DELETE CASCADE
            )
        """)

        conn.execute("""
            INSERT INTO shopping_list_checks (
                plan_id, ingredient_key, purchased
            )
            VALUES (?, ?, ?)
            ON CONFLICT(plan_id, ingredient_key)
            DO UPDATE SET purchased = excluded.purchased
        """, (
            plan_id,
            ingredient_key,
            int(purchased)
        ))
