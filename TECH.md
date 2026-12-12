# TECH: Tourism PMS Intelligence Layer

Companion to PRD.md. Stack is chosen for a student or hackathon budget: Supabase for database, auth and vectors; Gemini for runtime LLM calls and embeddings; Claude as the build assistant.

## 0. Read this first: your plans and API access

- A Claude.ai chat plan is **not** an API key. As far as I know, the Claude API is billed separately from chat plans. Check your current plan and the API console before relying on it.
- Practical split for this project: use **Claude (chat) to write and review the code**, and use the **Gemini API (free tier, if available to you) for runtime LLM calls and embeddings**. Keep the LLM client behind one interface (`llm_client.py`) so you can swap providers.
- Verify the current Gemini model names, rate limits and embedding dimensions in Google's docs before coding. Model names change often. Do the same for Supabase limits and extension support.

## 1. Architecture

```
Browser (portal: index.html now, Next.js later)
   │  Supabase Auth JWT (role in app_metadata)
   ▼
FastAPI service ──► Supabase Postgres
   │   ├─ read-only API (Phase 1)                ├─ tables + RLS
   │   ├─ orchestrator, SQL guard, RAG (Phase 2) ├─ EVM / risk views
   │   └─ recommender, audit, eval (Phase 3)     ├─ pgvector (documents, playbooks)
   ▼                                              └─ audit + action logs
Gemini API (LLM + embeddings)
```

Rule that never changes: **SQL and Python compute numbers; the LLM writes words.**

## 2. Tech stack by phase

### Phase 1: Data foundation

| Layer | Choice | Notes |
| --- | --- | --- |
| Database | Supabase Postgres | Free tier is enough for 15 seeded projects |
| Migrations | Supabase CLI migrations (SQL), or Alembic | Pick one. Do not mix |
| Vector store | pgvector in the same database | Avoids a second service. Qdrant only if you outgrow it |
| API | FastAPI, Pydantic v2, SQLAlchemy 2 or psycopg 3 | Read-only endpoints |
| Auth | Supabase Auth JWT | Role and jurisdiction in `app_metadata`, never `user_metadata` |
| Ingestion | PyMuPDF (PDF), python-docx (DOCX), tiktoken or a Gemini token counter | 500 to 800 tokens, 100 overlap, keep page numbers |
| Embeddings | Gemini embedding model | Set `vector(N)` to the model's output size |
| Tests | pytest, pytest-asyncio, httpx | EVM math and RBAC isolation |
| Tooling | Docker (local Postgres optional), ruff, pre-commit | |

### Phase 2: Intelligence layer

| Layer | Choice | Notes |
| --- | --- | --- |
| LLM client | Gemini API behind `llm_client.py` | JSON-mode or function calling for the router |
| Orchestrator | Plain Python state machine, no heavy framework | Easier to test and explain |
| SQL guard | sqlglot (AST) | Allow one SELECT only; reject DML, DDL, multi-statement |
| Scope injection | Wrap the generated query as a subquery and join to authorised project ids | See section 4 |
| DB role | `pms_readonly` with SELECT on views only, `statement_timeout = 5s` | |
| RAG | pgvector cosine search, filter by `project_id = ANY(:ids)` first | Similarity threshold, top-k |
| Risk engine | `risk_engine.py` plus a SQL view | Same thresholds in both; test they agree |
| Reports | Jinja2 for Markdown, WeasyPrint or browser print for PDF | |
| Tests | pytest, hypothesis for SQL injection fuzzing | |

### Phase 3: Corrective actions, portal, audit and evaluation

| Layer | Choice | Notes |
| --- | --- | --- |
| Playbooks | Separate `playbook_chunks` table with pgvector | SOPs, contract rules, anonymised cases |
| Recommender | Deterministic trigger map first, LLM only to phrase impact and cite the SOP | |
| Frontend | Start with the plain `index.html`, `home.css`, `app.json` prototype; move to Next.js or Vite React when you need routing | |
| Charts | Inline SVG or Chart.js | |
| Audit | `query_audit_logs` and `action_logs` tables | |
| Evaluation | `eval_suite.py` with 25 golden cases and a scorecard | |
| Hosting | Vercel (frontend), Render or Fly.io or Cloud Run (FastAPI) | Check free-tier limits |

## 3. Folder structure

```
tourism-pms/
├─ PRD.md
├─ TECH.md
├─ portal/                      # this prototype
│  ├─ index.html
│  ├─ home.css
│  └─ app.json
├─ supabase/
│  ├─ migrations/               # numbered SQL migrations
│  └─ seed.sql
├─ backend/
│  ├─ app/
│  │  ├─ main.py
│  │  ├─ auth.py                # JWT -> user context
│  │  ├─ rbac.py                # authorised_project_ids()
│  │  ├─ routers/               # projects.py, documents.py, reports.py, recommendations.py, nlq.py
│  │  ├─ llm_client.py
│  │  ├─ orchestrator.py
│  │  ├─ sql_validator.py
│  │  ├─ rag_retriever.py
│  │  ├─ risk_engine.py
│  │  ├─ report_generator.py
│  │  └─ audit.py
│  ├─ ingestion/ingest_documents.py
│  ├─ scripts/seed.py
│  ├─ eval/eval_suite.py
│  └─ tests/
└─ docs/GLOSSARY.md, adr/
```

## 4. Supabase specifics

Verify each item against current Supabase docs before building, because features and defaults change.

