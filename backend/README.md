# HELA Smart Sacco API

The independent FastAPI backend serves the Vercel web portal and the Kivy Android application. The existing mobile application and public marketing site remain separate.

## Local development

Run from the `backend/` directory:

    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    uvicorn app.main:app --reload

On Windows, activate with `.venv\\Scripts\\activate`.

The API runs at `http://127.0.0.1:8000`; interactive docs are at `/docs`. Without `DATABASE_URL`, local development uses SQLite at `backend/hela_dev.db`.

## First administrator

After installing dependencies and setting the intended `DATABASE_URL`, run from `backend/`:

    python scripts/create_admin.py
    python scripts/seed_chart_of_accounts.py

The first script prompts for a username, full name and password of at least 12 characters. It creates only the first super administrator and refuses to create another if one already exists. The second script idempotently installs the default chart of accounts required before posting any financial transactions. Run both from the Render Shell after the API and PostgreSQL database are connected. Never expose either script as a public endpoint.

## Render deployment

The repository includes a root `render.yaml` Blueprint for the API. Create a managed PostgreSQL database in Render first, then create the Blueprint service from this repository. Set the service `DATABASE_URL` to the database Internal Database URL and `CORS_ORIGINS` to the exact Vercel portal origin(s). Render generates the JWT, PII encryption and PII hash secrets. The API derives a valid Fernet key from the generated encryption secret; keep that secret permanently backed up.

If configuring manually, create a Render Web Service connected to this repository:

- Root Directory: `backend`
- Runtime: Python
- Build Command: `pip install -r requirements.txt`
- Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

Create a managed PostgreSQL database and configure:

- `APP_ENV=production`
- `DATABASE_URL`: PostgreSQL Internal Database URL
- `JWT_SECRET`: unique long random secret
- `DATA_ENCRYPTION_KEY`: unique Fernet key generated for this environment
- `PII_HASH_SECRET`: separate unique random secret for member ID duplicate lookup
- `CORS_ORIGINS`: comma-separated exact origins for the Vercel portal and custom frontend domain
- `ACCESS_TOKEN_MINUTES=30` (optional)

Generate a Fernet key with:

    python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

The API refuses to start in production if the JWT, encryption or PII hash secrets are not explicitly configured. Back up these secrets securely: losing the encryption key means encrypted member ID values cannot be recovered. Never commit production secrets or database URLs.

## Current API

### System and authentication

- `GET /` — API service information
- `GET /api/health` — application health
- `GET /api/health/database` — database connectivity
- `POST /api/auth/login` — issue a bearer access token
- `GET /api/auth/me` — authenticated user's profile

### Setup and administration

- `POST /api/branches` and `GET /api/branches` — create and list branches
- `POST /api/products` and `GET /api/products` — configure and list savings, shares, fixed-deposit and loan products
- `POST /api/staff` and `GET /api/staff` — create and list staff accounts
- `POST /api/staff/{user_id}/deactivate` — deactivate a staff login

Only super administrators and administrators can create branches and staff accounts. Branch-scoped roles must be assigned to a branch; their member, account, transaction and loan queries are restricted to that branch.

### Member self-service portal

- `POST /api/auth/register` — create a member login and pending-KYC member profile
- `POST /api/auth/login` — sign in by username or Kenyan phone number
- `GET /api/me` — member dashboard summary
- `GET /api/me/statement` — member transaction statement
- `GET /api/me/loans` — member loan portfolio and next installment
- `GET /api/me/investments` — shares and fixed-deposit accounts
- `POST /api/me/stk_deposit` — initiate an M-Pesa deposit from the member portal
- `GET /api/me/mpesa/{payment_id}` — check a member-owned STK request
- `POST /api/me/loan_apply` — submit a loan application

Self-registration creates a pending-KYC profile only. Members cannot open accounts, deposit, or apply for loans until staff approve KYC and open the appropriate account. The Vercel portal reads its API origin from root `api-config.js`; set `window.HELA_API_BASE_URL` to the deployed Render API URL after the service is created.

### Members and accounts

- `POST /api/members` — staff member onboarding; national ID is encrypted at rest and indexed through a keyed hash
- `GET /api/members` and `GET /api/members/{member_id}` — member search and detail
- `POST /api/members/{member_id}/kyc/approve` and `/kyc/reject` — authorized KYC decision
- `POST /api/accounts` — open a savings, shares or fixed-deposit account after KYC approval
- `GET /api/accounts/{account_id}` and `/member/{member_id}` — account inquiry

