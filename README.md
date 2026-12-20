# CareerCompass AI

A career exploration tool for Indian students after Class 10 or 12.

![CareerCompass home](home.png)

## Run locally

Use Python 3.11+ in the repository root.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/uvicorn server:app --reload --port 8000
```

Open http://127.0.0.1:8000. Use Uvicorn for both the frontend and API. A static server cannot handle accounts and may expose your local database.

## How it works

```mermaid
flowchart LR
    Browser[HTML, CSS and JavaScript] --> API[FastAPI]
    API --> SQLAlchemy --> DB[(SQLite or PostgreSQL)]
    API -->|Optional career questions| Gemini
```

- Register and sign in to save your latest assessment, college shortlist and deadlines. One active session per account, valid for seven days.
- Switch navigation and assessment questions between English and Hindi. Other content remains in English.
- Answer 25 questions. The browser averages responses per trait from 0 to 4, then computes a weighted mean using each career's compatibility weights and scales it to 100. The top five of eight paths appear with trait ratings and a downloadable text report. Ties follow directory order.
- Compare two careers and check skills you already have to adapt a three-week practice plan. These checklists are temporary.
- Filter colleges by course, location, marks and maximum fee. Screen sample scholarship criteria and track your own deadlines.
- Optional Gemini Q&A sends the first selected career and typed question to Google. Avoid entering personal information.

Scores are exploratory and have no psychometric validation. College data, pay ranges, scholarships and timeline entries are illustrative or historical. Verify requirements with official sources.

## Server configuration

Set variables in the server environment. Keep credentials out of Git.

| Variable | Purpose |
| --- | --- |
| DATABASE_URL | Defaults to sqlite:///advisor.db. For PostgreSQL use a postgresql+psycopg:// connection URL with TLS. |
| GEMINI_API_KEY | Enables optional questions. Core planning works offline. |
| GEMINI_MODEL | Defaults to gemini-2.5-flash. Choose an available Gemini text model. |
| HTTPS_ONLY | Set to 1 behind HTTPS to require secure session cookies. |

Before collecting real student data, add rate limits, email verification, account recovery, data deletion and a student privacy review. Use HTTPS and protect database backups.

## Render deployment

The included [Blueprint](render.yaml) describes one free web service with automatic deploys disabled. It does not provision a database. Free services can sleep and are intended for evaluation. For continuous availability, select an appropriate paid plan after reviewing costs.

1. Connect the GitHub repository in Render and create a Blueprint from main. Review the service and pricing.
2. Supply DATABASE_URL through Render as an existing PostgreSQL connection string with sslmode=require or stronger. Prefer verify-full with a trusted certificate. The database user needs permission to create the students table. Local SQLite accounts are not migrated.
3. Apply the Blueprint. The health check at /healthz checks database connectivity and table access. Verify HTTPS, account creation, login and persistence after restart with synthetic data before accepting users. Keep backups and test recovery.
4. For later releases, deploy the reviewed main commit manually. Roll back to a known good deployment if health checks fail.

PRODUCTION=1 requires PostgreSQL, rejects connections configured without a TLS requirement, sets secure cookies and enables a restrictive content security policy. The optional Gemini key belongs in the hosting service's secret settings.

College and scholarship pages link to provider portals. These destinations and the current admission cycle still require review. Practice data is collapsed by default. Do not use it to determine eligibility or make payments.

## Browser smoke test

Use an isolated test database. Each run creates a new synthetic student. Start a second server without a Gemini key.

```sh
DATABASE_URL=sqlite:///smoke.db .venv/bin/uvicorn server:app --port 8010
```

In another terminal with Chromium installed, run

```sh
.venv/bin/python -m pip install playwright
CHROMIUM=/usr/bin/chromium CHECK_OFFLINE=1 .venv/bin/python smoke.py
```

The test covers registration, scoring, download, filtering, saved state after login, Hindi questions, comparison, scholarship screening, the offline Gemini response and mobile overflow.
