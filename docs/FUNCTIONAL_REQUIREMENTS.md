# Functional requirements

## Foundation slice

- Configure server settings from environment variables; keep credentials out of the browser.
- Persist multiple named search profiles with flexible criteria and one active profile.
- Upload, list, rename, archive, and delete PDF, DOC, DOCX, and TXT resumes with a size limit and generated storage name.
- Display dashboard setup state and recent profile/resume activity.
- Expose health and OpenAPI endpoints.
- Manually add a job by URL and pasted description, deduplicate, calculate an explainable deterministic baseline score, and approve/reject it.

## Planned capabilities

1. **Job discovery and review:** profile scheduling, authorized/manual connectors, normalized postings, deduplication, requirement extraction, explainable deterministic scoring, approval, notes, and CSV import/export.
2. **Career knowledge:** parse resumes; extract facts with source provenance; user review and approval; select an appropriate base resume.
3. **Application package:** create versioned ATS-friendly resume, cover letter, and experience summary; compare changes; never invent facts.
4. **Research and preparation:** sourced company research, role-specific interview guides, grounded behavioral answers, interactive practice prompt, and readiness tracking.
5. **Networking and tracking:** public professional profiles only, editable outreach drafts, application timeline and follow-up reminders; all external actions require user approval.
6. **Production quality:** authenticated access, migrations, persistent resumable orchestration, auditability, deployment, backup and recovery, tests, observability, and analytics.

## Constraints and assumptions

- LinkedIn, Indeed, and Naukri access depends on current authorized APIs or user-assisted workflows; there is no guaranteed general-purpose public API.
- Job/company facts must retain source URL and retrieval time. Any prediction is labeled as an estimate.
- User data and resumes are sensitive. Providers receive resume data only after provider policy and user authorization are configured.
- Local SQLite is a development convenience; production requires PostgreSQL and a migration-managed schema.
- Document-to-PDF conversion may require LibreOffice and is not part of the initial slice.
- Semantic scoring is supplementary; hard constraints and transparent weighted factors remain independently inspectable.
