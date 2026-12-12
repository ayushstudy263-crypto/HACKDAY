# PRD: LLM-Powered Tourism Infrastructure Project Monitoring Intelligence Layer

Status: Draft 0.1 · Owner: Ayush · Date: 2026-12-12

## 1. Problem

Officials who monitor tourism infrastructure projects struggle to track progress, analyse large volumes of project data, and spot delays, cost overruns and risks early. Insights are scattered across systems and documents, and reports arrive late. That slows decisions and delays execution.

## 2. Goal

Add an LLM-powered intelligence layer to the Project Monitoring System (PMS) so an official can:

1. Ask questions about their projects in plain language and get verified, cited answers.
2. Get automated progress reports for their jurisdiction.
3. See delays, cost overruns and governance risks flagged early, with a root-cause explanation.
4. Receive ranked corrective actions tied to the exact trigger, and record what they decided.

The design principle across all phases: **numbers come from SQL or deterministic code, never from the model. Words come from the model, grounded in retrieved documents with citations.**

## 3. Users and jurisdiction

| Role | Sees | Primary need |
| --- | --- | --- |
| State Admin | All projects in assigned states | Portfolio view, escalations, state reports |
| Circuit Lead | Projects in assigned states or circuits | Cross-district comparison, risk review |
| District Officer | Projects in assigned districts | Weekly follow-up, clearances, UCs |
| Site Engineer | Assigned projects only | Milestone updates, root cause detail |

Access is enforced in the database (row-level security) and again in the API and the LLM tools. A user must never see another jurisdiction's data, even by asking the copilot.

## 4. Scope by phase

### Phase 1: Data foundation (deterministic source of truth)
- Relational schema: projects, milestones, financials, clearances, project_documents, users_rbac.
- EVM and risk views: planned value, earned value, actual cost, SPI, CPI, critical-path slippage, UC pendency flag.
- Document ingestion: parse PDF and DOCX, chunk 500 to 800 tokens with 100 overlap, store embeddings with page numbers and metadata.
- Read-only API with role-based row filtering: projects, EVM, document search.
- Seed data: 27 simulated project scenarios across 15 states and union territories, covering on-track, delayed, cost-overrun and clearance-blocked cases, plus sample DPR and inspection text. These are prototype records, not official PMS data.
- Tests: EVM math accuracy, RBAC isolation (another district returns 403 or empty).

**No LLM in this phase.**

### Phase 2: Intelligence layer
- Intent router: SQL_METRICS, DOC_RAG, RISK_AUDIT, REPORT_GEN, with structured tool calling.
- Guardrailed text-to-SQL: read-only validation, single statement, mandatory authorisation filter, read-only role, 5 second timeout.
- Zero-hallucination rule: the model narrates only numbers present in the query result.
- Cited document RAG: authorisation filter before similarity ranking, inline citations, "no supporting document found" below threshold.
- Deterministic risk engine with explicit thresholds, then an LLM narrator for the root-cause text.
- Report generator: Markdown, JSON and optional PDF, with executive summary, KPI table, top 5 at-risk projects and citation appendix.

### Phase 3: Corrective actions, portal, audit and evaluation
- Playbook index (SOPs, contract rules, anonymised resolution records) and a recommendation API returning 2 to 4 ranked actions.
- Action log: Accepted, Modified or Dismissed with notes, forming a feedback loop.
- Official-facing web portal in three sections: Overview, Projects, and Intelligence & reports. Projects separates PIB-sourced sanctioned records from simulated PMS scenarios. Project photos appear only for exact project or location context sources and are explicitly labelled; political leaders are excluded. Google Maps site-photo links may show community contributions and must be labelled as location references, not proof of funded project work.
- Audit log of every query and an evaluation suite of 25 golden cases.

## 5. Deterministic definitions (single source of truth)

| Metric | Definition |
| --- | --- |
| Planned value (PV) | Sanctioned budget × planned progress share (from elapsed schedule and milestone weightages) |
| Earned value (EV) | Sanctioned budget × weighted physical progress |
| Actual cost (AC) | Sum of utilised amounts |
| SPI | EV / PV (null if PV is 0) |
| CPI | EV / AC (null if AC is 0) |
| Critical-path slippage | Maximum slippage in days across critical-path milestones |
| UC pendency flag | UC not submitted and pending more than 30 days |

