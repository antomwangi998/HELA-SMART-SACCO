# HELA Smart Sacco

HELA is a Kenyan SACCO management platform with a native Kotlin Android client, a web portal, a public marketing website and a shared FastAPI backend.

## Repository layout

- `backend/` — central FastAPI API, authentication, domain models, financial operations, general ledger, M-Pesa integration and database setup scripts.
- `web/` — independent static public website for HELA.
- `mobile/` — Kotlin, Jetpack Compose and Material 3 Android application.
- `index.html` — existing web portal entry point used by the current Vercel deployment.
- `.github/workflows/` — backend checks and Android APK build automation.

The Android client uses the central API for SACCO data and operations and stores only the encrypted authentication token locally. Available screens are based on the authenticated user's backend role; the API remains authoritative for permissions, branch scope, validation and financial postings.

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

Open `mobile/` in Android Studio or build from the command line with `cd mobile && ./gradlew assembleDebug`. Configure `API_BASE_URL` in `mobile/app/build.gradle.kts` for a different backend deployment.

The Android client includes member balances, statements, M-Pesa deposits and payment status, loan applications and schedules, investment accounts, KYC workflows, member and account servicing, teller deposits/withdrawals/transfers, loan review/disbursement/repayment, product and branch setup, and trial-balance review. Glass-style translucent Material 3 surfaces sit over a green gradient; the backend enforces each operation's authorization.

The GitHub Actions workflow builds and uploads `mobile/app/build/outputs/apk/debug/app-debug.apk`. The FastAPI backend and public website are not packaged into the APK.

## Deployment plan

- **Render:** deploy the API as a Python Web Service with Root Directory `backend`; use managed PostgreSQL and production secrets.
- **Vercel:** keep the existing web portal deployment separate; set `window.HELA_API_BASE_URL` in `api-config.js` to the Render API URL and allow the Vercel origin in backend `CORS_ORIGINS`.
- **Android:** use the same API for authenticated online operations; SACCO data and transactions require network access.
- **Public website:** keep `web/` independent from the API and portal.

## Financial safety

Financial amounts are integer minor units (KES 100.00 = 10000). Financial postings update the member subledger and create balanced general-ledger journals in the same database transaction. Idempotency keys protect against duplicate requests. Never use production money or member data until the SACCO's accounting policies, KYC process, payment settlement, backups, access controls and operational procedures have been reviewed and tested.
