# 12 — Implementation Roadmap, Demo Plan & Report Outline

**Status:** Planning only. Implementation has not started.
**Purpose:** Convert the architecture into a phased build plan aligned to the rubric, with acceptance criteria, demo script and submission checklist.

---

## 1. Delivery assumptions

| Assumption | Value |
|---|---|
| Team | 1–2 people (solo feasible) |
| Effort | ~18–23 working days |
| Calendar | 3–4 weeks part-time or 2–3 weeks full-time |
| Environment | Windows/Linux laptop, Python 3.10+ |
| Data | Synthetic only, committed small fixtures |
| Network | One-time dependency/model download; core demo offline |
| Scope | Prototype + report + ≤5-min demo |
| Out of scope | Production deployment, SSO, real HRMS/LMS integrations |

---

## 2. Phase plan

### Phase 0 — Setup and dataset (2 days)

| Task | Output | Acceptance |
|---|---|---|
| Confirm architecture and ambiguities | Decision log | Blocking AMBs reviewed |
| Create repo skeleton per `10` | Directories/config stubs | Structure matches plan |
| Generate synthetic cases 1–4 | Fixtures + manifest | Schemas valid; case 4 defects isolated |
| Seed catalogue (modules, prerequisites, rubrics) | YAML/JSON/DB | DAG acyclic; rubric weights valid |
| Pin dependencies | Lock file | Fresh environment installs |

**Rubric:** foundation for all components.

### Phase 1 — Ingestion, storage & quality gates (4–5 days)

| Task | Output | Acceptance |
|---|---|---|
| Batch/on-demand ingestion | Bronze landing + manifests | Checksums, idempotency |
| Document parsing/chunking | Parsed records + chunks | Resume/JD/notes/brief handled |
| Quality gates G0–G10 | Gate service + config | Valid passes; malformed quarantines |
| Quarantine lifecycle | Quarantine store/API | No downstream use |
| PII detection/masking | Redaction/masking | No PII in Silver/vector/logs |
| Bronze/Silver/OLAP/Vector/OLTP repositories | Five layers | Layer responsibilities honored |
| RBAC/purpose enforcement | Policy checks | Restricted fields blocked |

**Rubric:** RUB-02 (30%) — highest priority.

### Phase 2 — Feature store & safeguards (3–4 days)

| Task | Output | Acceptance |
|---|---|---|
| Feature definitions/registry | Catalogue + metadata | Names/sources/formulas/safeguards |
| Shared transformations | Offline/online code path | Single implementation |
| Materialization + online serving | Parquet/DuckDB + SQLite | Point-in-time retrieval |
| Parity tests | Pytest suite | 100% match |
| Leakage canaries | Tests | Future/outcome data excluded |
| Fairness report | Metrics by group | Thresholds reviewed |

**Rubric:** RUB-03 (20%).

### Phase 3 — Plan, evaluation & schedule engine (4–5 days)

| Task | Output | Acceptance |
|---|---|---|
| Gap scoring + retrieval + selection | Draft plans | Deterministic, cited |
| Prerequisite DAG + ordering | Validated plans | Zero violations |
| Capacity-aware scheduler | Initial timelines | Capacity respected |
| Rubric/reviewer attachment | Evaluation tasks | 100% coverage |
| Event listener + recalculation | Timeline versions | 6→1.5 h/week works |
| Versioned diff | Diff artifacts | Prerequisites preserved |
| Infeasibility escalation | Options + approval | No silent deadline move |

**Rubric:** RUB-04 (20%).

### Phase 4 — Orchestration, versioning, observability, UI (3–4 days)

| Task | Output | Acceptance |
|---|---|---|
| Batch/on-demand/event orchestration | DAG runner + logs | E2E run succeeds |
| Retry/dead-letter/idempotency | Failure handling | Failure injection passes |
| Version registry + manifests | Reproducibility | Replay produces identical plan |
| Rollback procedures | Version pointers | Audit preserved |
| Drift monitor | Metrics/report | Thresholds/alerts |
| Streamlit UI | Quality/plan/diff/drift/audit screens | Demo-ready |
| Audit trail | Append-only log | 100% high-impact actions |

**Rubric:** RUB-05 (15%) + cross-cutting.

### Phase 5 — Report, demo, packaging (2–3 days)

| Task | Output | Acceptance |
|---|---|---|
| Write PDF report from docs | Architecture & Pipeline Report | Covers all rubric items |
| Rehearse 5-min demo | Timed script | ≤5 min; offline |
| Record video (if chosen) | MP4/link | Clear audio/video |
| Package ≤8 MB or Drive link | Bundle | Size check |
| Final traceability audit | RTM updated | All requirements evidenced |

**Rubric:** RUB-05 demo + all.

---

## 3. Milestones

| Milestone | Date (relative) | Exit criteria |
|---|---|---|
| M0 — Architecture approved | Day 2 | Docs reviewed; ambiguities logged |
| M1 — Data platform works | Day 7 | Ingest → gates → five layers |
| M2 — Features trustworthy | Day 11 | Parity/leakage/fairness tests pass |
| M3 — Plans & schedule work | Day 16 | Three tracks + 6→1.5 h/week |
| M4 — E2E orchestration & UI | Day 20 | One-click demo; logs |
| M5 — Submission ready | Day 23 | PDF + video + bundle |

Dates are relative; adjust to the actual deadline.

---

## 4. Critical path and dependencies

```mermaid
flowchart LR
    P0["Phase 0: setup + data"] --> P1["Phase 1: ingestion + quality"]
    P1 --> P2["Phase 2: feature store"]
    P2 --> P3["Phase 3: plan + schedule"]
    P3 --> P4["Phase 4: orchestration + UI"]
    P4 --> P5["Phase 5: report + demo"]
    P1 --> P4
    P2 --> P3
```

