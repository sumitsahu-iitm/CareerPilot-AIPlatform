# CareerPilot AI

CareerPilot AI is a modular career workflow application. This repository starts with a runnable foundation for profile configuration and a persistent resume repository, then grows in phases documented below.

## Run locally

Requirements: Python 3.11+ and Node.js 20+ (Node is only needed for the React UI).

```powershell
Copy-Item .env.example .env
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e '.[dev]'
uvicorn careerpilot.api.main:app --reload
```

The API is at `http://localhost:8000`, interactive API docs at `/docs`, and health at `/api/health`. Database defaults to local SQLite under `storage/careerpilot.db`; uploads live under `storage/resumes`. To run the frontend, see `frontend/README.md`.

The first slice supports search profile CRUD, safe resume upload/list/archive/delete, and persisted settings. It intentionally has no real job scraping or LLM integration yet. External providers are explicit configuration and adapters; source access must remain authorized.

## Project documents

- [Architecture](docs/ARCHITECTURE.md)
- [Functional requirements](docs/FUNCTIONAL_REQUIREMENTS.md)
- [Implementation roadmap and status](DEVELOPMENT_STATUS.md)
- [API documentation](API_DOCUMENTATION.md)
- [Environment variables](.env.example)

## Safety and data handling

Resume content is personal data. Keep storage private and back it up securely. Do not put provider secrets in frontend configuration. External job descriptions and documents are treated as untrusted data. Application submission and outreach are always user-approved actions.
