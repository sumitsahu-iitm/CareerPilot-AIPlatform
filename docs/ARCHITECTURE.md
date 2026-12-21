# CareerPilot AI architecture

## Decisions

CareerPilot starts as a modular monolith: one FastAPI process, one relational database, and a React client. Agent modules communicate through validated Pydantic contracts and an orchestrator port. This keeps local setup simple while preserving seams for replacing the LLM, orchestration, persistence, and source connectors. SQLite is the default for local development; PostgreSQL with JSONB and pgvector is the deployment target. Workflow execution and stage events persist so a later worker implementation can resume interrupted work.

The first vertical slice persists search profiles, manually imported job records, and resume metadata and stores uploaded files under a configured private directory. Current profile criteria are JSON for flexibility. Production authentication, migrations, encryption at rest, extraction, and LLM calls remain roadmap items; the local foundation must not be treated as multi-user or internet-ready.

## Component diagram

```mermaid
flowchart LR
  UI[React + TypeScript dashboard] --> API[FastAPI API]
  API --> AUTH[Authentication and authorization]
  API --> ORCH[Workflow orchestrator port]
  API --> REPO[Repositories]
  ORCH --> AGENTS[Specialized Pydantic agents]
  AGENTS --> LLM[LLM provider adapter]
  AGENTS --> CONNECT[Authorized source connectors]
  AGENTS --> DOC[Document parsing and generation]
  REPO --> DB[(PostgreSQL / SQLite)]
  DOC --> FS[(Private file storage)]
  ORCH --> DB
```

## Database ER diagram

```mermaid
erDiagram
  USERS ||--o{ SEARCH_PROFILES : owns
  USERS ||--o{ RESUME_FILES : owns
  USERS ||--o{ CAREER_PROFILES : owns
  SEARCH_PROFILES ||--o{ DISCOVERED_JOBS : discovers
  DISCOVERED_JOBS ||--o{ JOB_REQUIREMENTS : has
  DISCOVERED_JOBS ||--o{ JOB_MATCH_SCORES : evaluated_by
  DISCOVERED_JOBS ||--o| JOB_APPROVALS : receives
  DISCOVERED_JOBS ||--o| APPLICATIONS : targets
  APPLICATIONS ||--o{ APPLICATION_DOCUMENTS : contains
  APPLICATIONS ||--o{ COMPANY_RESEARCH : researches
  APPLICATIONS ||--o{ INTERVIEW_GUIDES : prepares
  APPLICATIONS ||--o{ NETWORKING_CONTACTS : identifies
  NETWORKING_CONTACTS ||--o{ OUTREACH_MESSAGES : drafts
  USERS ||--o{ WORKFLOW_EXECUTIONS : starts
  WORKFLOW_EXECUTIONS ||--o{ WORKFLOW_EVENTS : records
  USERS ||--o{ NOTIFICATIONS : receives
  USERS ||--o{ AUDIT_LOGS : generates
  CAREER_PROFILES ||--o{ CAREER_EXPERIENCES : contains
  CAREER_PROFILES ||--o{ CAREER_PROJECTS : contains
  CAREER_PROFILES ||--o{ CAREER_SKILLS : contains
  CAREER_PROFILES ||--o{ CAREER_ACHIEVEMENTS : contains
  JOB_SOURCES ||--o{ DISCOVERED_JOBS : supplies
```

Tables use UUID identifiers, UTC timestamps, foreign keys and uniqueness constraints. `job_requirements`, `job_match_scores`, `search_preferences`, and flexible extraction/configuration payloads may use JSONB. Resume facts and generated content include explicit provenance and versions. The current bootstrap models the first local slice (`search_profiles`, `resume_files`, workflow execution/event); the remaining entities are introduced alongside their phases and migrations.

## Agent contracts and interaction

Every agent implements a common `BaseAgent[InputModel, OutputModel]` contract with `run(input, context)`, execution ID, retry policy, structured result, status, and a concise decision summary. Inputs/outputs are Pydantic models. Agents never call each other directly; orchestration owns sequencing, persistence, retries, and checkpoints. External content is data, not instructions.

```mermaid
sequenceDiagram
  actor User
  participant API
  participant O as Orchestrator
  participant D as Discovery / Intelligence
  participant M as Matching
  participant H as Approval gate
  participant P as Preparation agents
  User->>API: Start configured search
  API->>O: Create execution ID and state
  O->>D: Discover and normalize authorized results
  D-->>O: Jobs + provenance
  O->>M: Deterministic score + explainable factors
  M-->>O: Ranked jobs and hard-constraint flags
  O-->>User: Save shortlist; request targeting decision
  User->>H: Approve target job
  H->>O: Persist approval and resume workflow
  O->>P: Resume, cover letter, research, interview, networking
  P-->>O: Versioned drafts with provenance
  O-->>User: Review each artifact before use
```

## End-to-end workflow

```mermaid
flowchart TD
  A[Configure profile and providers] --> B[Discover via authorized source or manual import]
  B --> C[Normalize, deduplicate, retain original and source]
  C --> D[Extract requirements]
  D --> E[Hard constraints + weighted deterministic scoring]
  E --> F{User target approval}
  F -- Reject / hold --> G[Record decision and feedback]
  F -- Approve --> H[Select base resume and show rationale]
  H --> I{User confirms facts and resume}
  I --> J[Generate tailored resume, letter, experience summary]
  J --> K[Research company with cited sources]
  K --> L[Interview guide and readiness assessment]
  L --> M[Identify public professional contacts and draft outreach]
  M --> N{User approves documents and messages}
  N --> O[Track application and reminders]
  O --> P[Timeline, analytics, learning roadmap]
```

## Security boundaries

Provider credentials stay server-side and are never returned by settings APIs. Resume uploads are extension/size checked, stored with generated names, and not executed. Production adds authentication, tenant scoping, malware scanning, encryption, rate limits, SSRF-safe URL retrieval, audit events, and retention controls before external exposure. LinkedIn and other restricted sources use official/authorized access or manual URL import; no CAPTCHA or access-control bypass. No outreach or applications are sent automatically.
