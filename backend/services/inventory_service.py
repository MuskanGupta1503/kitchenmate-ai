
from datetime import date, timedelta
from backend.database.db import get_connection

VALID_CATEGORIES = {
    "Vegetables", "Fruits", "Dairy", "Grains",
    "Pulses", "Spices", "Oils", "Other"
}

VALID_UNITS = {
    "g", "kg", "ml", "l", "piece",
    "packet", "cup", "tbsp", "tsp"
}


def _validate(name, quantity, unit, category, expiry_date):
    name = name.strip()

    if not name:
        raise ValueError("Ingredient name cannot be empty.")
    if quantity <= 0:
        raise ValueError("Quantity must be greater than zero.")
    if unit not in VALID_UNITS:
        raise ValueError(f"Unsupported unit: {unit}")
    if category not in VALID_CATEGORIES:
        raise ValueError(f"Unsupported category: {category}")

    if expiry_date:
        try:
            date.fromisoformat(expiry_date)
        except ValueError:
            raise ValueError("Expiry date must use YYYY-MM-DD.")

    return name


def add_ingredient(name, quantity, unit="g",
                   category="Other", expiry_date=None):
    name = _validate(name, quantity, unit, category, expiry_date)

    try:
        with get_connection() as conn:
            cursor = conn.execute(
                """
                INSERT INTO ingredients
                    (name, quantity, unit, category, expiry_date)
                VALUES (?, ?, ?, ?, ?)
                """,
                (name, quantity, unit, category, expiry_date)
            )
            ingredient_id = cursor.lastrowid

        return get_ingredient(ingredient_id)

    except Exception as exc:
        if "UNIQUE constraint failed" in str(exc):
            raise ValueError(
                f"{name} already exists in your kitchen."
            ) from exc
        raise


def get_all_ingredients(category=None, search=None):
    query = "SELECT * FROM ingredients WHERE 1=1"
    params = []

    if category and category != "All":
        query += " AND category = ?"
        params.append(category)

    if search:
        query += " AND name LIKE ?"
        params.append(f"%{search.strip()}%")

    query += " ORDER BY name COLLATE NOCASE"

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()

    return [dict(row) for row in rows]


def get_ingredient(ingredient_id):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM ingredients WHERE id = ?",
            (ingredient_id,)
        ).fetchone()

    return dict(row) if row else None


def update_ingredient(ingredient_id, name, quantity,
                      unit, category, expiry_date=None):
    name = _validate(name, quantity, unit, category, expiry_date)

    with get_connection() as conn:
        cursor = conn.execute(
            """
            UPDATE ingredients
            SET name=?, quantity=?, unit=?,
                category=?, expiry_date=?
            WHERE id=?
            """,
            (name, quantity, unit, category, expiry_date, ingredient_id)
        )

        if cursor.rowcount == 0:
            raise ValueError("Ingredient not found.")

    return get_ingredient(ingredient_id)


def update_ingredient_quantity(ingredient_id, quantity):
    if quantity < 0:
        raise ValueError("Quantity cannot be negative.")

    with get_connection() as conn:
        cursor = conn.execute(
            "UPDATE ingredients SET quantity=? WHERE id=?",
            (quantity, ingredient_id)
        )

        if cursor.rowcount == 0:
            raise ValueError("Ingredient not found.")

    return get_ingredient(ingredient_id)


def delete_ingredient(ingredient_id):
    with get_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM ingredients WHERE id=?",
            (ingredient_id,)
        )

    return cursor.rowcount > 0


def get_expiring_ingredients(days=7):
    cutoff = date.today() + timedelta(days=days)

    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT * FROM ingredients
            WHERE expiry_date IS NOT NULL
              AND expiry_date <= ?
            ORDER BY expiry_date
            """,
            (cutoff.isoformat(),)
        ).fetchall()

    return [dict(row) for row in rows]


LOW_STOCK_THRESHOLDS = {
    "g": 100,
    "kg": 0.25,
    "ml": 100,
    "l": 0.25,
    "piece": 1,
    "packet": 1,
    "cup": 0.25,
    "tbsp": 1,
    "tsp": 1,
}


def get_low_stock_ingredients(thresholds=None):
    """
    Return ingredients at or below their unit-specific low-stock threshold.

    Optional thresholds argument allows callers to override defaults.
    Example: {"kg": 0.5, "g": 150}
    """
    active_thresholds = dict(LOW_STOCK_THRESHOLDS)

    if thresholds:
        active_thresholds.update(thresholds)

    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM ingredients ORDER BY name COLLATE NOCASE"
        ).fetchall()

    results = []

    for row in rows:
        item = dict(row)
        unit = item["unit"]

        # Do not guess thresholds for unsupported units.
        if unit not in active_thresholds:
            continue

        threshold = active_thresholds[unit]

        if item["quantity"] <= threshold:
            item["low_stock_threshold"] = threshold
            item["threshold_unit"] = unit
            item["low_stock_reason"] = (
                f"{item['quantity']} {unit} remaining; "
                f"low-stock threshold is {threshold} {unit}."
            )
            results.append(item)

    return results


def get_inventory_summary():
    with get_connection() as conn:
        total = conn.execute(
            "SELECT COUNT(*) FROM ingredients"
        ).fetchone()[0]

        categories = conn.execute(
            """
            SELECT category, COUNT(*) AS count
            FROM ingredients
            GROUP BY category
            ORDER BY category
            """
        ).fetchall()

    return {
        "total_ingredients": total,
        "categories": [dict(row) for row in categories]
    }
