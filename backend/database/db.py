
import sqlite3
from backend.config import DATABASE_PATH, DATABASE_URL

def get_connection():
    # Use PostgreSQL only when DATABASE_URL is configured.
    if DATABASE_URL:
        from backend.database.postgres_compat import connect_postgres
        return connect_postgres(DATABASE_URL)

    # Existing Colab/SQLite behavior remains the default.
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    return conn


def initialize_database():
    if DATABASE_URL:
        from backend.database.postgres_schema import initialize_postgres_schema

        with get_connection() as conn:
            initialize_postgres_schema(conn)

        return True

    with get_connection() as conn:

        conn.executescript("""
        CREATE TABLE IF NOT EXISTS ingredients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            quantity REAL NOT NULL DEFAULT 0,
            unit TEXT NOT NULL DEFAULT 'g',
            category TEXT,
            expiry_date TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS recipes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            cuisine TEXT,
            prep_time INTEGER,
            cook_time INTEGER,
            servings INTEGER DEFAULT 2,
            instructions TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS recipe_ingredients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recipe_id INTEGER NOT NULL,
            ingredient_name TEXT NOT NULL,
            quantity REAL NOT NULL,
            unit TEXT NOT NULL,
            FOREIGN KEY(recipe_id) REFERENCES recipes(id)
                ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS meal_plans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            start_date TEXT NOT NULL,
            end_date TEXT NOT NULL,
            status TEXT DEFAULT 'active',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS meal_plan_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            meal_plan_id INTEGER NOT NULL,
            meal_date TEXT NOT NULL,
            meal_type TEXT NOT NULL,
            recipe_id INTEGER,
            servings INTEGER DEFAULT 2,
            FOREIGN KEY(meal_plan_id) REFERENCES meal_plans(id)
                ON DELETE CASCADE,
            FOREIGN KEY(recipe_id) REFERENCES recipes(id)
                ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS cooking_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recipe_id INTEGER,
            status TEXT DEFAULT 'planned',
            current_step INTEGER DEFAULT 0,
            started_at TEXT,
            completed_at TEXT,
            FOREIGN KEY(recipe_id) REFERENCES recipes(id)
                ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS cooking_tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            task_name TEXT NOT NULL,
            duration_minutes INTEGER,
            status TEXT DEFAULT 'pending',
            depends_on TEXT,
            FOREIGN KEY(session_id) REFERENCES cooking_sessions(id)
                ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS user_preferences (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        """)


    # Safe migrations for existing databases
    with get_connection() as conn:
        columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(cooking_tasks)"
            ).fetchall()
        }

        migrations = {
            "started_at": "TEXT",
            "completed_at": "TEXT",
            "elapsed_seconds": "INTEGER NOT NULL DEFAULT 0",
            "paused_at": "TEXT",
        }

        for column, definition in migrations.items():
            if column not in columns:
                conn.execute(
                    f"ALTER TABLE cooking_tasks "
                    f"ADD COLUMN {column} {definition}"
                )

    return True
