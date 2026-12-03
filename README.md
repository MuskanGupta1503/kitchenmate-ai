# KitchenMate AI

An AI-powered cooking assistant that helps users manage kitchen inventory, discover recipes, plan meals, and organize cooking workflows.

Built using **Python, Streamlit, LangGraph, LangChain, Groq, PostgreSQL, and SQLite**.
[GitHub Repository](https://github.com/MuskanGupta1503/kitchenmate-ai) · [Live Application](https://kitchenmate-ai-9by5ifqelrfapxrjezghxt.streamlit.app/)

## Application Screenshots

### Dashboard
![Dashboard](screenshots/Dashboard.png)
![Dashboard 1](screenshots/Dashboard1.png)
![Dashboard 2](screenshots/dashboard2.png)

### My Kitchen
![My Kitchen](screenshots/Mykitchen.png)
![My Kitchen 2](screenshots/MyKitchen2.png)

### Discover Recipes
![Discover Recipes](screenshots/Discoverrecepie.png)

### Meal Planner
![Meal Planner](screenshots/MealPlanner.png)

### Cooking Mode
![Cooking Mode](screenshots/CookingMode.png)

### Nutrition
![Nutrition](screenshots/Nutrition.png)
![Nutrition 2](screenshots/Nutrition2.png)

### Kitchen AI
![Kitchen AI](screenshots/KitchenAI.png)
![Kitchen AI 1](screenshots/KitchenAI1.png)
![Kitchen AI 2](screenshots/KitchenAI2.png)


## Key Features

- **Kitchen inventory:** Track ingredients and quantities, monitor low-stock items, and identify ingredients nearing expiry.
- **AI recipe discovery:** Explore vegetarian recipes, search and filter options, and find recipes based on available ingredients.
- **Weekly meal planner:** Plan meals across 21 weekly slots, apply variety constraints, and maintain a shopping checklist.
- **Cooking mode:** Organize preparation into dependency-aware tasks, identify parallel work, calculate the critical path, and manage cooking timers.
- **Nutrition dashboard:** View ingredient and recipe nutrition information and track daily and weekly nutrition goals.
- **Kitchen AI assistant:** Uses LangGraph and Groq to answer kitchen-related questions and invoke application tools for inventory, recipes, expiry tracking, and low-stock queries.
- **Persistent storage:** Supports local SQLite and production PostgreSQL storage.

## System Architecture

```mermaid
flowchart TD
    A[User] --> B[Streamlit Application]
    B --> C[Application Services]
    C --> D[(Database)]
    D --> E[SQLite - Local]
    D --> F[Neon PostgreSQL - Production]
    B --> G[Kitchen AI]
    G --> H[LangGraph Workflow]
    H --> I[Groq LLM]
    H --> J[Application Tools]
    J --> C
```

## Technology Stack

| Component | Technology |
|---|---|
| Language | Python |
| Frontend | Streamlit |
| LLM | Groq (`openai/gpt-oss-120b`) |
| Agent Orchestration | LangGraph |
| AI Framework | LangChain |
| Production Database | Neon PostgreSQL |
| Local Database | SQLite |
| Database Driver | Psycopg 3 |
| Data Processing | Pandas |
| Testing | Pytest |
| Deployment | Streamlit Community Cloud |
| Version Control | Git, GitHub |

## Database Design

- Uses a relational schema comprising **12 tables** for kitchen inventory, recipes, meal planning, cooking sessions, and related application data.
- Supports SQLite for local development and Neon PostgreSQL for production.
- Migrated **174 existing records** from SQLite to PostgreSQL while preserving record IDs and relationships.
- Uses a shared database access layer to support both database configurations.

## Running Locally

Clone the repository:

```bash
git clone https://github.com/MuskanGupta1503/kitchenmate-ai.git
cd kitchenmate-ai
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure the required environment variables:

```bash
APP_ENV=development
GROQ_API_KEY=your_groq_api_key
# Optional: DATABASE_URL for PostgreSQL
```

When PostgreSQL is not configured, the application uses its local SQLite database.

Start the application:

```bash
streamlit run app.py
```

## Deployment

The application is deployed on Streamlit Community Cloud.

Configure the following values in the application's deployment secrets:

```toml
APP_ENV = "production"
DATABASE_URL = "your_neon_postgresql_connection_string"
GROQ_API_KEY = "your_groq_api_key"
```

The production configuration uses Neon PostgreSQL for persistent storage and Groq for AI-powered functionality.

## Testing

Run the automated test suite:

```bash
pytest -q
```

Project verification included targeted automated tests and manual regression checks covering:

- Inventory and recipe workflows
- Meal planning and shopping checklist
- Cooking sessions, task dependencies, and timers
- Kitchen AI tools and end-to-end queries
- Database schema, migration, relationships, and transactions
- Production PostgreSQL and Groq integration

## Current Limitations

- User authentication and multi-user data isolation are not implemented.
- Recipe and nutrition coverage can be expanded.
- Personalized recommendations and ingredient substitutions are future improvements.
- Automated CI/CD, production monitoring, and backup workflows remain future work.

## Future Improvements

- Add authentication and per-user data isolation.
- Expand recipe coverage and personalized meal recommendations.
- Improve ingredient substitution and nutrition planning.
- Add CI/CD pipelines and broader automated regression coverage.
- Introduce database backup and production monitoring workflows.

## Author

**Muskan Gupta**

[GitHub](https://github.com/MuskanGupta1503)
