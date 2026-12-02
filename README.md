# KitchenMate AI

AI-powered kitchen assistant for managing ingredients, discovering vegetarian recipes, planning meals, and organizing cooking workflows.

Live Demo: https://kitchenmate-ai-9by5ifqelrfapxrjezghxt.streamlit.app/

GitHub: https://github.com/MuskanGupta1503/kitchenmate-ai

## Features

### Kitchen Inventory
- Add, update, and delete ingredients.
- Track quantities and units.
- Identify low-stock ingredients.
- Track ingredients approaching expiry.

### AI Recipe Discovery
- Browse and search vegetarian recipes.
- Filter recipes.
- Check recipe compatibility with available ingredients.
- Discover recipes using existing kitchen inventory.

### Weekly Meal Planner
- Generate weekly plans covering 21 meal slots.
- Encourage meal variety.
- Avoid duplicate meals on the same day.
- Save and retrieve meal plans.
- Generate shopping lists.
- Persist shopping checklist progress.

### Cooking Mode
- Break recipes into individual cooking tasks.
- Define task dependencies.
- Identify parallel tasks.
- Calculate critical paths.
- Track task completion.
- Pause and resume cooking sessions.
- Extend timers.
- Persist cooking progress.

### Nutrition Dashboard
- View ingredient and recipe nutrition.
- Track daily and weekly nutrition summaries.
- Set nutrition goals.

### Kitchen AI
An AI assistant powered by LangGraph and Groq.

Capabilities:
- Answer questions about kitchen inventory.
- Suggest recipes based on available ingredients.
- Search recipes.
- Identify low-stock ingredients.
- Find ingredients approaching expiry.
- Handle compound kitchen queries.

The assistant uses application tools to retrieve actual kitchen data rather than relying exclusively on the language model's general knowledge.

## Architecture

The application follows a layered architecture:

1. Streamlit provides the user interface.
2. LangGraph coordinates AI workflows.
3. Groq provides LLM inference using openai/gpt-oss-120b.
4. Application tools retrieve inventory, recipe, expiry, and stock information.
5. Backend services implement business logic.
6. PostgreSQL provides production persistence, while SQLite supports local development.

Application flow:

User -> Streamlit UI -> Backend Services -> Database

AI request flow:

User -> Kitchen AI -> LangGraph -> Groq LLM -> Application Tools -> Backend Services -> Database

## Technology Stack

| Component | Technology |
|---|---|
| Language | Python |
| Frontend | Streamlit |
| AI orchestration | LangGraph |
| LLM integration | LangChain |
| LLM provider | Groq |
| Model | openai/gpt-oss-120b |
| Production database | PostgreSQL |
| Database hosting | Neon |
| PostgreSQL driver | Psycopg 3 |
| Local database | SQLite |
| Data processing | Pandas |

## Database Design

The application uses 12 relational tables:

- ingredients
- recipes
- ingredient_nutrition
- recipe_nutrition
- recipe_ingredients
- recipe_meal_types
- meal_plans
- meal_plan_items
- cooking_sessions
- cooking_tasks
- shopping_list_checks
- user_preferences

### Database Strategy

- SQLite supports local development.
- Neon PostgreSQL provides production persistence.
- A PostgreSQL compatibility adapter supports existing database access patterns.
- The initial migration transferred 174 records across 12 tables while preserving IDs and relationships.

## Local Setup

Clone the repository:

    git clone https://github.com/MuskanGupta1503/kitchenmate-ai.git
    cd kitchenmate-ai

Create a virtual environment:

    python -m venv .venv

Activate it:

    source .venv/bin/activate

Install dependencies:

    pip install -r requirements.txt

Configure your Groq API key using an environment variable:

    GROQ_API_KEY=your-groq-api-key

For local development, SQLite is used when DATABASE_URL is not configured.

To use PostgreSQL, configure DATABASE_URL with your PostgreSQL connection string.

Start the application:

    streamlit run app.py

Open http://localhost:8501 in your browser.

## Deployment

The application uses:

- Streamlit Community Cloud for hosting.
- Neon for managed PostgreSQL.
- GitHub for source control and deployment.
- Groq for LLM inference.

Configure these secrets in Streamlit Community Cloud under Manage app -> Settings -> Secrets:

    APP_ENV = "production"
    DATABASE_URL = "your-neon-postgresql-connection-string"
    GROQ_API_KEY = "your-groq-api-key"

Never commit API keys or database credentials to GitHub.

## Engineering Highlights

- Tool-based AI architecture for retrieving application data.
- LangGraph-based AI orchestration.
- Relational database design with 12 tables.
- Persistent meal plans, shopping checklists, and cooking sessions.
- Dependency-aware cooking task scheduling.
- Parallel task identification and critical-path calculation.
- SQLite and PostgreSQL compatibility.
- Production configuration using Streamlit Secrets.
- Database migration preserving IDs and relationships.

## Verification

Manually verified:

- Inventory read and write operations.
- Recipe creation, retrieval, and deletion.
- Meal-plan creation and shopping-list updates.
- Cooking-session and task operations.
- Kitchen AI tool invocation.
- PostgreSQL schema creation.
- Database migration and record verification.
- Database relationships and transaction behavior.
- Deployed application connectivity to PostgreSQL and Groq.

## Future Improvements

- User authentication and user-specific kitchen data.
- Expanded recipe and nutrition coverage.
- Ingredient substitution recommendations.
- Personalized meal recommendations.
- Automated integration testing and CI/CD.
- Database backup and monitoring.
- Advanced cooking-time optimization.

## Author

Muskan Gupta

GitHub: https://github.com/MuskanGupta1503
