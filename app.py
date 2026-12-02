
import sys
from pathlib import Path
from datetime import date

import streamlit as st
import streamlit.components.v1 as components

PROJECT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT))

from backend.database.db import initialize_database
from backend.services.inventory_service import (
    add_ingredient,
    get_all_ingredients,
    get_ingredient,
    update_ingredient,
    update_ingredient_quantity,
    delete_ingredient,
    get_expiring_ingredients,
    get_low_stock_ingredients,
    get_inventory_summary,
)

from backend.services.recipe_service import (
    get_recipe_matches,
    get_recipe,
)

from backend.services.cooking_service import (
    create_session_from_recipe,
    get_cooking_session,
    get_scheduler_state,
    start_cooking_task,
    complete_cooking_task,
    update_session_status,
    get_task_elapsed_seconds,
    extend_task_estimate,
)


from backend.services.meal_planner_service import (
    generate_weekly_plan,
    save_meal_plan,
    get_meal_plan,
    generate_shopping_list,
)


from backend.services.meal_planner_service import (
    generate_weekly_plan,
    save_meal_plan,
    get_meal_plan,
    generate_shopping_list,
    get_latest_meal_plan_id,
    get_shopping_checks,
    set_shopping_check,
)

from backend.ai.graph import ask_kitchenmate

initialize_database()

