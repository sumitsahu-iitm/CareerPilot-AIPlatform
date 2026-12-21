# Development status

## Current phase: Foundation plus the first job review slice

### Implemented

- Empty repository reviewed; no existing application code was overwritten.
- FastAPI application with health endpoint, OpenAPI, CORS allowlist, and startup schema/storage initialization.
- SQLite-first SQLAlchemy persistence; initial tables for search profiles, resume files, workflow execution, and workflow events.
- A typed BaseAgent contract and fail-closed LLM provider seam.
- Search profile create/list/update/delete routes with active-profile exclusivity.
- Resume upload/list/rename/archive/delete routes, extension and size checks, generated storage names, and private local storage.
- Manual job intake, duplicate checks, transparent six-dimension baseline scoring, and approve/reject/interesting status routes.
- Batch CSV job import with validated headers, row-level error reporting, duplicate skipping, and active-profile scoring.
- CSV import template and dashboard upload flow; imported postings appear in the ranked review queue.
- React + TypeScript dashboard connected to profile, job review, and resume APIs.
- Architecture, functional requirements, ER, agent interaction, workflow diagrams, environment template, and roadmap.

### Architecture decisions

- Modular monolith with independently testable future agents and replaceable provider/orchestration ports.
- SQLite for local onboarding; PostgreSQL target for deployment.
- User approval gates for job targeting and all external communication/submission.
- No scraping, LLM calls, authentication, or unsupported integrations are claimed in this increment.

### Known limitations / remaining work

- Authentication/authorization and multi-user ownership are not implemented; do not expose this service to a network as-is.
- Schema bootstrap currently uses `create_all`; Alembic migrations are required before production evolution.
- Search profile criteria are persisted JSON but the UI currently creates a basic profile only. Scoring is a deterministic heuristic; candidate-fit dimensions remain neutral unless candidate details are configured.
- A job URL alone is not fetched. CSV must include job descriptions so analysis is grounded. LinkedIn URL fields are stored as references; the current implementation does not scrape LinkedIn.
- Resume parsing, best-resume selection, factual tailoring, document generation, and the later preparation agents remain unimplemented.
- Resume content parsing, preview, extraction/provenance review, and DOC/PDF conversions are not yet implemented.
- No external job connectors, provider calls, full application workflow, or background workers yet.
- Agent implementations, API contract document, and integration/unit tests are next in the foundation increment.

### Validation

Backend compilation and app import succeeded, and 2 scorer unit tests passed. Frontend `npm run build` reported missing React type packages; `@types/react` and `@types/react-dom` were added to package configuration, but dependency installation/build needs to be rerun in the user's environment.

### Phased plan

1. Foundation: authentication, migrations, configuration, provider adapters, resume repository, validated API contracts.
2. Job discovery: authorized connectors, robust normalization/extraction, configurable matching, CSV, batch approval.
3. Resume intelligence and document package.
4. Company research and interview preparation.
5. Networking, outreach drafts, and application tracking.
6. Hardening, tests, deployment, backup/recovery, analytics.
