# HELA Smart Sacco API

The independent FastAPI backend serves both the Vercel web portal and the Kivy Android application. The legacy mobile app and public marketing site remain separate.

## Local development

Run these commands from the backend/ directory:

    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    uvicorn app.main:app --reload

On Windows, activate with .venv\\Scripts\\activate.

The API runs at http://127.0.0.1:8000; interactive docs are at /docs. Without DATABASE_URL, local development uses SQLite at backend/hela_dev.db.

## First administrator

After installing dependencies and setting the intended DATABASE_URL, run this from the backend/ directory:

    python scripts/create_admin.py

The script prompts for a username, full name, and a password of at least 12 characters. It creates only the first super administrator and refuses to create another if one already exists. Do not expose this script as a public API endpoint.

## Render deployment

Create a Render Web Service connected to this repository:

- Root Directory: backend
- Runtime: Python
- Build Command: pip install -r requirements.txt
- Start Command: uvicorn app.main:app --host 0.0.0.0 --port $PORT

Create a managed PostgreSQL database and configure these Web Service environment variables:

- APP_ENV=production
- DATABASE_URL: the PostgreSQL Internal Database URL
- JWT_SECRET: a long, random secret generated specifically for this deployment
- CORS_ORIGINS: comma-separated exact origins for the Vercel portal and custom frontend domain
- ACCESS_TOKEN_MINUTES=30 (optional; default is 30)

The API refuses to start in production if the development JWT secret is still being used. Never commit production database URLs, passwords, JWT secrets, or API keys.

## Initial endpoints

### Setup and administration

- `POST /api/branches` — create a branch
- `GET /api/branches` — list branches
- `POST /api/products` — configure savings, shares, fixed-deposit or loan products
- `GET /api/products` — list active products
- `POST /api/staff` — create a staff/member login with an assigned HELA role
- `GET /api/staff` — list staff accounts
- `POST /api/staff/{user_id}/deactivate` — deactivate a staff login

Branch-scoped roles are assigned a branch when their login is created. Their member, account, transaction and loan queries are restricted to that branch. Only super administrators and administrators can create branches and staff accounts.

### Member operations

- `POST /api/members` — staff member onboarding; national ID is encrypted at rest and indexed through a keyed hash
- `GET /api/members` and `GET /api/members/{member_id}` — member search and detail
- `POST /api/members/{member_id}/kyc/approve` and `/kyc/reject` — reviewer KYC decision
- `POST /api/accounts` — open a savings, shares or fixed-deposit account after KYC approval
- `GET /api/accounts/{account_id}` and `/member/{member_id}` — account inquiry

### Financial operations

- `POST /api/transactions/deposit/{account_id}` — post deposit
- `POST /api/transactions/withdraw/{account_id}` — post withdrawal with available-balance check
- `POST /api/transactions/transfer/{source_account_id}` — internal same-currency transfer
- `GET /api/transactions/account/{account_id}` — transaction history
- `POST /api/loans/applications` — submit a loan application against an active loan product
- `POST /api/loans/{loan_id}/approve` or `/reject` — loan decision
- `POST /api/loans/{loan_id}/disburse` — credit the member's deposit account
- `POST /api/loans/{loan_id}/repay` — collect repayment, applying interest first and then principal

All money amounts are sent as integer minor units: KES 100.00 is `10000`. Each financial write requires an idempotency key to protect against duplicate submissions. Product interest rates are annual percentages; the first supported methods are flat and reducing-balance amortization. KYC approval is currently an authorized staff decision; document capture and a full verification workflow remain to be added.

## Initial endpoints

- GET / — API service information
- GET /api/health — application health
- GET /api/health/database — database connectivity check
- POST /api/auth/login — issue a bearer access token
- GET /api/auth/me — return the authenticated user's profile

Authentication currently uses PBKDF2-SHA256 password hashes and signed JWT access tokens. Five consecutive incorrect passwords trigger a 15-minute account lock. Public registration is intentionally disabled until member/staff onboarding rules and authorization workflows are implemented.

## Architecture notes

- The backend is the central API for web and Android clients.
- PostgreSQL is the intended production database; SQLite is for local development only.
- The existing Kivy database.py remains untouched and continues to serve the mobile application's current offline/local data layer.
- Database tables are not created automatically at API startup. The trusted first-administrator bootstrap creates the initial core tables (users, branches, members, products, accounts, loans, and transactions); schema migrations will be introduced before production schema changes.
- The public marketing website remains in public-site/ and is not part of this API service.
