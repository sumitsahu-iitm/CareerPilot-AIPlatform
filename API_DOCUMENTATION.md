# API documentation

Base URL: `http://localhost:8000/api`. Interactive OpenAPI: `http://localhost:8000/docs`.

## Health

`GET /health` returns `{ "status": "ok", "service": "careerpilot-api" }`.

## Search profiles

- `GET /profiles` returns saved profile records.
- `POST /profiles` accepts `{ "name": "Principal Architect", "criteria": {}, "active": true }`; returns 201.
- `PATCH /profiles/{id}` accepts any of `name`, `criteria`, and `active`.
- `DELETE /profiles/{id}` deletes a profile; returns 204.

Activating a profile deactivates other profiles. Criteria are arbitrary JSON until the profile editor schema is introduced.

## Resumes

- `GET /resumes?include_archived=false` lists metadata only.
- `POST /resumes` accepts multipart field `file`; accepted extensions: PDF, DOC, DOCX, TXT; maximum size is configured by `CAREERPILOT_MAX_UPLOAD_MB`.
- `PATCH /resumes/{id}?name=...&archived=true` renames or archives/unarchives.
- `DELETE /resumes/{id}` permanently removes the file and metadata.

The API does not expose file contents in this increment. Responses contain no filesystem path. Authentication and user scoping are not implemented yet.

## Jobs

- `GET /jobs` lists jobs; optional `status` filter.
- `POST /jobs` accepts title, company, location, description, and optional HTTP(S) source URL. Duplicate URL or title/company/location returns 409. Jobs receive a transparent deterministic baseline score across six dimensions.
- `PATCH /jobs/{id}` accepts status (`approved`, `rejected`, `interesting`, `pending`) and optional notes.

Job intake is manual in this increment. No source URL is fetched by the server.

`POST /jobs/import-csv` accepts a UTF-8 CSV up to 5 MB. Required headers are `Job Title`, `Company`, and `Description` (20 or more characters); `Location` and `Job URL` are optional. Common header variants such as `Title`, `Company Name`, `URL`, and `Job Description` are recognized. The response reports imported, duplicate, and invalid row counts with row-level validation errors. CSV import scores the provided description; it does not fetch LinkedIn pages.
