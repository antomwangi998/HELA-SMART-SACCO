# HELA Smart Sacco API

This is the new, independent FastAPI backend. It is designed to serve both the Vercel web portal and the Kivy Android application.

## Local development

Run these commands from the backend directory:

    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    uvicorn app.main:app --reload

On Windows, activate the environment with .venv\\Scripts\\activate.

The API will be available at http://127.0.0.1:8000. Interactive API documentation is at /docs.

Without DATABASE_URL, local development uses a SQLite file named hela_dev.db in this directory. Production should use a managed PostgreSQL database.

## Render configuration

Create a new Render Web Service using this repository:

- Root Directory: backend
- Runtime: Python
- Build Command: pip install -r requirements.txt
- Start Command: uvicorn app.main:app --host 0.0.0.0 --port $PORT

Add these environment variables:

- APP_ENV=production
- DATABASE_URL: the Internal Database URL from the Render PostgreSQL database
- CORS_ORIGINS: comma-separated exact origins for the Vercel portal and any custom frontend domain

Do not commit production database URLs, passwords, JWT secrets, or API keys.

## Current scope

The initial foundation provides application startup, CORS configuration, and API/database health checks. Authentication, database models, migrations, and business endpoints will be added in separate, testable steps. Database tables are deliberately not created automatically at application startup; schema changes will be managed with migrations.