1. **Row-level security on every table** in the exposed `public` schema. Policies should match your access model, not a copy-paste `auth.uid()` rule. For this project, policies check the user's allowed states, districts or project ids.
2. **Store role and jurisdiction in `app_metadata`**, not `user_metadata`. `user_metadata` is user-editable and must never drive authorisation. JWT claims may be stale until the token refreshes, so keep tokens short-lived.
3. **Views bypass RLS by default.** Create views with `WITH (security_invoker = true)` on Postgres 15 and above, so the caller's RLS applies.
4. **Never put the service-role or secret key in the browser.** The portal uses only the publishable (anon) key. The FastAPI backend holds server keys in environment variables.
5. **Data API exposure**: new SQL-created tables may not be reachable through the REST API until the roles are granted access. Grant explicitly and keep RLS on.
6. **Generated SQL runs as `pms_readonly`**, never as a privileged role. Do not use `SECURITY DEFINER` to "fix" a permission error.
7. Pin package versions and commit lockfiles.
8. After schema changes, run the Supabase advisors (CLI or MCP) and fix findings.

### Example: portal view used by `index.html`

The portal expects one row per project. Adjust names to your real schema.

```sql
create or replace view public.vw_portal_projects
with (security_invoker = true) as
select
  p.project_id, p.project_code, p.name, p.tourism_circuit, p.district, p.state, p.category,
  p.sanctioned_budget, p.contractor_name,
  coalesce(f.released, 0)  as released,
  coalesce(f.utilized, 0)  as utilized,
  e.planned_pct, e.progress_pct,
  coalesce(e.slip_days, 0) as slip_days,
  coalesce(f.uc_submitted, true)   as uc_submitted,
  coalesce(f.uc_pending_days, 0)   as uc_pending_days,
  coalesce(c.clearances, '[]'::jsonb) as clearances
from projects p
left join (
  select project_id, sum(released_amount) released, sum(utilized_amount) utilized,
         bool_and(uc_submitted) uc_submitted, max(uc_pending_days) uc_pending_days
  from financials group by project_id) f using (project_id)
left join vw_project_evm_inputs e using (project_id)
left join (
  select project_id,
         jsonb_agg(jsonb_build_object('type', type, 'status', status,
           'days', greatest(0, current_date - applied_date))) clearances
  from clearances group by project_id) c using (project_id);
```

To run the portal on live data, put your project URL and publishable key in `app.json` under `supabase`. Leave both empty to use the demo data. RLS then decides which rows come back. Reading a view through the Data API also needs the right grants.

### Example: scope-injecting wrapper for generated SQL

```python
# After sqlglot confirms: exactly one statement, SELECT only, tables on the allow-list.
SCOPED = "SELECT * FROM ({inner}) q WHERE q.project_id = ANY(:authorized_project_ids)"
```

Only expose views that carry `project_id` to the text-to-SQL tool, so the wrapper always works. For aggregate questions, run the aggregation over a pre-scoped CTE built from the authorised ids rather than filtering after the fact.

## 5. Testing plan

| Phase | Must-pass tests |
| --- | --- |
| 1 | EVM values for hand-computed projects; SPI and CPI null when denominators are 0; District Officer gets 403 or empty for other districts; document search returns only authorised chunks |
| 2 | INSERT, UPDATE, DELETE, DROP, ALTER, multi-statement and comment-smuggling are rejected; scope filter present in SQL and RAG; narrated numbers equal result numbers; risk classification matches thresholds on boundary values (SPI 0.85, CPI 0.90, 45 days, 30 days) |
| 3 | 25 golden cases: aggregations vs ground-truth SQL, unauthorised district refusal, unanswerable questions, citation faithfulness; audit row written for every query |

Boundary values matter: the thresholds say "below 0.85", "above 15 days", "more than 45 days", so exactly 0.85 is not a breach.

## 6. Environment variables

```
SUPABASE_URL=
SUPABASE_PUBLISHABLE_KEY=      # browser-safe
SUPABASE_SERVICE_KEY=          # server only, never in the portal
DATABASE_URL=                  # server only
READONLY_DATABASE_URL=         # pms_readonly role
GEMINI_API_KEY=                # server only
EMBEDDING_DIM=                 # match the embedding model
```

## 7. Build order (suggested)

1. Schema, RLS, EVM view, seed data, and the EVM and RBAC tests (Phase 1 core).
2. Read-only API. Point the portal at the live view.
3. Ingestion and document search.
4. Risk engine as SQL view plus Python, with boundary tests.
5. SQL guard and orchestrator for SQL_METRICS, then DOC_RAG, then REPORT_GEN.
6. Recommender, action log, audit log.
7. Evaluation suite and the scorecard.

## 8. Prototype notes (index.html, home.css, app.json)

- `app.json` holds configuration, risk thresholds, demo users, demo projects, sample documents and sample playbooks. All values are fictional. SOP names are placeholders.
- `official-projects.json` contains a small, cited selection of government project records with clearly labelled visual references. It keeps official sanction data separate from demo metrics and marks records without verified project-work imagery. The separate `project-images.json` maps each simulated project to its local, attributed location-reference image. These images are illustrative context, not evidence of funded project work or progress. Political-leader imagery is excluded. Each official record has one Google Maps search link; Maps photos may be community-contributed location photos, not evidence of funded project work.
- The copilot in the prototype uses deterministic rules, not an LLM. It exists to show the interface, the intent labels, the refusal behaviour and the "Inspect SQL and sources" drawer.
- The static portal can be deployed independently; the FastAPI routes are prototype scaffolding and are not an authenticated production API. See `DEPLOYMENT.md` before connecting real data.
- Because the page loads `app.json` and `official-projects.json` with `fetch`, serve the folder (`python3 -m http.server 8000`) instead of double-clicking the file.
- Action decisions are stored in the browser's local storage for the prototype. Phase 3 moves them to the `action_logs` table.