st.set_page_config(
    page_title="KitchenMate AI",
    page_icon="🥗",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------------- DESIGN ----------------

st.markdown("""
<style>

/* ---------- GLOBAL ---------- */

.stApp {
    background: #F7F7F2;
    color: #26382D;
}

.block-container {
    padding-top: 2.2rem;
    padding-bottom: 3rem;
    max-width: 1440px;
}

h1, h2, h3 {
    color: #263D30;
    letter-spacing: -0.5px;
}

h1 {
    font-weight: 750;
}

p, label, .stMarkdown {
    color: #526257;
}

/* ---------- SIDEBAR ---------- */

[data-testid="stSidebar"] {
    background: #EAF0E7;
    border-right: 1px solid #DDE5D9;
}

[data-testid="stSidebar"] > div:first-child {
    padding-top: 2rem;
}

[data-testid="stSidebar"] h1 {
    color: #284332;
    font-size: 1.55rem;
}

[data-testid="stSidebar"] [data-testid="stRadio"] > label {
    color: #647568;
    font-size: 0.76rem;
    font-weight: 700;
    letter-spacing: 1.2px;
}

[data-testid="stSidebar"] [data-testid="stRadio"] div[role="radiogroup"] {
    gap: 7px;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label {
    border-radius: 10px;
    padding: 7px 10px;
    transition: background 0.2s ease;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
    background: #DDE8DC;
}

/* ---------- BUTTONS ---------- */

.stButton > button {
    background: #426B50;
    color: white;
    border: 1px solid #426B50;
    border-radius: 11px;
    padding: 0.65rem 1.1rem;
    font-weight: 600;
    transition: all 0.2s ease;
}

.stButton > button:hover {
    background: #31563E;
    border-color: #31563E;
    color: white;
    transform: translateY(-1px);
}

/* ---------- METRICS ---------- */

[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #E7EAE2;
    border-radius: 15px;
    padding: 19px 20px;
    box-shadow: 0 3px 12px rgba(43, 66, 48, 0.035);
}

[data-testid="stMetricLabel"] {
    color: #778579;
    font-size: 0.88rem;
}

[data-testid="stMetricValue"] {
    color: #294633;
    font-size: 2rem;
    font-weight: 700;
}

/* ---------- CARDS ---------- */

.km-hero {
    background: linear-gradient(120deg, #E5EDE1 0%, #F0F2E8 100%);
    border: 1px solid #DFE8DB;
    border-radius: 22px;
    padding: 32px 34px;
    margin-bottom: 25px;
}

.km-eyebrow {
    color: #64816A;
    font-size: 0.78rem;
    font-weight: 750;
    letter-spacing: 1.5px;
    text-transform: uppercase;
    margin-bottom: 10px;
}

.km-hero h1 {
    font-size: clamp(1.8rem, 3vw, 2.65rem);
    line-height: 1.2;
    margin: 0 0 10px 0;
    color: #294633;
}

.km-hero p {
    font-size: 1rem;
    color: #657568;
    margin: 0;
}

.km-stat {
    background: #FFFFFF;
    border: 1px solid #E7EAE2;
    border-radius: 16px;
    padding: 20px;
    min-height: 120px;
    box-shadow: 0 3px 12px rgba(43, 66, 48, 0.035);
}

.km-stat-icon {
    font-size: 1.35rem;
    margin-bottom: 9px;
}

.km-stat-label {
    color: #78867B;
    font-size: 0.84rem;
    margin-bottom: 4px;
}

.km-stat-value {
    color: #294633;
    font-size: 1.9rem;
    font-weight: 750;
}

.km-panel {
    background: white;
    border: 1px solid #E7EAE2;
    border-radius: 17px;
    padding: 23px;
    min-height: 190px;
}

.km-panel h3 {
    margin-top: 0;
    font-size: 1.15rem;
}

.km-panel p {
    line-height: 1.65;
}

.km-tag {
    display: inline-block;
    background: #EDF3EA;
    color: #45664D;
    border-radius: 20px;
    padding: 5px 11px;
    font-size: 0.78rem;
    margin: 4px 4px 4px 0;
}

.km-section-label {
    color: #718074;
    font-size: 0.77rem;
    font-weight: 750;
    letter-spacing: 1.2px;
    text-transform: uppercase;
    margin-bottom: 12px;
}

/* ---------- DIVIDERS / INPUTS ---------- */

hr {
    border-color: #E2E7DF;
}

[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stSelectbox"] div[data-baseweb="select"] {
    border-radius: 10px;
}

@media (max-width: 768px) {
    .block-container {
        padding-left: 1rem;
        padding-right: 1rem;
    }

    .km-hero {
        padding: 23px;
    }
}



/* ==========================================
   KITCHENMATE 2.0 — PREMIUM VISUAL SYSTEM
   ========================================== */

.stApp {
    background: #F6F6F0;
    color: #26382D;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3.5rem;
    max-width: 1380px;
}

/* Typography */

h1, h2, h3, h4 {
    color: #263D30;
    letter-spacing: -0.7px;
}

h1 {
    font-weight: 760;
}

h2 {
    font-weight: 720;
}

p {
    line-height: 1.65;
}

/* Sidebar */

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #E8EFE5 0%, #F0F2E9 100%);
    border-right: 1px solid #DCE5D9;
}

[data-testid="stSidebar"] > div:first-child {
    padding: 2rem 1.1rem;
}

[data-testid="stSidebar"] h1 {
    font-size: 1.5rem;
    letter-spacing: -0.8px;
    color: #294633;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label {
    border-radius: 12px;
    padding: 9px 12px;
    margin-bottom: 3px;
    transition: all 0.2s ease;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
    background: #DCE8D9;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
    background: #D5E4D2;
    color: #244B32;
    font-weight: 700;
}

/* Buttons */

.stButton > button {
    background: #416B4D;
    color: #FFFFFF;
    border: 1px solid #416B4D;
    border-radius: 12px;
    min-height: 2.8rem;
    padding: 0.65rem 1.15rem;
    font-weight: 650;
    box-shadow: 0 3px 9px rgba(48, 83, 57, 0.10);
    transition: all 0.2s ease;
}

.stButton > button:hover {
    background: #2F553B;
    border-color: #2F553B;
    color: #FFFFFF;
    transform: translateY(-2px);
    box-shadow: 0 6px 15px rgba(48, 83, 57, 0.16);
}

/* Welcome hero */

.km-hero {
    background:
        radial-gradient(circle at 92% 15%, rgba(255,255,255,0.65), transparent 28%),
        linear-gradient(120deg, #E3EDE0 0%, #F0F2E8 55%, #E8EFE5 100%);
    border: 1px solid #DCE7D9;
    border-radius: 25px;
    padding: 38px 40px;
    margin-bottom: 30px;
    box-shadow: 0 7px 24px rgba(48, 70, 48, 0.045);
    position: relative;
    overflow: hidden;
}

.km-eyebrow {
    color: #66836B;
    font-size: 0.72rem;
    font-weight: 800;
    letter-spacing: 1.8px;
    text-transform: uppercase;
    margin-bottom: 13px;
}

.km-hero h1 {
    font-size: clamp(2rem, 3.5vw, 2.8rem);
    line-height: 1.15;
    margin: 0 0 12px 0;
    color: #294633;
    letter-spacing: -1.3px;
}

.km-hero p {
    font-size: 1rem;
    color: #627365;
    margin: 0;
}

/* Dashboard statistics */

.km-stat {
    background: linear-gradient(145deg, #FFFFFF 0%, #FBFCF9 100%);
    border: 1px solid #E5EAE1;
    border-radius: 19px;
    padding: 21px 22px;
    min-height: 142px;
    box-shadow: 0 5px 18px rgba(43, 66, 48, 0.045);
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.km-stat:hover {
    transform: translateY(-3px);
    box-shadow: 0 9px 23px rgba(43, 66, 48, 0.085);
}

.km-stat-icon {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 39px;
    height: 39px;
    background: #EDF3EA;
    border-radius: 12px;
    font-size: 1.25rem;
    margin-bottom: 13px;
}

.km-stat-label {
    color: #788579;
    font-size: 0.83rem;
    font-weight: 550;
    margin-bottom: 3px;
}

.km-stat-value {
    color: #294633;
    font-size: 2rem;
    font-weight: 800;
    line-height: 1.2;
    letter-spacing: -1px;
}

/* Dashboard panels */

.km-panel {
    background: #FFFFFF;
    border: 1px solid #E6EAE2;
    border-radius: 20px;
    padding: 25px;
    min-height: 190px;
    box-shadow: 0 5px 18px rgba(43, 66, 48, 0.04);
}

.km-panel h3 {
    color: #2C4634;
    margin-top: 0;
    font-size: 1.18rem;
    font-weight: 750;
    letter-spacing: -0.4px;
}

.km-panel p {
    color: #68776B;
    line-height: 1.65;
}

/* Ingredient pills */

.km-tag {
    display: inline-block;
    background: #EDF4EA;
    color: #42634A;
    border: 1px solid #E1EBDD;
    border-radius: 30px;
    padding: 7px 13px;
    font-size: 0.8rem;
    font-weight: 600;
    margin: 5px 5px 4px 0;
    white-space: nowrap;
}

/* Section labels */

.km-section-label {
    color: #7A897C;
    font-size: 0.72rem;
    font-weight: 800;
    letter-spacing: 1.6px;
    text-transform: uppercase;
    margin-bottom: 14px;
}

/* AI Chef feature banner */

.km-ai-hero {
    background:
        radial-gradient(circle at 90% 10%, rgba(140, 177, 139, 0.24), transparent 32%),
        linear-gradient(120deg, #294A36 0%, #355B42 58%, #426A4C 100%);
    border: 1px solid #34583F;
    border-radius: 24px;
    padding: 32px 35px;
    margin-top: 22px;
    margin-bottom: 20px;
    box-shadow: 0 9px 26px rgba(37, 72, 47, 0.13);
}

.km-ai-hero .km-eyebrow {
    color: #C0D5BD;
}

.km-ai-hero h1 {
    color: #FFFFFF;
    font-size: clamp(1.7rem, 3vw, 2.2rem);
    margin: 0 0 10px 0;
}

.km-ai-hero p {
    color: #E0EBDD;
    margin: 0;
}

/* AI feature panel */

.km-ai-panel {
    background: #F0F4EC;
    border: 1px solid #E1E9DE;
    border-radius: 19px;
    padding: 24px;
}

.km-ai-panel h3 {
    color: #294633;
    margin-top: 0;
}

/* General spacing and inputs */

hr {
    border-color: #E3E8DF;
}

[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stSelectbox"] div[data-baseweb="select"] {
    border-radius: 11px;
}

@media (max-width: 768px) {
    .block-container {
        padding-left: 1rem;
        padding-right: 1rem;
        padding-top: 1.2rem;
    }

    .km-hero {
        padding: 25px 23px;
        border-radius: 19px;
    }

    .km-ai-hero {
        padding: 25px 23px;
    }

    .km-stat {
        min-height: 125px;
        padding: 16px;
    }

    .km-panel {
        padding: 20px;
    }
}



/* ==========================================
   MY KITCHEN + RECIPE DISCOVERY
   ========================================== */

.km-page-hero {
    background: linear-gradient(120deg, #E8EFE4 0%, #F5F5EE 100%);
    border: 1px solid #DDE7D9;
    border-radius: 22px;
    padding: 27px 31px;
    margin-bottom: 25px;
}

.km-page-hero .km-eyebrow {
    margin-bottom: 8px;
}

.km-page-hero h1 {
    color: #294633;
    font-size: clamp(1.8rem, 3vw, 2.35rem);
    margin: 0 0 8px 0;
    letter-spacing: -1px;
}

.km-page-hero p {
    color: #68786B;
    margin: 0;
    font-size: 0.96rem;
}

/* Section headings */

.km-subsection {
    color: #385641;
    font-size: 1.12rem;
    font-weight: 750;
    letter-spacing: -0.35px;
    margin-top: 12px;
    margin-bottom: 12px;
}

/* Inventory table */

[data-testid="stDataFrame"] {
    border: 1px solid #E4EAE1;
    border-radius: 15px;
    overflow: hidden;
}

/* Expanders */

[data-testid="stExpander"] {
    background: #FFFFFF;
    border: 1px solid #E5EAE2;
    border-radius: 13px;
    overflow: hidden;
}

[data-testid="stExpander"] summary {
    color: #385641;
    font-weight: 600;
}

/* Recipe cards */

[data-testid="stVerticalBlockBorderWrapper"] {
    border-color: #E4EAE1 !important;
    border-radius: 18px !important;
    box-shadow: 0 4px 15px rgba(43, 66, 48, 0.035);
}

[data-testid="stProgress"] > div > div {
    background-color: #4F7958;
    border-radius: 20px;
}

[data-testid="stAlert"] {
    border-radius: 13px;
}

/* Form surfaces */

[data-testid="stForm"] {
    background: #FFFFFF;
    border: 1px solid #E6EAE2;
    border-radius: 16px;
    padding: 20px;
}

@media (max-width: 768px) {
    .km-page-hero {
        padding: 22px;
        border-radius: 18px;
    }
}


/* ---------- BUTTON TEXT VISIBILITY FIX ---------- */

.stButton > button,
.stButton > button p,
.stButton > button span,
.stButton > button div,
[data-testid="stBaseButton-primary"],
[data-testid="stBaseButton-primary"] p,
[data-testid="stBaseButton-primary"] span {
    color: #FFFFFF !important;
    opacity: 1 !important;
}

.stButton > button {
    background-color: #416B4D !important;
    border-color: #416B4D !important;
}

.stButton > button:hover {
    background-color: #2F553B !important;
    border-color: #2F553B !important;
}



/* ==========================================
   KITCHENMATE — GLOBAL PREMIUM CARD THEME
   Applies consistently across every page
   ========================================== */

/* All bordered Streamlit cards and containers */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: linear-gradient(
        145deg,
        #FFFFFF 0%,
        #FCFDFB 100%
    ) !important;

    border: 1px solid #E3EAE0 !important;
    border-radius: 19px !important;

    box-shadow:
        0 5px 18px rgba(43, 66, 48, 0.055),
        0 1px 3px rgba(43, 66, 48, 0.025) !important;

    transition:
        box-shadow 0.22s ease,
        border-color 0.22s ease,
        transform 0.22s ease !important;
}

/* Subtle dashboard-style hover */
[data-testid="stVerticalBlockBorderWrapper"]:hover {
    border-color: #D5E2D3 !important;

    box-shadow:
        0 9px 24px rgba(43, 66, 48, 0.085),
        0 2px 5px rgba(43, 66, 48, 0.035) !important;

    transform: translateY(-2px);
}

/* Metric widgets */
[data-testid="stMetric"] {
    background: linear-gradient(
        145deg,
        #FFFFFF 0%,
        #FAFCF8 100%
    ) !important;

    border: 1px solid #E4EAE1 !important;
    border-radius: 17px !important;
    padding: 19px 20px !important;

    box-shadow: 0 5px 17px rgba(43, 66, 48, 0.055) !important;

    transition: box-shadow 0.2s ease, transform 0.2s ease !important;
}

[data-testid="stMetric"]:hover {
    box-shadow: 0 9px 22px rgba(43, 66, 48, 0.09) !important;
    transform: translateY(-2px);
}

/* Page headers */
.km-page-hero {
    box-shadow: 0 6px 20px rgba(43, 66, 48, 0.055);
}

/* Expanders */
[data-testid="stExpander"] {
    border: 1px solid #E3EAE0 !important;
    border-radius: 16px !important;
    box-shadow: 0 4px 13px rgba(43, 66, 48, 0.04);
}

/* Forms */
[data-testid="stForm"] {
    box-shadow: 0 5px 17px rgba(43, 66, 48, 0.05);
}

/* Tables */
[data-testid="stDataFrame"] {
    box-shadow: 0 5px 17px rgba(43, 66, 48, 0.045);
}

/* Mobile: softer shadows and no hover movement */
@media (max-width: 768px) {
    [data-testid="stVerticalBlockBorderWrapper"]:hover,
    [data-testid="stMetric"]:hover {
        transform: none;
    }

    [data-testid="stVerticalBlockBorderWrapper"] {
        border-radius: 16px !important;
    }
}

</style>
""", unsafe_allow_html=True)


CATEGORIES = [
    "Vegetables", "Fruits", "Dairy", "Grains",
    "Pulses", "Spices", "Oils", "Other"
]

UNITS = [
    "g", "kg", "ml", "l", "piece",
    "packet", "cup", "tbsp", "tsp"
]

# ---------------- NAVIGATION ----------------

PAGES = [
    "Dashboard",
    "My Kitchen",
    "Discover Recipes",
    "Meal Planner",
    "Cooking Mode",
    "Nutrition",
    "Kitchen AI"
]

def _open_recipe_from_ai(recipe_name):
    """Navigate to Discover Recipes and search for the selected recipe."""
    st.session_state["discover_recipe_search"] = recipe_name
    st.session_state["navigation"] = "Discover Recipes"


if "navigation" not in st.session_state:
    st.session_state.navigation = "Dashboard"

with st.sidebar:
    st.title("🥗 KitchenMate AI")
    st.caption("Your intelligent kitchen companion")
    st.divider()

    page = st.radio(
        "NAVIGATION",
        PAGES,
        key="navigation"
    )

    st.divider()
    st.caption("Powered by Agentic AI")

# ---------------- DASHBOARD ----------------

if page == "Dashboard":

    import datetime

    summary = get_inventory_summary()
    ingredients = get_all_ingredients()
    expiring = get_expiring_ingredients()
    low_stock = get_low_stock_ingredients()

    today = datetime.date.today()
    hour = datetime.datetime.now().hour

    if hour < 12:
        greeting = "Good morning"
    elif hour < 17:
        greeting = "Good afternoon"
    else:
        greeting = "Good evening"

    # -----------------------------------------
    # WELCOME HERO
    # -----------------------------------------

    st.markdown(
        f"""
        <div class="km-hero">
            <div class="km-eyebrow">YOUR PERSONAL KITCHEN ASSISTANT</div>
            <h1>{greeting}, Chef! 👩‍🍳</h1>
            <p>
                Your kitchen is ready. Let's plan something delicious today.
                &nbsp; · &nbsp; {today.strftime("%A, %d %B %Y")}
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    # -----------------------------------------
    # PANTRY OVERVIEW
    # -----------------------------------------

    st.markdown(
        '<div class="km-section-label">YOUR KITCHEN AT A GLANCE</div>',
        unsafe_allow_html=True
    )

    metrics = [
        ("🧺", "Ingredients", summary["total_ingredients"]),
        ("⏳", "Expiring soon", len(expiring)),
        ("⚠️", "Low stock", len(low_stock)),
        ("🌿", "Categories", len(summary["categories"]))
    ]

    columns = st.columns(4)

    for column, (icon, label, value) in zip(columns, metrics):
        with column:
            st.markdown(
                f"""
                <div class="km-stat">
                    <div class="km-stat-icon">{icon}</div>
                    <div class="km-stat-label">{label}</div>
                    <div class="km-stat-value">{value}</div>
                </div>
                """,
                unsafe_allow_html=True
            )

    st.write("")
    st.write("")

    # -----------------------------------------
    # PANTRY + ALERTS
    # -----------------------------------------

    left, right = st.columns([1.15, 0.85], gap="large")

    with left:
        st.markdown(
            '<div class="km-section-label">PANTRY OVERVIEW</div>',
            unsafe_allow_html=True
        )

        pantry_tags = " ".join(
            f'<span class="km-tag">{item["name"]}</span>'
            for item in ingredients[:12]
        )

        if ingredients:
            pantry_content = (
                f"""
                <div class="km-panel">
                    <h3>🧺 What's in your kitchen?</h3>
                    <p>
                        You currently have <b>{len(ingredients)}</b>
                        ingredients in your pantry.
                    </p>
                    {pantry_tags}
                    <p style="font-size:0.8rem;color:#89958A;margin-top:12px;">
                        Showing up to 12 ingredients
                    </p>
                </div>
                """
            )
        else:
            pantry_content = """
                <div class="km-panel">
                    <h3>🧺 Your kitchen is waiting!</h3>
                    <p>Add your first ingredients to start discovering recipes.</p>
                </div>
            """

        st.markdown(pantry_content, unsafe_allow_html=True)

        if st.button("Open My Kitchen →", use_container_width=True):
            st.session_state.navigation = "My Kitchen"
            st.rerun()

    with right:
        st.markdown(
            '<div class="km-section-label">KITCHEN HEALTH</div>',
            unsafe_allow_html=True
        )

        if expiring or low_stock:
            alert_lines = ""

            if expiring:
                alert_lines += (
                    f"<p>⏳ <b>{len(expiring)}</b> ingredient(s) "
                    "need attention due to expiry.</p>"
                )

            if low_stock:
                alert_lines += (
                    f"<p>⚠️ <b>{len(low_stock)}</b> ingredient(s) "
                    "are running low.</p>"
                )

            alert_content = f"""
                <div class="km-panel">
                    <h3>Let's keep your pantry healthy</h3>
                    {alert_lines}
                    <p style="font-size:0.85rem;">
                        Check your inventory to manage these ingredients.
                    </p>
                </div>
            """
        else:
            alert_content = """
                <div class="km-panel">
                    <h3>🌱 Your pantry looks good!</h3>
                    <p>No expiry or low-stock alerts right now.</p>
                    <p style="font-size:0.85rem;">
                        Keep your inventory updated for better suggestions.
                    </p>
                </div>
            """

        st.markdown(alert_content, unsafe_allow_html=True)

        if st.button("Check pantry health →", use_container_width=True):
            st.session_state.navigation = "My Kitchen"
            st.rerun()

    # -----------------------------------------
    # AI CHEF FEATURE
    # -----------------------------------------

    st.write("")
    st.write("")

    st.markdown(
        """
        <div class="km-ai-hero">
            <div class="km-eyebrow">MEET YOUR AI CHEF</div>
            <h1 style="font-size:1.75rem;">What's cooking today? ✨</h1>
            <p>
                Discover recipes, find ways to use your ingredients,
                plan your meals and get help while cooking.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    ai_left, ai_right = st.columns([2, 1])

    with ai_left:
        st.markdown(
            """
            <div class="km-panel">
                <h3>🤖 Your kitchen, with a little intelligence</h3>
                <p>
                    Ask KitchenMate what you can cook, which ingredients
                    need attention, or how to make the most of your pantry.
                </p>
                <span class="km-tag">Recipe suggestions</span>
                <span class="km-tag">Pantry insights</span>
                <span class="km-tag">Cooking assistance</span>
            </div>
            """,
            unsafe_allow_html=True
        )

    with ai_right:
        st.markdown(
            """
            <div class="km-panel">
                <h3>Ready to cook?</h3>
                <p>Let's find your next favourite meal.</p>
            </div>
            """,
            unsafe_allow_html=True
        )

        if st.button("Explore Kitchen AI →", use_container_width=True):
            st.session_state.navigation = "Kitchen AI"
            st.rerun()

# ---------------- MY KITCHEN ----------------


elif page == "My Kitchen":

    st.markdown(
        """
        <div class="km-page-hero">
            <div class="km-eyebrow">YOUR PERSONAL PANTRY</div>
            <h1>My Kitchen 🥬</h1>
            <p>
                Everything in your kitchen, organised in one place.
                Track stock, manage expiry dates and keep your pantry ready.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    ingredients = get_all_ingredients()
    summary = get_inventory_summary()
    expiring = get_expiring_ingredients()
    low_stock = get_low_stock_ingredients()

    st.markdown(
        '<div class="km-section-label">PANTRY AT A GLANCE</div>',
        unsafe_allow_html=True
    )

    # -----------------------------------------
    # PANTRY METRIC CARDS
    # -----------------------------------------

    metric_data = [
        ("🧺", "Total ingredients", summary["total_ingredients"]),
        ("⏳", "Expiring soon", len(expiring)),
        ("⚠️", "Low stock", len(low_stock))
    ]

    metric_columns = st.columns(3)

    for column, (icon, label, value) in zip(
        metric_columns, metric_data
    ):
        with column:
            with st.container(border=True):
                st.markdown(
                    f"<div style='font-size:1.5rem'>{icon}</div>",
                    unsafe_allow_html=True
                )
                st.caption(label)
                st.markdown(
                    f"<div style='font-size:1.9rem;font-weight:700;"
                    f"color:#263D30'>{value}</div>",
                    unsafe_allow_html=True
                )

    # -----------------------------------------
    # PANTRY HEALTH
    # -----------------------------------------

    st.markdown(
        '<div class="km-section-label">PANTRY HEALTH</div>',
        unsafe_allow_html=True
    )

    if expiring or low_stock:

        alert_columns = st.columns(2)

        with alert_columns[0]:
            with st.container(border=True):
                st.markdown("### ⏳ Expiry watch")

                if expiring:
                    st.warning(
                        f"{len(expiring)} ingredient(s) need attention "
                        "because they are expiring soon or have expired."
                    )

                    with st.expander("View expiry alerts"):
                        for item in expiring:
                            st.write(
                                f"**{item['name']}** — "
                                f"Expiry: {item['expiry_date']}"
                            )
                else:
                    st.success("No expiry alerts right now.")

        with alert_columns[1]:
            with st.container(border=True):
                st.markdown("### ⚠️ Stock levels")

                if low_stock:
                    st.warning(
                        f"{len(low_stock)} ingredient(s) are running low."
                    )

                    with st.expander("View low-stock ingredients"):
                        for item in low_stock:
                            st.write(
                                f"**{item['name']}** — "
                                f"{item['quantity']:g} {item['unit']}"
                            )
                else:
                    st.success("No low-stock ingredients.")

    else:
        with st.container(border=True):
            st.success(
                "🌿 Your pantry is looking healthy. "
                "No expiry or low-stock alerts right now."
            )

    st.write("")

    st.markdown(
        '<div class="km-section-label">GROW YOUR PANTRY</div>',
        unsafe_allow_html=True
    )

    # -----------------------------------------
    # ADD INGREDIENT
    # -----------------------------------------

    st.markdown(
        '<div class="km-section-label">GROW YOUR PANTRY</div>',
        unsafe_allow_html=True
    )

    st.subheader("➕ Add a new ingredient")
    st.caption(
        "Keep your pantry up to date so KitchenMate can suggest "
        "recipes using what you already have."
    )

    with st.container(border=True):

        with st.form("add_ingredient_form", clear_on_submit=True):

            st.markdown("#### Ingredient details")

            name = st.text_input(
                "Ingredient name",
                placeholder="e.g. Tomatoes, Paneer, Rice"
            )

            col1, col2 = st.columns(2)

            with col1:
                quantity = st.number_input(
                    "Quantity",
                    min_value=0.1,
                    value=100.0,
                    step=10.0
                )

                unit = st.selectbox("Unit", UNITS)

            with col2:
                category = st.selectbox("Category", CATEGORIES)

                has_expiry = st.checkbox("This ingredient has an expiry date")

                expiry = st.date_input(
                    "Expiry date",
                    value=date.today(),
                    disabled=not has_expiry
                )

            st.markdown("---")

            submitted = st.form_submit_button(
                "＋ Add to my kitchen",
                use_container_width=True,
                type="primary"
            )

            if submitted:
                try:
                    result = add_ingredient(
                        name=name,
                        quantity=quantity,
                        unit=unit,
                        category=category,
                        expiry_date=(
                            expiry.isoformat() if has_expiry else None
                        )
                    )

                    st.success(f"{result['name']} added successfully!")
                    st.rerun()

                except ValueError as error:
                    st.error(str(error))

    st.write("")

    # -----------------------------------------
    # INVENTORY
    # -----------------------------------------

    st.markdown(
        '<div class="km-section-label">YOUR INGREDIENTS</div>',
        unsafe_allow_html=True
    )

    st.subheader("📦 Your pantry")
    st.caption("Search, filter and keep track of everything you have.")

    filter_col, search_col = st.columns([1, 2])

    with filter_col:
        selected_category = st.selectbox(
            "Category",
            ["All"] + CATEGORIES,
            key="inventory_category_filter"
        )

    with search_col:
        search = st.text_input(
            "Search your pantry",
            placeholder="Type an ingredient name...",
            key="inventory_search"
        )

    filtered = get_all_ingredients(
        category=selected_category,
        search=search
    )

    if filtered:

        # Quick inventory summary
        total_quantity_items = len(filtered)
        category_count = len({
            item["category"] for item in filtered
        })

        summary_col1, summary_col2 = st.columns(2)

        with summary_col1:
            st.caption("INGREDIENTS DISPLAYED")
            st.markdown(
                f"**{total_quantity_items}**"
            )

        with summary_col2:
            st.caption("CATEGORIES")
            st.markdown(
                f"**{category_count}**"
            )

        display_rows = []

        for item in filtered:
            display_rows.append({
                "Ingredient": item["name"],
                "Quantity": item["quantity"],
                "Unit": item["unit"],
                "Category": item["category"],
                "Expiry date": item["expiry_date"] or "Not specified"
            })

        with st.container(border=True):
            st.dataframe(
                display_rows,
                use_container_width=True,
                hide_index=True
            )

        st.caption(
            f"Showing {len(filtered)} of "
            f"{len(ingredients)} ingredient(s)."
        )

    else:
        with st.container(border=True):
            st.info(
                "No ingredients found. Try changing your filters "
                "or add something to your pantry."
            )

    st.divider()

    st.markdown(
        '<div class="km-section-label">MANAGE YOUR INGREDIENTS</div>',
        unsafe_allow_html=True
    )

    # Edit ingredient
    st.subheader("✏️ Edit an ingredient")

    if ingredients:

        selected_id = st.selectbox(
            "Choose an ingredient",
            options=[item["id"] for item in ingredients],
            format_func=lambda ingredient_id: next(
                item["name"]
                for item in ingredients
                if item["id"] == ingredient_id
            ),
            key="edit_ingredient_id"
        )

        selected = get_ingredient(selected_id)

        if selected:

            with st.form("edit_ingredient_form"):

                col1, col2 = st.columns(2)

                with col1:
                    edit_name = st.text_input(
                        "Name",
                        value=selected["name"]
                    )

                    edit_quantity = st.number_input(
                        "Quantity",
                        min_value=0.1,
                        value=float(selected["quantity"]),
                        step=10.0
                    )

                    edit_unit = st.selectbox(
                        "Unit",
                        UNITS,
                        index=UNITS.index(selected["unit"])
                    )

                with col2:
                    edit_category = st.selectbox(
                        "Category",
                        CATEGORIES,
                        index=CATEGORIES.index(selected["category"])
                    )

                    edit_has_expiry = st.checkbox(
                        "Has expiry date",
                        value=bool(selected["expiry_date"])
                    )

                    existing_expiry = (
                        date.fromisoformat(selected["expiry_date"])
                        if selected["expiry_date"]
                        else date.today()
                    )

                    edit_expiry = st.date_input(
                        "Expiry date",
                        value=existing_expiry,
                        disabled=not edit_has_expiry
                    )

                save_edit = st.form_submit_button(
                    "Save changes",
                    use_container_width=True
                )

                if save_edit:
                    try:
                        update_ingredient(
                            ingredient_id=selected_id,
                            name=edit_name,
                            quantity=edit_quantity,
                            unit=edit_unit,
                            category=edit_category,
                            expiry_date=(
                                edit_expiry.isoformat()
                                if edit_has_expiry else None
                            )
                        )

                        st.success("Ingredient updated!")
                        st.rerun()

                    except ValueError as error:
                        st.error(str(error))

        # Delete ingredient
        st.subheader("🗑️ Remove an ingredient")

        confirm_delete = st.checkbox(
            f"I want to delete {selected['name']}",
            key="confirm_delete"
        )

        if st.button(
            "Delete selected ingredient",
            disabled=not confirm_delete
        ):
            delete_ingredient(selected_id)
            st.success("Ingredient deleted.")
            st.rerun()

    else:
        st.info("Add an ingredient to enable editing.")


# ---------------- DISCOVER RECIPES ----------------

elif page == "Discover Recipes":

    st.markdown(
        """
        <div class="km-page-hero">
            <div class="km-eyebrow">MADE FOR YOUR KITCHEN</div>
            <h1>Discover Recipes 🍲</h1>
            <p>
                Find something delicious to cook with what you already have.
                Explore ingredient matches and discover your next favourite meal.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    matches = get_recipe_matches()

    if not matches:
        st.info("No recipes available yet. Add some recipes to your collection.")
    else:

        # Dashboard metrics
        total_recipes = len(matches)
        cookable = sum(1 for r in matches if r["can_cook_now"])
        average_match = round(
            sum(r["match_percentage"] for r in matches) / total_recipes
        )

        metric_data = [
            ("🍲", "Recipes to explore", total_recipes),
            ("🌿", "Ready to cook", cookable),
            ("✨", "Average pantry match", f"{average_match}%")
        ]

        metric_columns = st.columns(3)

        for column, (icon, label, value) in zip(
            metric_columns, metric_data
        ):
            with column:
                with st.container(border=True):
                    st.markdown(
                        f"<div style='font-size:1.5rem'>{icon}</div>",
                        unsafe_allow_html=True
                    )
                    st.caption(label)
                    st.markdown(
                        f"<div style='font-size:1.8rem;font-weight:700;"
                        f"color:#263D30'>{value}</div>",
                        unsafe_allow_html=True
                    )

        st.divider()

        # Filters
        st.markdown(
            '<div class="km-section-label">EXPLORE YOUR OPTIONS</div>',
            unsafe_allow_html=True
        )
        st.subheader("Find your next meal")

        filter_col1, filter_col2, filter_col3 = st.columns(
            [2, 1, 1]
        )

        with filter_col1:
            search_query = st.text_input(
                "🔍 Search recipes",
                placeholder="e.g. Paneer, Rice, North Indian",
                key="discover_recipe_search"
            )

        with filter_col2:
            can_cook_filter = st.checkbox(
                "Can cook now"
            )

        with filter_col3:
            sort_by = st.selectbox(
                "Sort by",
                [
                    "Best match",
                    "Quickest first",
                    "Most complete"
                ]
            )

        # Apply filters
        filtered = matches.copy()

        if search_query.strip():
            query = search_query.strip().lower()

            filtered = [
                r for r in filtered
                if query in (r.get("name") or "").lower()
                or query in (r.get("description") or "").lower()
                or query in (r.get("cuisine") or "").lower()
            ]

        if can_cook_filter:
            filtered = [
                r for r in filtered
                if r["can_cook_now"]
            ]

        if sort_by == "Best match":
            filtered.sort(
                key=lambda r: (
                    -r["match_percentage"],
                    r["total_time"]
                )
            )

        elif sort_by == "Quickest first":
            filtered.sort(
                key=lambda r: (
                    r["total_time"],
                    -r["match_percentage"]
                )
            )

        elif sort_by == "Most complete":
            filtered.sort(
                key=lambda r: -r["match_percentage"]
            )

        st.caption(f"Showing {len(filtered)} of {total_recipes} recipes")

        if not filtered:
            st.info(
                "No recipes match these filters. Try changing your search."
            )

        # Recipe cards
        if filtered:
            st.markdown(
                '<div class="km-section-label">RECIPES FOR YOU</div>',
                unsafe_allow_html=True
            )

        for recipe in filtered:

            with st.container(border=True):

                left, right = st.columns([3, 1])

                with left:
                    st.markdown(
                        '<div class="km-eyebrow">FROM YOUR RECIPE COLLECTION</div>',
                        unsafe_allow_html=True
                    )

                    st.subheader(recipe["name"])

                    if recipe.get("description"):
                        st.write(recipe["description"])

                    metadata = [
                        f"🌍 {recipe.get('cuisine') or 'Indian'}",
                        f"⏱️ {recipe['total_time']} min",
                        f"🍽️ {recipe['servings']} servings"
                    ]

                    st.caption("  •  ".join(metadata))

                with right:
                    percentage = recipe["match_percentage"]

                    st.markdown(
                        "<div style='text-align:center;padding:8px 0'>"
                        "<div style='font-size:0.75rem;color:#718276;"
                        "font-weight:600'>PANTRY MATCH</div>"
                        f"<div style='font-size:2rem;font-weight:750;"
                        f"color:#315C43'>{percentage}%</div>"
                        "</div>",
                        unsafe_allow_html=True
                    )

                    st.progress(percentage / 100)

                    if recipe["can_cook_now"]:
                        st.success("✓ Ready to cook")
                    else:
                        missing_count = len(
                            recipe["missing_ingredients"]
                        )
                        st.warning(
                            f"{missing_count} item(s) still needed"
                        )

                # Expandable recipe details
                with st.expander("Explore ingredients & cooking steps"):

                    details = get_recipe(recipe["id"])

                    st.markdown("#### 🧺 Ingredients")

                    available = recipe["available_ingredients"]
                    missing = recipe["missing_ingredients"]

                    if available:
                        st.markdown("**Available in your kitchen**")

                        for item in available:
                            st.write(
                                f"✅ {item['ingredient_name']} — "
                                f"{item['quantity']:g} {item['unit']}"
                            )

                    if missing:
                        st.markdown("**Still needed**")

                        for item in missing:

                            shortage = item.get("shortage")

                            if shortage is not None:
                                amount = (
                                    f"{shortage:g} {item['unit']}"
                                )
                            else:
                                amount = (
                                    f"{item['quantity']:g} "
                                    f"{item['unit']} "
                                    "(check units)"
                                )

                            st.write(
                                f"❌ {item['ingredient_name']} — "
                                f"{amount} more needed"
                            )

                    else:
                        st.success(
                            "You have all the required ingredients!"
                        )

                    st.divider()

                    st.markdown("#### 👩‍🍳 Cooking Instructions")

                    instructions = details.get("instructions", "")

                    if isinstance(instructions, str):
                        steps = [
                            line.strip()
                            for line in instructions.splitlines()
                            if line.strip()
                        ]
                    else:
                        steps = instructions or []

                    if steps:
                        for index, step in enumerate(steps, 1):
                            st.markdown(f"**Step {index}.** {step}")
                    else:
                        st.info("No cooking instructions added yet.")

                    st.caption(
                        f"Preparation: {recipe['prep_time']} min  |  "
                        f"Cooking: {recipe['cook_time']} min"
                    )



# ---------------- MEAL PLANNER ----------------

elif page == "Meal Planner":

    st.markdown(
        """
        <div class="km-page-hero">
            <div class="km-eyebrow">YOUR WEEK, BEAUTIFULLY PLANNED</div>
            <h1>Weekly Meal Planner 📅</h1>
            <p>
                Take the stress out of deciding what to cook.
                Plan balanced meals, use your pantry wisely
                and keep your grocery list ready.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Load the latest saved plan from SQLite.
    latest_plan_id = get_latest_meal_plan_id()

    if "weekly_plan_preview" not in st.session_state:
        st.session_state.weekly_plan_preview = None

    st.markdown(
        '<div class="km-section-label">START PLANNING</div>',
        unsafe_allow_html=True
    )
    st.subheader("Build your weekly menu")

    with st.container(border=True):
        c1, c2, c3 = st.columns([2, 1, 1])

    with c1:
        start_date = st.date_input(
            "Starting date",
            value=date.today(),
            key="planner_start_date"
        )

    with c2:
        servings = st.number_input(
            "Servings",
            min_value=1,
            max_value=10,
            value=2,
            key="planner_servings"
        )

    with c3:
        st.write("")
        st.write("")
        generate_clicked = st.button(
            "✨ Generate new plan",
            use_container_width=True
        )

    if generate_clicked:
        try:
            with st.spinner("Planning your meals..."):
                st.session_state.weekly_plan_preview = (
                    generate_weekly_plan(
                        start_date=start_date,
                        servings=servings
                    )
                )
            st.success("New meal plan generated!")
        except Exception as error:
            st.error(f"Could not generate plan: {error}")

    # Prefer a new preview; otherwise restore the latest saved plan.
    preview = st.session_state.weekly_plan_preview
    active_plan_id = None

    if preview is not None:
        plan_items = preview
        st.info(
            "Showing an unsaved preview. Save it to make it "
            "available automatically after refreshing."
        )
    elif latest_plan_id is not None:
        active_plan_id = latest_plan_id
        saved = get_meal_plan(active_plan_id)

        plan_items = []

        if saved:
            match_map = {
                recipe["id"]: recipe
                for recipe in get_recipe_matches()
            }

            for item in saved["items"]:
                recipe = get_recipe(item["recipe_id"])

                if not recipe:
                    continue

                recipe_match = match_map.get(item["recipe_id"], {})

                meal_date = date.fromisoformat(item["meal_date"])

                plan_items.append({
                    **item,
                    "day": meal_date.strftime("%A"),
                    "recipe_name": item["recipe_name"],
                    "total_time": (
                        (recipe.get("prep_time") or 0)
                        + (recipe.get("cook_time") or 0)
                    ),
                    "match_percentage": recipe_match.get(
                        "match_percentage", 0
                    ),
                })

        st.caption(
            f"Restored your latest saved plan — Plan ID "
            f"{active_plan_id}"
        )

    else:
        plan_items = []

    if plan_items:

        st.divider()

        unique_recipes = len({
            item["recipe_id"] for item in plan_items
        })

        st.markdown(
            '<div class="km-section-label">YOUR WEEK AT A GLANCE</div>',
            unsafe_allow_html=True
        )

        overview = [
            ("🍽️", "Meals planned", len(plan_items)),
            ("🥗", "Unique recipes", unique_recipes)
        ]

        metric_columns = st.columns(2)

        for column, (icon, label, value) in zip(
            metric_columns, overview
        ):
            with column:
                with st.container(border=True):
                    st.markdown(
                        f"<div style='font-size:1.5rem'>{icon}</div>",
                        unsafe_allow_html=True
                    )
                    st.caption(label)
                    st.markdown(
                        f"<div style='font-size:1.8rem;font-weight:700;"
                        f"color:#263D30'>{value}</div>",
                        unsafe_allow_html=True
                    )

        st.markdown(
            '<div class="km-section-label">YOUR WEEKLY MENU</div>',
            unsafe_allow_html=True
        )
        st.subheader("Meals for the week")

        grouped_days = {}

        for item in plan_items:
            grouped_days.setdefault(
                item["meal_date"], []
            ).append(item)

        for meal_date, meals in grouped_days.items():

            day_name = meals[0]["day"]

            with st.expander(
                f"📆 {day_name} — {meal_date}",
                expanded=True
            ):
                meal_columns = st.columns(3)

                for index, item in enumerate(meals):
                    with meal_columns[index]:
                        with st.container(border=True):

                            icon = {
                                "breakfast": "🌅",
                                "lunch": "☀️",
                                "dinner": "🌙"
                            }.get(item["meal_type"], "🍽️")

                            st.caption(
                                f"{icon} {item['meal_type'].title()}"
                            )

                            recipe_name = str(item["recipe_name"])
                            st.markdown(
                                f"**{recipe_name}**"
                            )

                            st.caption(
                                f"⏱️ {item['total_time']} minutes"
                            )

                            match_percentage = max(
                                0,
                                min(item["match_percentage"], 100)
                            )

                            st.progress(match_percentage / 100)

                            st.caption(
                                f"🌿 Pantry match: {match_percentage}%"
                            )

                            st.caption(
                                f"🍽️ {item['servings']} servings"
                            )


        st.divider()

        # Save only if this is a new preview.
        if preview is not None:

            if st.button(
                "💾 Save weekly plan",
                type="primary",
                use_container_width=True
            ):
                try:
                    with st.spinner("Saving meal plan..."):
                        plan_id = save_meal_plan(
                            start_date=plan_items[0]["meal_date"],
                            plan_items=plan_items
                        )

                    st.session_state.weekly_plan_preview = None

                    st.success(
                        f"Meal plan saved! Plan ID: {plan_id}"
                    )
                    st.rerun()

                except Exception as error:
                    st.error(f"Could not save plan: {error}")

        else:
            st.success(
                f"Your saved plan (ID {active_plan_id}) "
                "is loaded from the database."
            )

            if st.button(
                "Create another plan",
                use_container_width=True
            ):
                st.session_state.weekly_plan_preview = None
                st.rerun()

        # Shopping list for the saved plan.
        if active_plan_id is not None:

            st.divider()

            st.markdown(
                '<div class="km-section-label">GROCERY ORGANISER</div>',
                unsafe_allow_html=True
            )
            st.subheader("🛒 Your shopping list")
            st.caption(
                "Everything you need to complete this week's meals."
            )

            shopping_list = generate_shopping_list(active_plan_id)
            checks = get_shopping_checks(active_plan_id)

            needed = [
                item for item in shopping_list
                if item["needed"]
            ]

            available = [
                item for item in shopping_list
                if not item["needed"]
            ]

            checked_count = 0

            for item in needed:
                ingredient_key = (
                    item["ingredient_name"].strip().lower()
                    + "|" + item["unit"]
                )

                if checks.get(ingredient_key, False):
                    checked_count += 1

            shopping_metrics = [
                ("🧺", "Total ingredients", len(shopping_list)),
                ("🛍️", "Still to buy", len(needed)),
                ("✅", "Purchased", checked_count)
            ]

            shopping_columns = st.columns(3)

            for column, (icon, label, value) in zip(
                shopping_columns, shopping_metrics
            ):
                with column:
                    with st.container(border=True):
                        st.markdown(
                            f"<div style='font-size:1.3rem'>{icon}</div>",
                            unsafe_allow_html=True
                        )
                        st.caption(label)
                        st.markdown(
                            f"<div style='font-size:1.6rem;"
                            f"font-weight:700;color:#263D30'>{value}</div>",
                            unsafe_allow_html=True
                        )

            if needed:

                st.markdown("#### 🛍️ Shopping checklist")

                for item in needed:

                    ingredient_key = (
                        item["ingredient_name"].strip().lower()
                        + "|" + item["unit"]
                    )

                    col1, col2 = st.columns([3, 1])

                    with col1:
                        st.checkbox(
                            item["ingredient_name"],
                            value=checks.get(
                                ingredient_key, False
                            ),
                            key=(
                                f"shopping_{active_plan_id}_"
                                f"{ingredient_key}"
                            ),
                            on_change=set_shopping_check,
                            args=(
                                active_plan_id,
                                ingredient_key,
                                not checks.get(ingredient_key, False)
                            )
                        )

                    with col2:
                        st.write(
                            f"**{item['to_buy']:g} "
                            f"{item['unit']}**"
                        )

                progress = (
                    checked_count / len(needed)
                    if needed else 1
                )

                st.progress(progress)

                st.caption(
                    f"{checked_count} of {len(needed)} "
                    "items purchased."
                )

            else:
                st.success(
                    "You already have everything needed!"
                )

            if available:
                with st.expander(
                    "Ingredients already available in your kitchen"
                ):
                    for item in available:
                        st.write(
                            f"✅ {item['ingredient_name']} — "
                            f"{item['available_quantity']:g} "
                            f"{item['unit']}"
                        )

    else:
        st.info(
            "No saved meal plan yet. Generate your first "
            "weekly plan to get started."
        )





# ---------------- COOKING MODE ----------------

elif page == "Cooking Mode":

    st.title("👩‍🍳 Cooking Studio")
    st.caption(
        "Your personal cooking companion — plan each step, "
        "track your time and enjoy the process."
    )
    st.divider()

    # --------------------------------------------------
    # SESSION HELPERS
    # --------------------------------------------------

    def get_active_cooking_session():
        session_id = st.query_params.get("cooking_session")

        if not session_id:
            return None

        try:
            session_data = get_cooking_session(int(session_id))
            if not session_data:
                st.query_params.pop("cooking_session", None)
                return None
            return session_data
        except (ValueError, TypeError, KeyError):
            st.query_params.pop("cooking_session", None)
            return None

    def clear_cooking_session():
        st.query_params.pop("cooking_session", None)
        st.rerun()

    session_data = get_active_cooking_session()

    # --------------------------------------------------
    # NO ACTIVE SESSION: RECIPE SELECTION
    # --------------------------------------------------

    if not session_data:

        st.markdown("### 🍲 Choose your next dish")
        st.caption(
            "Pick a recipe and KitchenMate will organise "
            "the cooking steps for you."
        )

        matches = get_recipe_matches()

        if not matches:
            st.info("No recipes available. Add recipes before starting to cook.")
        else:

            recipe_options = {
                f"{recipe['name']} · {recipe['total_time']} min": recipe["id"]
                for recipe in matches
            }

            selected_label = st.selectbox(
                "Select a recipe",
                list(recipe_options.keys()),
                key="cooking_recipe_selection"
            )

            selected_recipe_id = recipe_options[selected_label]
            selected_recipe = get_recipe(selected_recipe_id)

            if selected_recipe:

                st.divider()
                left, right = st.columns([2, 1])

                with left:
                    st.markdown("### 🍽️ " + selected_recipe["name"])

                    ingredients = selected_recipe.get("ingredients", [])

                    st.caption(
                        f"🧺 {len(ingredients)} ingredients"
                    )

                    st.markdown("**Ingredients you'll need**")

                    for ingredient in ingredients:
                        st.write(
                            f"• {ingredient['ingredient_name']} — "
                            f"{ingredient['quantity']:g} {ingredient['unit']}"
                        )

                with right:
                    with st.container(border=True):
                        st.caption("⏱️ TOTAL COOKING TIME")
                        st.markdown(
                            f"### {selected_recipe.get('prep_time', 0) + selected_recipe.get('cook_time', 0)} min"
                        )
                        st.divider()
                        st.caption("🍽️ SERVINGS")
                        st.markdown(
                            f"### {selected_recipe.get('servings', 2)}"
                        )

                    st.write("")

                    if st.button(
                        "🍳 Start Cooking",
                        type="primary",
                        use_container_width=True
                    ):
                        try:
                            created_session = create_session_from_recipe(
                                selected_recipe_id
                            )

                            new_session_id = created_session["session"]["id"]

                            st.query_params["cooking_session"] = str(
                                new_session_id
                            )

                            st.success("Your cooking session is ready!")
                            st.rerun()

                        except Exception as e:
                            st.error(f"Could not start cooking: {e}")

    # --------------------------------------------------
    # ACTIVE SESSION
    # --------------------------------------------------

    else:

        session = session_data["session"]
        session_id = session["id"]
        tasks = session_data["tasks"]
        recipe = get_recipe(session["recipe_id"])

        if not recipe:
            st.error("The recipe for this session could not be found.")
            if st.button("Return to recipes"):
                clear_cooking_session()

        else:

            scheduler = get_scheduler_state(session_id)

            status = session["status"]
            completed_count = scheduler["completed_count"]
            total_tasks = scheduler["total_tasks"]
            progress = scheduler["progress_percentage"]
            remaining_minutes = scheduler["estimated_remaining_minutes"]

            st.markdown(f"## 🍲 {recipe['name']}")
            st.caption(
                "Your cooking session · Follow the steps below "
                "at your own pace."
            )

            # ------------------------------------------
            # SESSION METRICS
            # ------------------------------------------

            col1, col2, col3 = st.columns(3)

            with col1:
                with st.container(border=True):
                    st.caption("⏱️ TIME REMAINING")
                    st.markdown(f"### {remaining_minutes} min")

            with col2:
                with st.container(border=True):
                    st.caption("✅ TASKS COMPLETED")
                    st.markdown(f"### {completed_count}/{total_tasks}")

            with col3:
                with st.container(border=True):
                    st.caption("📊 SESSION PROGRESS")
                    st.markdown(f"### {progress}%")

            st.progress(progress / 100 if total_tasks else 0)

            if status == "completed":
                st.success("🎉 Your dish is ready! Enjoy your meal.")

                if st.button("Start another recipe", type="primary"):
                    clear_cooking_session()

            else:

                # --------------------------------------
                # PAUSE / RESUME CONTROLS
                # --------------------------------------

                control1, control2 = st.columns(2)

                with control1:
                    if status == "paused":

                        if st.button(
                            "▶️ Resume Cooking",
                            use_container_width=True
                        ):
                            update_session_status(
                                session_id,
                                "in_progress"
                            )
                            st.rerun()

                    elif status == "in_progress":

                        if st.button(
                            "⏸️ Pause Cooking",
                            use_container_width=True
                        ):
                            update_session_status(
                                session_id,
                                "paused"
                            )
                            st.rerun()

                with control2:
                    if st.button(
                        "↩️ Exit Cooking Mode",
                        use_container_width=True
                    ):
                        clear_cooking_session()

                if status == "paused":
                    st.warning(
                        "Cooking is paused. Resume when you're ready."
                    )

                st.divider()

                # --------------------------------------
                # TASK GROUPS
                # --------------------------------------

                st.markdown("### 🥘 Your Cooking Plan")
                st.caption(
                    "Complete the available tasks to unlock the next steps."
                )

                execution_groups = scheduler["execution_groups"]

                task_lookup = {
                    task["id"]: task for task in tasks
                }

                ready_ids = {
                    task["id"]
                    for task in scheduler["ready_tasks"]
                }

                for group_index, group in enumerate(
                    execution_groups, 1
                ):

                    st.markdown(
                        f"#### 🍳 Step {group_index}"
                    )

                    if len(group) > 1:
                        st.caption(
                            "⚡ These tasks can be done in parallel."
                        )

                    for task_id in group:

                        task = task_lookup[task_id]

                        task_status = task["status"]
                        task_name = task["task_name"]
                        duration = task["duration_minutes"]

                        with st.container(border=True):

                            task_col, action_col = st.columns(
                                [3, 1]
                            )

                            with task_col:

                                if task_status == "completed":
                                    st.markdown(
                                        f"### ✅ {task_name}"
                                    )
                                    st.caption("COMPLETED")

                                elif task_status == "in_progress":
                                    st.markdown(
                                        f"### 🔥 {task_name}"
                                    )
                                    st.caption("CURRENTLY COOKING")

                                elif task_status == "skipped":
                                    st.markdown(
                                        f"### ⏭️ {task_name}"
                                    )
                                    st.caption("SKIPPED")

                                else:
                                    st.markdown(
                                        f"### ⬜ {task_name}"
                                    )
                                    st.caption("UP NEXT")

                                st.caption(
                                    f"⏱️ Estimated duration · {duration} minutes"
                                )

                                elapsed_seconds = get_task_elapsed_seconds(task)
                                estimated_seconds = int(duration or 0) * 60

                                is_running = (
                                    task_status == "in_progress"
                                    and status != "paused"
                                )

                                timer_html = f"""
                                <div style="
                                    background: #F0F4EC;
                                    border-radius: 10px;
                                    padding: 10px 14px;
                                    font-family: Arial, sans-serif;
                                    color: #344B3B;
                                ">
                                    <div id="timer" style="font-size: 21px; font-weight: 600;">
                                        00:00
                                    </div>
                                    <div id="timer-status" style="font-size: 12px;">
                                        Loading timer...
                                    </div>
                                </div>

                                <script>
                                (function() {{
                                    const initialElapsed = {elapsed_seconds};
                                    const estimated = {estimated_seconds};
                                    const running = {str(is_running).lower()};
                                    const paused = {str(status == "paused").lower()};

                                    const timer = document.getElementById("timer");
                                    const timerStatus = document.getElementById("timer-status");
                                    const startTime = Date.now();

                                    function formatTime(seconds) {{
                                        const minutes = Math.floor(seconds / 60);
                                        const remaining = seconds % 60;
                                        return String(minutes).padStart(2, "0")
                                            + ":" + String(remaining).padStart(2, "0");
                                    }}

                                    function updateTimer() {{
                                        let elapsed = initialElapsed;

                                        if (running) {{
                                            elapsed += Math.floor((Date.now() - startTime) / 1000);
                                        }}

                                        timer.textContent = formatTime(elapsed);

                                        if (elapsed > estimated) {{
                                            timerStatus.textContent =
                                                "⚠️ Over estimate by " + formatTime(elapsed - estimated);
                                            timerStatus.style.color = "#B45309";
                                        }} else {{
                                            timerStatus.textContent =
                                                (paused ? "⏸ Paused · " : "") +
                                                "Remaining: " + formatTime(estimated - elapsed);
                                        }}
                                    }}

                                    updateTimer();
                                    setInterval(updateTimer, 1000);
                                }})();
                                </script>
                                """

                                components.html(timer_html, height=75)

                                dependencies = task.get(
                                    "depends_on", []
                                )

                                if dependencies:
                                    dependency_names = [
                                        task_lookup[dep]["task_name"]
                                        for dep in dependencies
                                        if dep in task_lookup
                                    ]

                                    st.caption(
                                        "🔗 Requires completion of: "
                                        + ", ".join(dependency_names)
                                    )

                            with action_col:

                                if task_status == "completed":
                                    st.success("Done")

                                elif task_status == "in_progress":

                                    if status == "paused":
                                        st.info("Paused")
                                    else:

                                        if st.button(
                                            "+5 min",
                                            key=f"extend_{task_id}",
                                            use_container_width=True
                                        ):
                                            try:
                                                extend_task_estimate(task_id, 5)
                                                st.toast("Added 5 minutes to task estimate!")
                                                st.rerun()
                                            except Exception as e:
                                                st.error(str(e))

                                        if st.button(
                                            "Complete",
                                            key=f"complete_{task_id}",
                                            use_container_width=True
                                        ):
                                            try:
                                                complete_cooking_task(task_id)
                                                st.rerun()
                                            except Exception as e:
                                                st.error(str(e))

                                elif task_status == "pending":

                                    if task_id in ready_ids:

                                        if status == "paused":
                                            st.info("Paused")
                                        elif st.button(
                                            "Start",
                                            key=f"start_{task_id}",
                                            use_container_width=True
                                        ):
                                            try:
                                                start_cooking_task(task_id)
                                                st.rerun()
                                            except Exception as e:
                                                st.error(str(e))

                                    else:
                                        st.caption("🔒 Locked")

                    st.write("")

                # --------------------------------------
                # INSTRUCTIONS
                # --------------------------------------

                with st.expander("📖 Original recipe instructions"):

                    instructions = recipe.get(
                        "instructions", ""
                    )

                    if isinstance(instructions, str):
                        steps = [
                            line.strip()
                            for line in instructions.splitlines()
                            if line.strip()
                        ]
                    else:
                        steps = instructions or []

                    if steps:
                        for index, step in enumerate(steps, 1):
                            st.markdown(
                                f"**{index}.** {step}"
                            )
                    else:
                        st.info("No additional instructions available.")

                st.caption(
                    "💡 Tip: Complete tasks as you go. "
                    "KitchenMate will automatically unlock dependent tasks "
                    "and recalculate your remaining time."
                )


# ---------------- NUTRITION + FUTURE PAGES ----------------

else:

    if page == "Nutrition":

        import datetime

        from backend.database.db import get_connection

        from backend.services.weekly_nutrition_service import (
            get_nutrition_goals,
            save_nutrition_goals,
            get_weekly_nutrition,
        )

        nutrition_goals = get_nutrition_goals()

        st.title("🥗 Your Nutrition")
        st.caption(
            "A clearer picture of the nutrition in your planned meals."
        )
        st.divider()

        with st.container(border=True):
            st.markdown("**📅 Choose your nutrition date**")
            selected_date = st.date_input(
                "Select a date",
                value=datetime.date.today(),
                key="nutrition_selected_date",
                label_visibility="collapsed"
            )

        date_string = selected_date.isoformat()

        # --------------------------------------------------
        # LOAD MEALS AND THEIR NUTRITION
        # --------------------------------------------------

        with get_connection() as conn:

            meals = conn.execute("""
                SELECT
                    mpi.id AS meal_item_id,
                    mpi.meal_type,
                    mpi.servings AS planned_servings,
                    r.id AS recipe_id,
                    r.name AS recipe_name,
                    rn.total_calories,
                    rn.total_protein_g,
                    rn.total_carbs_g,
                    rn.total_fat_g,
                    rn.total_fiber_g,
                    rn.servings AS nutrition_servings

                FROM meal_plan_items mpi

                JOIN recipes r
                    ON r.id = mpi.recipe_id

                LEFT JOIN recipe_nutrition rn
                    ON rn.recipe_id = r.id

                WHERE mpi.meal_date = ?
                  AND mpi.meal_plan_id = (
                      SELECT id
                      FROM meal_plans
                      WHERE status = 'active'
                        AND start_date <= ?
                        AND end_date >= ?
                      ORDER BY id DESC
                      LIMIT 1
                  )

                ORDER BY
                    CASE LOWER(mpi.meal_type)
                        WHEN 'breakfast' THEN 1
                        WHEN 'lunch' THEN 2
                        WHEN 'dinner' THEN 3
                        ELSE 4
                    END,
                    r.name
            """, (
                date_string,
                date_string,
                date_string
            )).fetchall()

        meals = [dict(meal) for meal in meals]

        if not meals:

            st.info(
                "No meals found for this date in your latest active "
                "meal plan. Create or activate a meal plan first."
            )

        else:

            totals = {
                "calories": 0.0,
                "protein": 0.0,
                "carbs": 0.0,
                "fat": 0.0,
                "fiber": 0.0
            }

            meal_groups = {}

            missing_nutrition = []

            for meal in meals:

                meal_type = (meal["meal_type"] or "Other").title()

                if meal_type not in meal_groups:
                    meal_groups[meal_type] = {
                        "calories": 0.0,
                        "protein": 0.0,
                        "carbs": 0.0,
                        "fat": 0.0,
                        "fiber": 0.0,
                        "recipes": []
                    }

                if (
                    meal["total_calories"] is None
                    or not meal["nutrition_servings"]
                ):
                    missing_nutrition.append(meal["recipe_name"])
                    continue

                # Scale stored recipe nutrition to planned servings.
                factor = (
                    float(meal["planned_servings"])
                    / float(meal["nutrition_servings"])
                )

                values = {
                    "calories": meal["total_calories"] * factor,
                    "protein": meal["total_protein_g"] * factor,
                    "carbs": meal["total_carbs_g"] * factor,
                    "fat": meal["total_fat_g"] * factor,
                    "fiber": meal["total_fiber_g"] * factor
                }

                for key, value in values.items():
                    totals[key] += value
                    meal_groups[meal_type][key] += value

                meal_groups[meal_type]["recipes"].append({
                    "name": meal["recipe_name"],
                    "servings": meal["planned_servings"],
                    **values
                })

            # --------------------------------------------------
            # DAILY TOTALS
            # --------------------------------------------------

            st.subheader("Today's nutrition")
            st.caption("Your estimated intake from the selected day's meal plan.")

            metric_data = [
                ("🔥 Calories", f"{totals['calories']:.0f}", "kcal"),
                ("💪 Protein", f"{totals['protein']:.1f}", "g"),
                ("🌾 Carbs", f"{totals['carbs']:.1f}", "g"),
                ("🥑 Fat", f"{totals['fat']:.1f}", "g"),
                ("🌿 Fibre", f"{totals['fiber']:.1f}", "g")
            ]

            metric_columns = st.columns(5, gap="small")

            for column, (label, value, unit) in zip(
                metric_columns, metric_data
            ):
                with column:
                    with st.container(border=True):
                        st.markdown(
                            f"<div style='height:24px; font-size:14px; "
                            f"font-weight:600; white-space:nowrap;'>"
                            f"{label}</div>",
                            unsafe_allow_html=True
                        )

                        st.markdown(
                            f"<div style='height:48px; display:flex; "
                            f"align-items:center; font-size:28px; "
                            f"font-weight:700;'>{value}</div>",
                            unsafe_allow_html=True
                        )

                        st.markdown(
                            f"<div style='height:20px; font-size:13px; "
                            f"color:#718071;'>{unit}</div>",
                            unsafe_allow_html=True
                        )

            st.divider()

            # --------------------------------------------------
            # DAILY GOALS
            # --------------------------------------------------

            st.subheader("🎯 Your daily goals")
            st.caption(
                "Set personal tracking targets and see how your planned meals compare. "
                "These are estimates, not medical advice."
            )

            goal_columns = st.columns(3)

            calorie_goal = goal_columns[0].number_input(
                "Calories (kcal)",
                min_value=500,
                max_value=5000,
                value=int(nutrition_goals['calories']),
                step=100,
                key="nutrition_calorie_goal"
            )

            protein_goal = goal_columns[1].number_input(
                "Protein (g)",
                min_value=10,
                max_value=250,
                value=int(nutrition_goals['protein']),
                step=5,
                key="nutrition_protein_goal"
            )

            fiber_goal = goal_columns[2].number_input(
                "Fibre (g)",
                min_value=5,
                max_value=100,
                value=int(nutrition_goals['fiber']),
                step=5,
                key="nutrition_fiber_goal"
            )

            with st.container(border=True):
                if st.button(
                    "💾 Save nutrition goals",
                    type="primary",
                    use_container_width=True
                ):
                    save_nutrition_goals(
                        calorie_goal,
                        protein_goal,
                        fiber_goal
                    )
                    st.success("Nutrition goals saved!")

            goals = [
                ("Calories", totals["calories"], calorie_goal, "kcal"),
                ("Protein", totals["protein"], protein_goal, "g"),
                ("Fibre", totals["fiber"], fiber_goal, "g")
            ]

            for label, actual, goal, unit in goals:

                percentage = actual / goal if goal else 0

                with st.container(border=True):
                    st.markdown(
                        f"**{label}**"
                    )
                    st.markdown(
                        f"### {actual:.1f} / {goal:.0f} {unit}"
                    )
                    st.progress(min(percentage, 1.0))
                    st.caption(
                        f"{percentage * 100:.0f}% of goal"
                        + (
                            " · Goal reached!"
                            if percentage >= 1
                            else f" · {max(goal - actual, 0):.1f} {unit} remaining"
                        )
                    )

            st.divider()

            # --------------------------------------------------
            # MEAL-WISE BREAKDOWN
            # --------------------------------------------------

            st.subheader("🍽️ Nutrition by meal")
            st.caption("Compare your breakfast, lunch and dinner nutrition.")

            meal_columns = st.columns(3)

            for index, (meal_type, group) in enumerate(meal_groups.items()):

                if index >= 3:
                    break

                with meal_columns[index]:

                    # Compact card with a consistent structure
                    with st.container(border=True):

                        meal_icon = {
                            "breakfast": "🌅",
                            "lunch": "☀️",
                            "dinner": "🌙"
                        }.get(meal_type.lower(), "🍽️")

                        st.markdown(
                            f"**{meal_icon} {meal_type.title()}**"
                        )

                        st.metric(
                            "Total calories",
                            f"{group['calories']:.0f} kcal"
                        )

                        st.caption(
                            f"💪 Protein: {group['protein']:.1f} g"
                        )
                        st.caption(
                            f"🌾 Carbs: {group['carbs']:.1f} g"
                        )
                        st.caption(
                            f"🥑 Fat: {group['fat']:.1f} g"
                        )
                        st.caption(
                            f"🌿 Fibre: {group['fiber']:.1f} g"
                        )

                    # Recipe details stay outside the summary card
                    with st.expander("View recipes"):

                        for recipe in group["recipes"]:

                            st.markdown(
                                f"**{recipe['name']}** "
                                f"({recipe['servings']} servings)"
                            )

                            st.caption(
                                f"{recipe['calories']:.0f} kcal · "
                                f"Protein {recipe['protein']:.1f} g · "
                                f"Carbs {recipe['carbs']:.1f} g · "
                                f"Fat {recipe['fat']:.1f} g · "
                                f"Fibre {recipe['fiber']:.1f} g"
                            )

                        st.markdown(
                            f"**Meal total:** "
                            f"{group['calories']:.0f} kcal · "
                            f"Protein {group['protein']:.1f} g · "
                            f"Carbs {group['carbs']:.1f} g · "
                            f"Fat {group['fat']:.1f} g · "
                            f"Fibre {group['fiber']:.1f} g"
                        )

            if missing_nutrition:
                st.warning(
                    "Nutrition data is unavailable for: "
                    + ", ".join(sorted(set(missing_nutrition)))
                )

            st.divider()

            # --------------------------------------------------
            # WEEKLY NUTRITION INSIGHTS
            # --------------------------------------------------

            st.divider()
            st.subheader("📊 Your weekly overview")
            st.caption(
                "See how your planned meals add up across the week."
            )

            week_start = (
                selected_date
                - datetime.timedelta(days=selected_date.weekday())
            )

            weekly = get_weekly_nutrition(week_start)

            st.caption(
                f"{weekly['start_date'].strftime('%d %b')} – "
                f"{weekly['end_date'].strftime('%d %b %Y')}"
            )

            weekly_metric_data = [
                ("🔥 Weekly calories", f"{weekly['totals']['calories']:.0f}", "kcal"),
                ("📅 Daily average", f"{weekly['averages']['calories']:.0f}", "kcal"),
                ("🍽️ Planned days", f"{weekly['planned_days']} / 7", "days")
            ]

            weekly_cols = st.columns(3)

            for column, (label, value, unit) in zip(
                weekly_cols, weekly_metric_data
            ):
                with column:
                    with st.container(border=True):
                        st.caption(label)
                        st.markdown(f"### {value}")
                        st.caption(unit)

            macro_data = [
                ("💪 Protein", f"{weekly['totals']['protein']:.1f}", "g"),
                ("🌾 Carbs", f"{weekly['totals']['carbs']:.1f}", "g"),
                ("🌿 Fibre", f"{weekly['totals']['fiber']:.1f}", "g")
            ]

            macro_cols = st.columns(3)

            for column, (label, value, unit) in zip(
                macro_cols, macro_data
            ):
                with column:
                    with st.container(border=True):
                        st.caption(label)
                        st.markdown(f"### {value}")
                        st.caption(unit)

            st.markdown("**Daily calorie breakdown**")

            weekly_table = []

            for day in weekly["days"]:
                weekly_table.append({
                    "Day": day["date"].strftime("%a, %d %b"),
                    "Meals": day["meals"],
                    "Calories (kcal)": round(day["calories"]),
                    "Protein (g)": round(day["protein"], 1),
                    "Fibre (g)": round(day["fiber"], 1),
                })

            with st.container(border=True):
                st.dataframe(
                    weekly_table,
                    use_container_width=True,
                    hide_index=True
                )

            st.markdown("**Weekly goal progress**")

            weekly_goals = [
                (
                    "Calories",
                    weekly["averages"]["calories"],
                    nutrition_goals["calories"],
                    "kcal"
                ),
                (
                    "Protein",
                    weekly["averages"]["protein"],
                    nutrition_goals["protein"],
                    "g"
                ),
                (
                    "Fibre",
                    weekly["averages"]["fiber"],
                    nutrition_goals["fiber"],
                    "g"
                )
            ]

            for label, actual, goal, unit in weekly_goals:
                percentage = actual / goal if goal else 0

                with st.container(border=True):
                    st.markdown(
                        f"**Average daily {label.lower()}**"
                    )
                    st.markdown(
                        f"### {actual:.1f} / {goal:.0f} {unit}"
                    )
                    st.progress(min(percentage, 1.0))
                    st.caption(
                        f"{percentage * 100:.0f}% of daily target "
                        "on average across days with planned meals"
                    )

            if weekly["missing"]:
                st.warning(
                    f"Nutrition data is missing for "
                    f"{weekly['missing']} planned meal(s)."
                )

            st.caption(
                "Nutrition values are estimates based on the ingredient "
                "nutrition database and planned serving sizes. Actual values "
                "vary with ingredients, brands and cooking methods."
            )

    elif page == "Kitchen AI":

        st.markdown(
            """
            <div class="km-page-hero">
                <div class="km-eyebrow">YOUR PERSONAL AI CHEF</div>
                <h1>Kitchen AI 👩‍🍳</h1>
                <p>
                    Your kitchen assistant is ready.
                    Discover recipes, reduce food waste and plan
                    delicious meals with what you already have.
                </p>
                <div class="km-tag">
                    🌿 Powered by your pantry and recipe collection
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        # Initialize conversation history
        if "kitchen_ai_messages" not in st.session_state:
            st.session_state.kitchen_ai_messages = []

        if "kitchen_ai_pending" not in st.session_state:
            st.session_state.kitchen_ai_pending = None

        # Suggested prompts
        st.markdown("### ✨ Start with a question")
        st.caption(
            "Choose a suggestion or type your own question below."
        )

        prompt_cols = st.columns(3)

        suggested_prompts = [
            "What can I cook right now?",
            "Which ingredients are expiring?",
            "What recipes match my kitchen?"
        ]

        prompt_labels = [
            "🍳 Find something to cook",
            "⏳ Check expiring ingredients",
            "🥗 Explore pantry matches"
        ]

        for index, (col, suggested) in enumerate(
            zip(prompt_cols, suggested_prompts)
        ):
            with col:
                with st.container(border=True):
                    st.caption("SUGGESTED QUESTION")
                    if st.button(
                        prompt_labels[index],
                        use_container_width=True,
                        key="suggest_" + str(index)
                    ):
                        st.session_state.kitchen_ai_pending = suggested
                        st.rerun()

        st.divider()

        # Clear conversation
        header_col, clear_col = st.columns([5, 1])

        with header_col:
            st.markdown("### 💬 Your conversation")
            st.caption("Chat with your kitchen assistant.")

        with clear_col:
            if st.button("Clear chat", key="clear_kitchen_chat"):
                st.session_state.kitchen_ai_messages = []
                st.session_state.kitchen_ai_pending = None
                st.rerun()

        # Accept either a suggested prompt or typed question
        # Track whether an AI request is currently being processed
        if "kitchen_ai_processing" not in st.session_state:
            st.session_state.kitchen_ai_processing = False

        typed_question = st.chat_input(
            "Ask KitchenMate anything about your kitchen..."
        )

        question = (
            st.session_state.kitchen_ai_pending
            or typed_question
        )


        # Process only when no other request is active
        if question:

            st.session_state.kitchen_ai_processing = True
            st.session_state.kitchen_ai_pending = None

            st.session_state.kitchen_ai_messages.append({
                "role": "user",
                "content": question
            })

            try:
                with st.spinner(
                    "👩‍🍳 KitchenMate is checking your kitchen..."
                ):
                    result = ask_kitchenmate(question)

                    answer = result["answer"]

                    if isinstance(answer, list):
                        answer = "\\n".join(
                            str(part.get("text", part))
                            if isinstance(part, dict)
                            else str(part)
                            for part in answer
                        )

                    question_lower = question.lower()

                    recipe_intent = any(
                        phrase in question_lower
                        for phrase in [
                            "recipe",
                            "what can i cook",
                            "what should i cook",
                            "what can i make",
                            "suggest a meal",
                            "meal idea",
                            "what can i prepare"
                        ]
                    )

                    recipe_matches = (
                        get_recipe_matches()[:3]
                        if recipe_intent
                        else []
                    )

                    st.session_state.kitchen_ai_messages.append({
                        "role": "assistant",
                        "content": str(answer),
                        "tools": result.get("tools_used", []),
                        "recipe_matches": recipe_matches,
                        "error": False
                    })

            except Exception as error:
                st.session_state.kitchen_ai_messages.append({
                    "role": "assistant",
                    "content": (
                        "I ran into a problem while processing your "
                        "request. Please try again in a moment. "
                        "Your kitchen data has not been changed."
                    ),
                    "tools": [],
                    "error": True,
                    "technical_error": str(error)
                })

            finally:
                # Always release the processing guard
                st.session_state.kitchen_ai_processing = False

        # Render conversation history
        for index, message in enumerate(
            st.session_state.kitchen_ai_messages
        ):

            with st.chat_message(message["role"]):

                if message["role"] == "assistant" and message.get("error"):
                    st.error(message["content"])

                    technical_error = message.get("technical_error")

                    if technical_error:
                        with st.expander("Technical details"):
                            st.code(technical_error)
                else:
                    st.markdown(message["content"])

                # Actionable recipe cards
                recipe_cards = message.get("recipe_matches", [])

                if message["role"] == "assistant" and recipe_cards:

                    st.markdown("#### 🍲 Recipes matched to your kitchen")
                    st.caption(
                        "Suggestions based on the ingredients currently in your pantry."
                    )

                    for recipe in recipe_cards:

                        with st.container(border=True):

                            percentage = float(
                                recipe.get("match_percentage", 0)
                            )
                            percentage = max(0, min(100, percentage))

                            available = recipe.get(
                                "available_ingredients", []
                            )
                            missing = recipe.get(
                                "missing_ingredients", []
                            )

                            available_names = [
                                item.get("ingredient_name", "Ingredient")
                                for item in available
                            ]

                            missing_names = [
                                item.get("ingredient_name", "Ingredient")
                                for item in missing
                            ]

                            # Recipe heading and cooking details
                            st.markdown(f"### {recipe['name']}")

                            detail_col1, detail_col2, detail_col3 = (
                                st.columns(3)
                            )

                            detail_col1.caption(
                                f"🍽️ {recipe.get('cuisine') or 'Indian'}"
                            )
                            detail_col2.caption(
                                f"⏱️ {recipe.get('total_time', '—')} min"
                            )
                            detail_col3.caption(
                                f"👥 {recipe.get('servings', '—')} servings"
                            )

                            # Match indicator
                            match_col, status_col = st.columns([2, 1])

                            with match_col:
                                st.markdown(
                                    f"**Pantry match: {percentage:.0f}%**"
                                )
                                st.progress(percentage / 100)

                            with status_col:
                                if recipe.get("can_cook_now"):
                                    st.success("✅ Ready to cook")
                                else:
                                    st.warning("🛒 Needs ingredients")

                            st.divider()

                            # Available ingredients
                            if available_names:
                                st.markdown(
                                    f"**✅ In your kitchen ({len(available_names)})**"
                                )
                                st.write(", ".join(available_names))
                            else:
                                st.caption(
                                    "No required ingredients currently matched."
                                )

                            # Missing ingredients
                            if missing_names:
                                st.markdown(
                                    f"**🛒 Still needed ({len(missing_names)})**"
                                )
                                st.write(", ".join(missing_names))
                            else:
                                st.caption(
                                    "🎉 You have all the required ingredients!"
                                )

                            st.button(
                                "View recipe in Discover Recipes →",
                                key=(
                                    f"ai_recipe_{index}_"
                                    f"{recipe['id']}"
                                ),
                                use_container_width=True,
                                on_click=_open_recipe_from_ai,
                                args=(recipe["name"],)
                            )

                tools_used = message.get("tools", [])

                if tools_used:
                    with st.expander(
                        f"🔧 Tools used ({len(tools_used)})"
                    ):
                        for tool_name in tools_used:
                            st.write("•", tool_name)

        if not st.session_state.kitchen_ai_messages:
            with st.container(border=True):
                st.markdown("### 👩‍🍳 Welcome to your AI kitchen!")
                st.write(
                    "I can help you discover recipes, check your pantry, "
                    "reduce food waste and decide what to cook."
                )
                st.caption(
                    "Choose a suggested question above or ask me anything "
                    "using the chat box below."
                )

    else:

        st.title(page)
        st.info("Coming soon!")