Risk thresholds:

| Risk | Triggered when |
| --- | --- |
| Schedule | SPI below 0.85, or critical-path slippage above 15 days |
| Cost | CPI below 0.90, or utilised above 95% of released with physical progress below 80% |
| Governance | A clearance under review for more than 45 days, any clearance objection, or UC pending more than 30 days |

Composite severity (as implemented in the prototype): the number of risk categories triggered. None is Low, one is Medium, two is High, three is Critical. Confirm this rule with the department before Phase 2 sign-off.

## 6. Functional requirements (portal)

1. **KPI strip**: total sanctioned budget, utilisation of released funds, on-track, delayed and critical counts, pending clearances, and overdue milestones. A portfolio risk bar shows the severity mix.
2. **Project register**: separate source-linked government project references from searchable, filterable simulated monitoring cards ordered by risk. Show attributed official project imagery when available; simulated scenarios may show clearly labelled, attributed location-reference photos that are not presented as evidence of funded project work or progress. Political leaders are excluded. Provide Google Maps location links without presenting user-submitted map photos as verified project imagery. The accessible slide-over for each simulated scenario includes EVM, milestones, risk explanations, supporting documents, clearances, and 2 to 4 recommended actions with owner, impact, SLA and SOP reference. Each action can be logged.
3. **Query copilot**: chat with verified tables, an "Inspect SQL and sources" drawer, CSV export, refusal for out-of-jurisdiction requests, and an explicit "insufficient data" response instead of guessing.
4. **Report builder**: weekly or monthly, scoped to state, district or whole jurisdiction; Markdown download, copy, and print or save as PDF.
5. **Simple navigation**: keep portfolio health and source links in Overview, project discovery in Projects, and natural-language queries plus report generation in Intelligence & reports.

## 7. Non-functional requirements

- **Correctness**: every number in an answer traces to a SQL result or a deterministic calculation.
- **Security**: row-level security in Postgres; read-only database role for generated SQL; no service-role key in any browser code.
- **Auditability**: every natural-language interaction is logged with prompt, intent, SQL, retrieved documents, latency and response hash.
- **Accessibility**: keyboard operable, visible focus, labels on all controls, severity never conveyed by colour alone, respects reduced motion and dark mode.
- **Performance**: copilot answer within 8 seconds for typical queries; dashboard load under 2 seconds on a normal connection.
- **Cost**: designed to run on the base Claude plan, Gemini and a Supabase free or low tier during the hackathon (see TECH.md for limits to verify).

## 8. Success metrics

| Metric | Target |
| --- | --- |
| Numerical match between SQL result and narrated answer | 100% on the golden set |
| RBAC refusal on out-of-scope queries | 100% on the golden set |
| Unanswerable questions answered with "insufficient data" | 100% on the golden set |
| Citation faithfulness (cited chunk supports the claim) | At least 90% on the golden set |
| Time to produce a monthly report | Under 30 seconds |
| Recommended actions accepted or modified | Tracked from action logs (no target until real usage) |

## 9. Out of scope (v1)

- Editing project data from the portal (all APIs are read-only apart from action logs).
- Live integration with the department's existing PMS (the schema is designed so that a sync job can be added).
- Automatic filing of notices or contract actions.
- Multi-language answers (design leaves room for Hindi later).

## 10. Risks and mitigations

| Risk | Mitigation |
| --- | --- |
| Model invents numbers | Numbers only from SQL results; automated test compares narration to result |
| Generated SQL is unsafe | AST validation, single statement, read-only role, timeout, mandatory scope filter |
| Data leak across districts | RLS plus API filter plus filter before vector search; isolation tests |
| Poor document quality (scans) | Flag documents with no extractable text; add OCR later |
| Free-tier limits stall the demo | Cache embeddings, batch calls, keep the deterministic portal usable without the LLM |
| SOPs are placeholders | Replace sample SOP references with the department's real documents before any pilot |

## 11. Open questions

1. How does the department define planned progress today: linear over time, or from milestone dates and weightages?
2. Are the composite severity rules above acceptable, or does the department already have an official scale?
3. Which documents can legally be indexed, and where must they be stored?
4. Is there an existing PMS export (CSV or API) to seed real data?
5. Which language and units should reports use (₹ crore, ₹ lakh)?