- **Critical path:** data → quality → features → plans → schedule → demo.
- **Parallelizable:** report drafting, UI shell, synthetic data, docs.
- **Do not start** plan engine before quality/features are stable; leakage/skew fixes are costly later.

---

## 5. Demo script (≤5 minutes)

| Time | Segment | What to show | Rubric link |
|---:|---|---|---|
| 0:00–0:30 | Context | Problem, three tracks, synthetic cases | RUB-01 |
| 0:30–1:30 | Quality gates | Valid record passes; case 4 quarantined with reason codes; PII masked | RUB-02 |
| 1:30–2:30 | Feature store | Offline/online parity; leakage canary; fairness view | RUB-03 |
| 2:30–3:30 | Plans & rubrics | Case 1 onboarding plan; Case 2 promotion plan; Case 3 PoC plan; rubric + reviewer | RUB-04 |
| 3:30–4:30 | Schedule event | Trigger 6→1.5 h/week; show versioned diff, prerequisites intact, escalation for PoC deadline | RUB-04 |
| 4:30–5:00 | Governance & orchestration | Approval record, audit trail, run log, drift dashboard | RUB-05 |

**Demo rules:**
- Pre-seed data; no live typing.
- Offline/airplane mode if possible.
- Show one failure and one recovery (quarantine → reprocess).
- Keep to 5:00; rehearse with a timer.
- Narrate the "why", not just the UI.

---

## 6. Report outline (PDF)

1. **Cover and executive summary** — problem, approach, key results.
2. **Business context and CONOPS** — three journeys, personas, HITL, run modes, must-not-do, metrics (Task 1).
3. **Requirements and traceability** — RTM summary, assumptions/ambiguities.
4. **Architecture** — context/container diagrams, layers, interfaces, ADRs, deployment (Tasks 1–6).
5. **Data ingestion and storage** — four source categories, five layers, parsing/reconciliation, provenance (Task 2).
6. **Quality, privacy and governance** — gates, quarantine, PII, RBAC, DPDP, audit (Task 3).
7. **Feature store and safeguards** — catalogue, offline/online, skew/leakage/fairness (Task 4).
8. **Plan, evaluation and schedule engine** — algorithms, rubrics, 6→1.5 h/week diff, sample outputs (Task 5).
9. **Versioning, orchestration and observability** — manifests, DAG, logs, drift (Task 6).
10. **Technology stack and trade-offs** — justification and alternatives.
11. **Evaluation and results** — synthetic case results, test evidence, limitations.
12. **Conclusion and future work** — production evolution, open questions.
13. **Appendices** — schemas, sample diffs, execution logs, rubric mapping, DPDP control map.

**Formatting:** diagrams rendered from Mermaid; tables for traceability; no real PII; cite the assignment sections.

---

## 7. Packaging checklist

- [ ] Code, config, small fixtures, docs, report PDF.
- [ ] Sample plans/timelines/diffs/logs in `artifacts/sample_outputs/`.
- [ ] Demo video ≤5 min (or link).
- [ ] `README.md` with setup and run instructions.
- [ ] `requirements.lock` / `pyproject.toml`.
- [ ] Bundle ≤8 MB or Drive link with access for professors/facilitators.
- [ ] No secrets, models, raw PII or large generated data.
- [ ] Final RTM audit: every requirement has evidence.

---

## 8. Risk register

| Risk | Probability | Impact | Mitigation | Owner |
|---|---|---|---|---|
| Scope too broad | High | High | Prioritize RUB-02/03/04; defer polish | Lead |
| Quality gates shallow | Medium | High | Case 4 fixtures + tests first | Data engineer |
| Leakage/parity bugs | Medium | High | Canaries + single code path + tests | ML engineer |
| Schedule edge cases | High | Medium | Invariant tests; infeasibility options | Backend |
| Embedding model unavailable | Medium | Medium | Deterministic fallback | ML engineer |
| Demo overruns | High | Medium | Script + timer + pre-seeded data | Lead |
| 8 MB exceeded | Medium | Medium | Exclude data/models; Drive link | Lead |
| DPDP misinterpretation | Medium | High | Flag for HR/legal; document assumptions | Lead |
| Fairness metrics weak | Medium | Medium | Transparent limitations; multiple metrics | ML engineer |
| Time lost on UI | Medium | Low | Minimal Streamlit screens | Frontend |
| Data inconsistencies | Medium | Medium | Referential integrity tests | Data engineer |

---

## 9. Definition of done

A phase is done when:

1. Code/design artefact exists and is reviewed.
2. Acceptance criteria are met and evidenced.
3. Tests pass (unit/integration/E2E as applicable).
4. Logs/metrics/audit are emitted.
5. Docs/RTM updated.
6. No PII/secrets in artefacts.
7. Demo path still works offline.

The project is done when:

- All six tasks have working prototype evidence.
- Cases 1–4 are demonstrated.
- The 6→1.5 h/week recalculation produces a versioned diff.
- Quality gates show pass vs quarantine.
- Feature parity/leakage/fairness evidence exists.
- Versioning/orchestration/drift evidence exists.
- Report PDF and ≤5-min demo are ready.
- Bundle is ≤8 MB or accessible via Drive.

---

## 10. Related documents

- Rubric mapping: `13-evaluation-rubric-mapping.md`
- Ambiguities: `14-ambiguities-and-open-questions.md`
- Directory: `10-project-directory-structure.md`
- Stack: `09-technology-stack.md`
