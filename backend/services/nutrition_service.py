
from backend.database.db import get_connection


# Approximate weight conversions
UNIT_WEIGHTS = {
    ("oil", "tbsp"): 13.5,
    ("oil", "tsp"): 4.5,
    ("ghee", "tbsp"): 13.0,
    ("turmeric", "tsp"): 2.2,
    ("chilli powder", "tsp"): 2.3,
    ("soy sauce", "tbsp"): 15.0,
}

# Approximate density: grams per ml
ML_DENSITY = {
    "milk": 1.03,
    "curd": 1.03,
}

def convert_to_grams(ingredient_name, quantity, unit, grams_per_unit=None):
    name = ingredient_name.strip().lower()
    unit = unit.strip().lower()

    if unit in ("g", "gram", "grams"):
        return float(quantity)

    if unit in ("ml", "milliliter", "milliliters"):
        density = ML_DENSITY.get(name)
        if density is None:
            raise ValueError(
                f"No ml density conversion available for {ingredient_name}"
            )
        return float(quantity) * density

    if unit == "piece":
        if grams_per_unit is None:
            raise ValueError(
                f"Missing piece weight for {ingredient_name}"
            )
        return float(quantity) * float(grams_per_unit)

    conversion = UNIT_WEIGHTS.get((name, unit))

    if conversion is not None:
        return float(quantity) * conversion

    raise ValueError(
        f"Unsupported unit '{unit}' for ingredient '{ingredient_name}'"
    )


def calculate_recipe_nutrition(recipe_id, servings=None, save=True):
    with get_connection() as conn:

        recipe = conn.execute(
            "SELECT * FROM recipes WHERE id = ?",
            (recipe_id,)
        ).fetchone()

        if not recipe:
            raise ValueError("Recipe not found")

        base_servings = int(recipe["servings"] or 1)
        target_servings = int(servings or base_servings)

        if target_servings <= 0:
            raise ValueError("Servings must be greater than zero")

        ingredients = conn.execute("""
            SELECT
                ri.ingredient_name,
                ri.quantity,
                ri.unit,
                n.calories_kcal,
                n.protein_g,
                n.carbs_g,
                n.fat_g,
                n.fiber_g,
                n.grams_per_unit
            FROM recipe_ingredients ri
            LEFT JOIN ingredient_nutrition n
                ON LOWER(TRIM(ri.ingredient_name))
                 = LOWER(TRIM(n.ingredient_name))
            WHERE ri.recipe_id = ?
        """, (recipe_id,)).fetchall()

        if not ingredients:
            raise ValueError("Recipe has no ingredients")

        totals = {
            "calories": 0.0,
            "protein": 0.0,
            "carbs": 0.0,
            "fat": 0.0,
            "fiber": 0.0,
        }

        breakdown = []
        missing = []

        scale = target_servings / base_servings

        for item in ingredients:

            name = item["ingredient_name"]

            if item["calories_kcal"] is None:
                missing.append(name)
                continue

            quantity = float(item["quantity"]) * scale

            grams = convert_to_grams(
                name,
                quantity,
                item["unit"],
                item["grams_per_unit"]
            )

            factor = grams / 100.0

            values = {
                "calories": item["calories_kcal"] * factor,
                "protein": item["protein_g"] * factor,
                "carbs": item["carbs_g"] * factor,
                "fat": item["fat_g"] * factor,
                "fiber": item["fiber_g"] * factor,
            }

            for key in totals:
                totals[key] += values[key]

            breakdown.append({
                "ingredient": name,
                "quantity": round(quantity, 2),
                "unit": item["unit"],
                "weight_g": round(grams, 2),
                **{
                    key: round(value, 2)
                    for key, value in values.items()
                }
            })

        if missing:
            raise ValueError(
                "Missing nutrition data for: "
                + ", ".join(sorted(set(missing)))
            )

        if save:
            conn.execute("""
                INSERT INTO recipe_nutrition (
                    recipe_id,
                    total_calories,
                    total_protein_g,
                    total_carbs_g,
                    total_fat_g,
                    total_fiber_g,
                    servings,
                    calculated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)

                ON CONFLICT(recipe_id) DO UPDATE SET
                    total_calories = excluded.total_calories,
                    total_protein_g = excluded.total_protein_g,
                    total_carbs_g = excluded.total_carbs_g,
                    total_fat_g = excluded.total_fat_g,
                    total_fiber_g = excluded.total_fiber_g,
                    servings = excluded.servings,
                    calculated_at = CURRENT_TIMESTAMP
            """, (
                recipe_id,
                totals["calories"],
                totals["protein"],
                totals["carbs"],
                totals["fat"],
                totals["fiber"],
                target_servings
            ))

        per_serving = {
            key: round(value / target_servings, 2)
            for key, value in totals.items()
        }

        return {
            "recipe_id": recipe_id,
            "recipe_name": recipe["name"],
            "servings": target_servings,
            "total": {
                key: round(value, 2)
                for key, value in totals.items()
            },
            "per_serving": per_serving,
            "breakdown": breakdown,
        }


def calculate_all_recipe_nutrition():
    with get_connection() as conn:
        recipes = conn.execute(
            "SELECT id, name FROM recipes ORDER BY id"
        ).fetchall()

    results = []

    for recipe in recipes:
        result = calculate_recipe_nutrition(recipe["id"])
        results.append(result)

    return results


def get_recipe_nutrition(recipe_id):
    with get_connection() as conn:
        row = conn.execute("""
            SELECT
                rn.*,
                r.name AS recipe_name
            FROM recipe_nutrition rn
            JOIN recipes r ON r.id = rn.recipe_id
            WHERE rn.recipe_id = ?
        """, (recipe_id,)).fetchone()

    if not row:
        return None

    result = dict(row)
    servings = result["servings"] or 1

    result["per_serving"] = {
        "calories": round(result["total_calories"] / servings, 2),
        "protein": round(result["total_protein_g"] / servings, 2),
        "carbs": round(result["total_carbs_g"] / servings, 2),
        "fat": round(result["total_fat_g"] / servings, 2),
        "fiber": round(result["total_fiber_g"] / servings, 2),
    }

    return result
