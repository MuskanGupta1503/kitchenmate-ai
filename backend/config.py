
import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]

load_dotenv(PROJECT_ROOT / ".env")

DATABASE_PATH = Path("/content/data/kitchenmate.db")

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

APP_NAME = "KitchenMate AI"
DEFAULT_SERVINGS = 2
DEFAULT_COOKING_TIME = 40

MAX_AGENT_ITERATIONS = 8
