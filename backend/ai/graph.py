
from typing import Literal

from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage
from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.prebuilt import ToolNode

from backend.config import GROQ_API_KEY
from backend.ai.tools import (
    KITCHEN_TOOLS,
    get_expiring_kitchen_ingredients,
    get_recipe_suggestions,
    get_low_stock_kitchen_ingredients,
)

SYSTEM_PROMPT = """
You are KitchenMate, a practical and friendly Indian vegetarian cooking assistant.

You have access to tools that retrieve the user's real kitchen inventory,
recipe matches, recipe collection, expiring ingredients, and low-stock items.

Rules:
- Use tools whenever the user's question requires current kitchen or recipe data.
- A question may require MULTIPLE tools. Call every relevant tool before answering.
- If the user asks about expiring ingredients AND recipes to use them,
  call both get_expiring_kitchen_ingredients and get_recipe_suggestions.
- If the user asks about low-stock ingredients AND recipes, call both
  get_low_stock_kitchen_ingredients and get_recipe_suggestions.
- If the user asks what they can cook, call get_recipe_suggestions.
- Never invent ingredients, quantities, recipes, or inventory information.
- When explaining low-stock alerts, use the actual threshold and unit
  returned by the inventory tool.
- Never invent a low-stock reason or threshold.
- Do not compare quantities across different units.
- If no ingredients are returned by the low-stock tool, say none
  currently meet their configured low-stock thresholds.
- When suggesting recipes, prioritize recipes with high match percentages.
- Clearly distinguish recipes that can be cooked now from those needing ingredients.
- Mention missing ingredients when useful.
- Be concise, practical, and beginner-friendly.
- Give cooking advice in clear steps when asked.
- For a specific recipe question, use search_kitchen_recipes.
- Treat the recipe database as the source of truth.
- Use ONLY the ingredients, quantities, servings and instructions returned
  by the recipe tool when describing a stored recipe.
- Never add typical or assumed ingredients that are absent from the database.
- Never invent cooking steps or quantities.
- If stored instructions are empty or incomplete, clearly say so.
  You may offer general cooking guidance separately, but label it as
  additional guidance rather than stored recipe instructions.
- Do not claim an ingredient is available in the user's kitchen unless
  inventory data confirms it.
- If the available data does not answer the question, say so.
"""

def build_kitchen_graph():
    if not GROQ_API_KEY:
        raise ValueError(
            "Groq API key is missing. Configure GROQ_API_KEY first."
        )

    model = ChatGroq(
        model="openai/gpt-oss-120b",
        api_key=GROQ_API_KEY,
    )

    model_with_tools = model.bind_tools(KITCHEN_TOOLS)

    def assistant(state: MessagesState):
        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            *state["messages"],
        ]
        response = model_with_tools.invoke(messages)
        return {"messages": [response]}

    def route_after_assistant(state: MessagesState) -> Literal["tools", "__end__"]:
        last_message = state["messages"][-1]
        if getattr(last_message, "tool_calls", None):
            return "tools"
        return END

    builder = StateGraph(MessagesState)
    builder.add_node("assistant", assistant)
    builder.add_node("tools", ToolNode(KITCHEN_TOOLS))

    builder.add_edge(START, "assistant")
    builder.add_conditional_edges(
        "assistant",
        route_after_assistant,
        {"tools": "tools", END: END},
    )
    builder.add_edge("tools", "assistant")

    return builder.compile()


def ask_kitchenmate(question: str) -> dict:
    if not question or not question.strip():
        raise ValueError("Please enter a question.")

    query = question.lower()
    prefetched_context = []
    prefetched_tools = []

    asks_about_recipes = any(
        word in query
        for word in ["recipe", "recipes", "cook", "cooking", "meal", "use them"]
    )

    asks_about_expiry = any(
        word in query
        for word in ["expiring", "expiry", "expire", "expires", "going bad"]
    )

    asks_about_low_stock = any(
        word in query
        for word in ["low stock", "running low", "low on", "short of"]
    )

    # Guarantee both tools run for compound expiry + recipe questions.
    if asks_about_expiry and asks_about_recipes:
        expiry_data = get_expiring_kitchen_ingredients.invoke({})
        recipe_data = get_recipe_suggestions.invoke({})

        prefetched_context.append(
            "EXPIRY TOOL RESULTS:\n" + str(expiry_data)
        )
        prefetched_context.append(
            "RECIPE SUGGESTION TOOL RESULTS:\n" + str(recipe_data)
        )

        prefetched_tools.extend([
            "get_expiring_kitchen_ingredients",
            "get_recipe_suggestions",
        ])

    # Guarantee both tools run for compound low-stock + recipe questions.
    elif asks_about_low_stock and asks_about_recipes:
        low_stock_data = get_low_stock_kitchen_ingredients.invoke({})
        recipe_data = get_recipe_suggestions.invoke({})

        prefetched_context.append(
            "LOW-STOCK TOOL RESULTS:\n" + str(low_stock_data)
        )
        prefetched_context.append(
            "RECIPE SUGGESTION TOOL RESULTS:\n" + str(recipe_data)
        )

        prefetched_tools.extend([
            "get_low_stock_kitchen_ingredients",
            "get_recipe_suggestions",
        ])

    enhanced_question = question.strip()

    if prefetched_context:
        enhanced_question += (
            "\\n\\nVerified results from the kitchen tools. "
            "Use these results to answer the question. "
            "Do not claim a tool was not run or invent data.\\n"
            + "\\n\\n".join(prefetched_context)
        )

    graph = build_kitchen_graph()

    result = graph.invoke(
        {"messages": [{"role": "user", "content": enhanced_question}]},
        config={"recursion_limit": 12},
    )

    messages = result["messages"]
    final_message = messages[-1]

    tool_calls = list(prefetched_tools)

    for message in messages:
        for call in getattr(message, "tool_calls", []) or []:
            name = call.get("name", "unknown")
            if name not in tool_calls:
                tool_calls.append(name)

    return {
        "answer": final_message.content,
        "tools_used": tool_calls,
    }
