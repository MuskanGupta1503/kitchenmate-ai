
import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]

load_dotenv(PROJECT_ROOT / ".env")

DATABASE_PATH = Path("/content/data/kitchenmate.db")

def get_setting(name):
    """Read configuration from environment or Streamlit Cloud Secrets."""
    value = os.getenv(name)
    if value:
        return value

    try:
        import streamlit as st
        return st.secrets.get(name)
    except Exception:
        return None


DATABASE_URL = get_setting("DATABASE_URL")

GROQ_API_KEY = get_setting("GROQ_API_KEY")

APP_NAME = "KitchenMate AI"
DEFAULT_SERVINGS = 2
DEFAULT_COOKING_TIME = 40

MAX_AGENT_ITERATIONS = 8
