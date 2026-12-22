# BIZZANALATICS — Unified Business Sales & Acquisitions Platform

One Flask MVC application containing the integrated work for Sprints 1–5. There are no nested sprint applications or archived project copies.

## Architecture

```text
BIZZANALATICS/
├── app/
│   ├── controllers/       # HTTP/business workflow controllers
│   ├── models/            # OOP models and parameterised MySQL access
│   ├── routes/            # Flask route/blueprint registration
│   ├── templates/         # Jinja pages and shared layouts
│   ├── static/
│   │   ├── CSS/
│   │   ├── JS/
│   │   └── images/
│   └── __init__.py        # Application factory and blueprint wiring
├── tests/                 # unittest and regression suites
├── sql/                   # MySQL 8.0 schema and feature scripts
├── config.py
├── run.py
├── requirements.txt
└── README.md
```

## Sprint integration map

- **Sprint 1 — Foundation and authentication:** Flask application factory, user model, registration/login, session handling, logout and role-aware access.
- **Sprint 2 — Profiles and business listings:** profile management, avatar storage, business listing creation/browsing and business detail pages.
- **Sprint 3 — Buyer matching and dashboards:** buyer preferences, matching model/controller/routes, buyer/seller dashboard views and matching explanations.
- **Sprint 4 — Due diligence and transaction workflows:** due diligence checklist models/controllers/routes, financial/legal/operational review workspace, evidence references and consultant review.
- **Sprint 5 — Payments and final features:** payment request/history/receipt workflow, explicit demo transaction state controls, unified responsive business UI, regression and feature tests.

All sprint features are in the same `app/` architecture. Sprint numbers are documented here only; they are not separate code folders.

## Setup

Use Python 3.12 or a compatible supported version. From this folder:

```powershell
python -m venv venv
.\venv\Scripts\Activate
python -m pip install -r requirements.txt
```

Set database environment variables before starting:

```powershell
$env:MYSQL_HOST = "localhost"
$env:MYSQL_USER = "root"
$env:MYSQL_PASSWORD = "YOUR_LOCAL_PASSWORD"
$env:MYSQL_DATABASE = "flask_crud"
```

Never commit a real database password. Update the database name to match the schema you created in MySQL Workbench 8.0 CE.

## MySQL Workbench 8.0 CE

Open `sql/database.sql` first, select your development schema, and execute it. Then run `sql/additional_features.sql` to create the additive payment and diligence-case tables. The due diligence Sprint 4 schema is also included in `sql/due_diligence_schema.sql`.

## Run

```powershell
python run.py
```

## Tests

```powershell
python -m unittest discover -s tests -v
```

Some tests use mocks and do not need MySQL. Database integration tests need a running MySQL Server and a dedicated test schema. Do not run destructive tests against production data.

## Important implementation boundaries

- Payment requests and the “simulate success/failure” controls are **demo-only**. No real funds are collected. A real eSewa/Khalti/Stripe integration requires merchant credentials, signed callback verification, idempotency and reconciliation.
- Email re-verification requires a configured email delivery provider; do not treat a development-mode confirmation as production verification.
- Evidence storage must be configured and access-controlled before production use. The current diligence case implementation records checklist/evidence references; verify upload handling before treating it as a secure document vault.
- The application uses the existing PyMySQL driver. MySQL Workbench 8.0 CE is the database administration client, not a Python database driver.
- External landing-page photography may require internet access.

## QA status

The source files are organised into one application tree. Run the test command above locally to establish the actual pass/fail result in your environment; syntax checks and archive integrity alone are not a runtime test.