### M-Pesa payments

- `POST /api/payments/mpesa/stk-push` — initiate an STK prompt for a member savings account
- `POST /api/payments/mpesa/callback` — receive Safaricom callback and verify the checkout with STK Query before crediting the account
- `GET /api/payments/mpesa/{payment_id}` — inspect payment status

Configure `MPESA_ENV`, `MPESA_CONSUMER_KEY`, `MPESA_CONSUMER_SECRET`, `MPESA_SHORTCODE`, `MPESA_PASSKEY`, `MPESA_CALLBACK_URL` and `MPESA_TRANSACTION_TYPE` in the backend environment. Keep credentials in Render environment variables, never in Git. Start with Safaricom sandbox credentials. The callback must be reachable over HTTPS. Payments remain pending until Safaricom status verification succeeds; confirmed deposits post against the Bank and M-Pesa Clearing GL account.

### General ledger and financial operations

- `GET /api/accounting/chart` — chart of accounts
- `GET /api/accounting/trial-balance` — debit/credit totals and account balances
- `GET /api/accounting/reconciliation/member-balances` — compare member savings, share and loan principal subledgers against their GL control accounts
- `GET /api/accounting/journals` and `/journals/{entry_id}` — posted journal entries and their lines

Deposits, withdrawals, transfers, opening funding, loan disbursements and repayments now create balanced double-entry journal records in the same database transaction as the member balance update. If required chart accounts are missing or the journal is unbalanced, the financial operation is rolled back.

- `POST /api/transactions/deposit/{account_id}` — deposit
- `POST /api/transactions/withdraw/{account_id}` — withdrawal with available-balance check
- `POST /api/transactions/transfer/{source_account_id}` — internal same-currency savings transfer
- `POST /api/transactions/{transaction_id}/reverse` — manager-authorized compensating reversal with a required reason
- `GET /api/transactions/account/{account_id}` — transaction history
- `POST /api/loans/applications` — submit an application against an active loan product
- `POST /api/loans/{loan_id}/approve` or `/reject` — loan decision
- `GET /api/loans/{loan_id}/schedule` — scheduled principal/interest installments and payment progress
- `POST /api/loans/{loan_id}/disburse` — credit the member's deposit account
- `POST /api/loans/{loan_id}/repay` — collect repayment, applying interest first and then principal

All money amounts are integer minor units: KES 100.00 is `10000`. Financial writes require idempotency keys. Product interest rates are annual percentages; supported loan methods are flat and reducing-balance amortization. Approval generates a monthly installment schedule, and repayments allocate against the earliest unpaid installments with interest first. Loan approval and disbursement use maker-checker separation. KYC approval is currently an authorized staff decision; document capture and full verification remain to be implemented.

Authentication uses PBKDF2-SHA256 password hashes and signed JWT access tokens. Five consecutive incorrect passwords trigger a 15-minute account lock. Public registration creates only a pending-KYC member profile; financial operations remain blocked until staff approval.

## Important implementation boundaries

- PostgreSQL is intended for production; SQLite is for local development.
- The existing Kivy `database.py` is untouched and continues to serve the mobile application's local/offline data layer.
- Database tables are not created automatically at API startup. The trusted administrator bootstrap creates the initial tables, including audit logs. Alembic migrations must be introduced and reviewed before production schema evolution.
- The initial double-entry ledger, member/loan control-account reconciliation, verified M-Pesa STK collection flow and reason-required compensating reversals are in place. Formal accounting policy review, month-end/year-end closing, bank/M-Pesa settlement reconciliation, maker-checker cash controls, document-based KYC and member self-service onboarding are still required before real-money production use.
- The public marketing website remains in `public-site/` and is not part of this API service.

## Extended lifecycle operations

- Members: update details, deactivate/reactivate, resubmit rejected KYC, and create portal access.
- Accounts: close/reactivate accounts and redeem shares or matured fixed deposits.
- Catalogue: update/reactivate branches, staff, and financial products.
- Loans: process overdue installments and persist arrears status through `POST /api/loans/process-overdue`.
- Audit: retrieve append-only audit events through `GET /api/audit` (administrator/auditor roles).
- M-Pesa: STK initiation, callback verification, status lookup, duplicate receipt protection, and manual-review states remain available.
