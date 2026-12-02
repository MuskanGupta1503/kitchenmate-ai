
import json
from langchain_core.tools import tool

from backend.services.inventory_service import (
    get_all_ingredients,
    get_expiring_ingredients,
    get_low_stock_ingredients,
)
from backend.services.recipe_service import (
    get_recipe_matches,
    search_recipes,
    get_recipe,
)

def serialize(data):
    return json.dumps(data, default=str, ensure_ascii=False)

@tool
def get_kitchen_inventory() -> str:
    """Get all ingredients currently available in the user's kitchen,
    including their quantities and units."""
    ingredients = get_all_ingredients()
    return serialize(ingredients)

@tool
def get_recipe_suggestions() -> str:
    """Find recipes ranked by how well they match the ingredients
    currently available in the user's kitchen. Includes missing
    ingredients and whether each recipe can be cooked now."""
    recipes = get_recipe_matches()
    return serialize(recipes)

@tool
def search_kitchen_recipes(query: str) -> str:
    """Search recipes and retrieve their complete stored details,
    including database ingredients, quantities, servings and instructions.
    Use this tool for recipe-specific questions."""
    matching_recipes = search_recipes(query)

    detailed_recipes = []
    for recipe in matching_recipes:
        details = get_recipe(recipe["id"])
        if details:
            detailed_recipes.append(details)

    return serialize(detailed_recipes)

@tool
def get_expiring_kitchen_ingredients() -> str:
    """Find ingredients that are expiring soon or already expired."""
    ingredients = get_expiring_ingredients()
    return serialize(ingredients)

@tool
def get_low_stock_kitchen_ingredients() -> str:
    """Find ingredients whose quantities are at or below their
    unit-specific low-stock thresholds. Results include the actual
    threshold, unit, remaining quantity and an explanation.
    Never invent a reason for a low-stock alert."""
    ingredients = get_low_stock_ingredients()
    return serialize(ingredients)

KITCHEN_TOOLS = [
    get_kitchen_inventory,
    get_recipe_suggestions,
    search_kitchen_recipes,
    get_expiring_kitchen_ingredients,
    get_low_stock_kitchen_ingredients,
]
