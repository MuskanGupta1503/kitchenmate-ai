
from backend.database.db import get_connection


def add_recipe(
    name,
    description,
    cuisine,
    prep_time,
    cook_time,
    servings,
    instructions,
    ingredients
):
    """
    ingredients format:
    [
        {"name": "Paneer", "quantity": 200, "unit": "g"},
        {"name": "Onion", "quantity": 1, "unit": "piece"}
    ]
    """

    if not name or not ingredients:
        raise ValueError("Recipe name and ingredients are required")

    with get_connection() as conn:
        cursor = conn.execute("""
            INSERT INTO recipes
            (name, description, cuisine, prep_time, cook_time,
             servings, instructions)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            name, description, cuisine, prep_time,
            cook_time, servings, instructions
        ))

        recipe_id = cursor.lastrowid

        for ingredient in ingredients:
            conn.execute("""
                INSERT INTO recipe_ingredients
                (recipe_id, ingredient_name, quantity, unit)
                VALUES (?, ?, ?, ?)
            """, (
                recipe_id,
                ingredient["name"].strip(),
                ingredient["quantity"],
                ingredient["unit"]
            ))

    return recipe_id


def get_all_recipes():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM recipes ORDER BY name
        """).fetchall()

    return [dict(row) for row in rows]


def get_recipe(recipe_id):
    with get_connection() as conn:
        recipe = conn.execute("""
            SELECT * FROM recipes WHERE id = ?
        """, (recipe_id,)).fetchone()

        if not recipe:
            return None

        ingredients = conn.execute("""
            SELECT ingredient_name, quantity, unit
            FROM recipe_ingredients
            WHERE recipe_id = ?
        """, (recipe_id,)).fetchall()

    result = dict(recipe)
    result["ingredients"] = [dict(i) for i in ingredients]

    return result



def _convert_to_base(quantity, unit):
    """Convert compatible units to a common base unit."""

    unit = unit.strip().lower()

    conversions = {
        "kg": ("weight", 1000),
        "g": ("weight", 1),
        "l": ("volume", 1000),
        "ml": ("volume", 1),
        "tbsp": ("spoon", 3),
        "tsp": ("spoon", 1),
        "piece": ("count", 1),
        "pieces": ("count", 1),
        "packet": ("packet", 1),
        "cup": ("cup", 1)
    }

    if unit not in conversions:
        return None, None

    dimension, factor = conversions[unit]
    return quantity * factor, dimension


def _has_enough_stock(stock, required):
    available_value, available_dimension = _convert_to_base(
        stock["quantity"], stock["unit"]
    )
    required_value, required_dimension = _convert_to_base(
        required["quantity"], required["unit"]
    )

    if available_dimension != required_dimension:
        return False, None

    return (
        available_value >= required_value,
        available_value
    )


def get_recipe_matches():
    """Match recipes against inventory with unit normalization."""

    recipes = get_all_recipes()

    with get_connection() as conn:
        inventory = conn.execute("""
            SELECT name, quantity, unit
            FROM ingredients
        """).fetchall()

    inventory_map = {
        item["name"].strip().lower(): dict(item)
        for item in inventory
    }

    results = []

    for recipe in recipes:
        details = get_recipe(recipe["id"])
        available = []
        missing = []

        for ingredient in details["ingredients"]:
            key = ingredient["ingredient_name"].strip().lower()
            stock = inventory_map.get(key)

            is_available = False

            if stock:
                is_available, stock_base = _has_enough_stock(
                    stock, ingredient
                )

            if is_available:
                available.append(ingredient)
            else:
                missing_item = dict(ingredient)

                if stock:
                    missing_item["available_quantity"] = stock["quantity"]
                    missing_item["available_unit"] = stock["unit"]

                    available_base, available_dimension = _convert_to_base(
                        stock["quantity"], stock["unit"]
                    )
                    required_base, required_dimension = _convert_to_base(
                        ingredient["quantity"], ingredient["unit"]
                    )

                    if available_dimension == required_dimension:
                        shortage_base = max(
                            0, required_base - available_base
                        )
                        _, factor = _convert_to_base(
                            1, ingredient["unit"]
                        )
                        missing_item["shortage"] = shortage_base / factor
                    else:
                        missing_item["shortage"] = None
                        missing_item["unit_mismatch"] = True
                else:
                    missing_item["available_quantity"] = 0
                    missing_item["available_unit"] = ingredient["unit"]
                    missing_item["shortage"] = ingredient["quantity"]

                missing.append(missing_item)

        total = len(details["ingredients"])
        percentage = round(len(available) / total * 100) if total else 0

        results.append({
            "id": recipe["id"],
            "name": recipe["name"],
            "description": recipe["description"],
            "cuisine": recipe["cuisine"],
            "prep_time": recipe["prep_time"],
            "cook_time": recipe["cook_time"],
            "total_time": (recipe["prep_time"] or 0) + (recipe["cook_time"] or 0),
            "servings": recipe["servings"],
            "available_ingredients": available,
            "missing_ingredients": missing,
            "match_percentage": percentage,
            "can_cook_now": len(missing) == 0
        })

    return sorted(
        results,
        key=lambda x: (
            not x["can_cook_now"],
            -x["match_percentage"],
            x["total_time"]
        )
    )


def search_recipes(query):
    query = query.strip().lower()

    return [
        recipe for recipe in get_all_recipes()
        if query in recipe["name"].lower()
        or query in (recipe["cuisine"] or "").lower()
    ]
