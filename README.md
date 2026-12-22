# HELA Smart Sacco

HELA is a Kenyan SACCO management platform with an Android/Kivy client, a web portal, a public marketing website and a shared FastAPI backend.

## Repository layout

- `backend/` — central FastAPI API, authentication, domain models, financial operations, general ledger, M-Pesa integration and database setup scripts.
- `public-site/` — independent static public website for HELA.
- Root Python modules — existing Kivy Android application. These are being retained while mobile features are connected to the central API.
- `index.html` — existing web portal entry point used by the current Vercel deployment.
- `.github/workflows/` — backend checks and Android APK build automation.

The old Kivy database layer is deliberately not being replaced or moved during the backend rebuild. It remains the mobile app's local/offline store until a controlled synchronization migration is ready.

## Backend development

See [backend/README.md](backend/README.md) for setup, environment variables, database initialization, API endpoints and Render deployment.

Quick start:

    cd backend
    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    uvicorn app.main:app --reload

Open `http://127.0.0.1:8000/docs` for the API documentation.

## Android development

Install Buildozer and follow the Android build instructions for your operating system. The repository workflow builds a debug APK from `buildozer.spec`.

The APK build intentionally excludes the FastAPI backend and public website from the Android package.

## Deployment plan

- **Render:** deploy the API as a Python Web Service with Root Directory `backend`; use managed PostgreSQL and production secrets.
- **Vercel:** keep the existing web portal deployment separate; set `window.HELA_API_BASE_URL` in `api-config.js` to the Render API URL and allow the Vercel origin in backend `CORS_ORIGINS`.
- **Android:** use the same API for authenticated online operations, retaining local SQLite for offline functionality.
- **Public website:** keep `public-site/` independent from the API and portal.

## Financial safety

Financial amounts are integer minor units (KES 100.00 = 10000). Financial postings update the member subledger and create balanced general-ledger journals in the same database transaction. Idempotency keys protect against duplicate requests. Never use production money or member data until the SACCO's accounting policies, KYC process, payment settlement, backups, access controls and operational procedures have been reviewed and tested.
