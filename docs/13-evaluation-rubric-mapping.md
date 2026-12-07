# 13 — Mapping to the 10-Mark Evaluation Rubric

**Purpose:** Translate the assignment's five rubric components into concrete evidence, demo moments, report sections and acceptance checks, so effort is proportional to marks and nothing is left unevidenced.

> **Interpretation note:** The assignment states "Weightage: EC1 - 10" and the rubric weights sum to 100%. This document treats EC1 as **10 marks**, with each component contributing `weight × 10` marks (1.5 + 3.0 + 2.0 + 2.0 + 1.5 = 10). If the evaluator instead scores each component out of 10, the percentages still guide priority.

---

## 1. Rubric at a glance

| ID | Component | Weight | Marks /10 | What "full marks" looks like |
|---|---|---:|---:|---|
| RUB-01 | Problem Formulation & CONOPS | 15% | 1.5 | Clear three-journey framing, personas, HITL, run modes, measurable metrics, must-not-do boundaries |
| RUB-02 | Data Pipeline & Quality Gates | 30% | 3.0 | Five-layer storage, robust ingestion, automated validation/quarantine, PII/DPDP, working pass-vs-quarantine demo |
| RUB-03 | Feature Store & Skew/Leakage Prevention | 20% | 2.0 | Unified offline/online features for gaps/stack/capacity, parity tests, leakage canaries, fairness safeguards |
| RUB-04 | Plan, Evaluation & Schedule Engine | 20% | 2.0 | Prerequisite-ordered plans for all tracks, clear rubrics, event-driven recalculation with versioned diff |
| RUB-05 | Versioning, Orchestration & Demo | 15% | 1.5 | Reproducible lineage, orchestration/logs, drift monitoring, justified tools, smooth ≤5-min demo |

---

## 2. Component-by-component evidence

### 2.1 RUB-01 — Problem Formulation & CONOPS (1.5 marks)

| Evidence | Location | Status |
|---|---|---|
| Three journeys with triggers, inputs, flow, outputs, modes | `01` §4 | Design complete |
| Personas and data visibility | `01` §3 | Design complete |
| HITL posture and control points | `01` §5 | Design complete |
| Must-not-do boundaries | `01` §8 | Design complete |
| Batch/on-demand/event modes | `01` §6; `03` §5 | Design complete |
| Business/ML/NFR metrics with formulas/targets | `01` §10 | Design complete (targets proposed) |
| System boundaries and scope | `01` §1.2–1.3; `03` §2 | Design complete |
| RTM | `02` | Design complete |
| Report section | `12` §6 item 2 | Planned |

**Demo moment:** 0:00–0:30 — state the problem and the three tracks; show the persona/run-mode view.

**What could lose marks:** personas without data boundaries; metrics without formulas; HITL described but not enforced; no explicit "never auto-approve".

---

### 2.2 RUB-02 — Data Pipeline & Quality Gates (3.0 marks)

| Evidence | Location | Status |
|---|---|---|
| Four source categories and ingestion patterns | `04` §2–3 | Design complete |
| Bronze/Silver/OLAP/Vector/OLTP layout | `04` §4 | Design complete |
| Document parsing and JD reconciliation | `04` §6 | Design complete |
| Provenance/lineage fields | `04` §6 | Design complete |
| Error handling, retries, audit logs | `04` §7 | Design complete |
| Gates G0–G10 | `05` §2 | Design complete |
| Quarantine lifecycle and fallback matrix | `05` §3 | Design complete |
| Case 4 malformed variants | `05` §3.4; `11` §6.4 | Design complete |
| PII detection/masking | `05` §4 | Design complete |
| RBAC matrix and field restrictions | `05` §5 | Design complete |
| DPDP control map | `05` §6 | Design complete (legal review flagged) |
| Audit trail | `05` §7 | Design complete |
| Storage/quality diagram | `03` §4; `04` §2, §4 | Design complete |
| Prototype + demo | `12` Phase 1 | Planned |

**Demo moment:** 0:30–1:30 — ingest a valid record and a case-4 record; show pass vs quarantine with reason codes; show masked PII.

**What could lose marks:** only one database; quarantine described but not demonstrated; PII mentioned but not detected; RBAC missing for interview/committee/calendar data; DPDP claims without controls.

**Highest-weight component — protect this scope.**

---

### 2.3 RUB-03 — Feature Store & Skew/Leakage Prevention (2.0 marks)

| Evidence | Location | Status |
|---|---|---|
| Shared transformations across tracks | `06` §3 | Design complete |
| Fitment/gap feature catalogue | `06` §4.2 | Design complete |
| Schedule/capacity features | `06` §4.3 | Design complete |
| Feature metadata/registry | `06` §4.5, §8 | Design complete |
| Offline/online architecture and parity | `06` §2, §5 | Design complete |
| Skew controls | `06` §5.2 | Design complete |
| Leakage controls and canaries | `06` §6 | Design complete |
| Fairness framing/metrics/mitigations | `06` §7 | Design complete (thresholds proposed) |
| Tests | `10` §8 | Planned |

**Demo moment:** 1:30–2:30 — show the same feature from offline and online paths matching; run a leakage canary; show fairness dashboard.

**What could lose marks:** a feature list without a store; offline/online computed by different code; no leakage tests; fairness only stated, not measured; using leave/shift as a capability penalty.

---

### 2.4 RUB-04 — Plan, Evaluation & Schedule Engine (2.0 marks)

| Evidence | Location | Status |
|---|---|---|
| Plan generation flow | `07` §2–3 | Design complete |
| Track-specific logic | `07` §4 | Design complete |
| Prerequisite DAG/ordering | `07` §3.6 | Design complete |
| Capacity-aware scheduling | `07` §5 | Design complete |
| Rubric templates/examples | `07` §6 | Design complete |
| Reviewer assignment/sign-off | `07` §6.4–6.5 | Design complete |
| Event-driven recalculation | `07` §5 | Design complete |
| Versioned timeline diff | `07` §5.5 | Design complete |
| Mandatory 6→1.5 h/week example | `07` §5.6 | Design complete |
| Sample outputs for 3 cases | `07` §7 | Design complete (illustrative) |
| Prototype + live demo | `12` Phase 3 | Planned |

**Demo moment:** 2:30–4:30 — show three plans; then trigger the capacity drop and show the diff with prerequisites intact and the PoC escalation.

**What could lose marks:** a plan without prerequisites; rubrics without thresholds/reviewers; recalculation that breaks order; no versioned diff; silently moving a hard deadline; only one case demonstrated.

---

### 2.5 RUB-05 — Versioning, Orchestration & Demo (1.5 marks)

| Evidence | Location | Status |
|---|---|---|
| Versioned artefacts and manifests | `08` §2 | Design complete |
| Reproducibility and rollback | `08` §2.4–2.5 | Design complete |
| End-to-end DAG | `08` §3 | Design complete |
| Stage logging/retries/dead-letter | `08` §3.4–3.5 | Design complete |
| Observability pillars/dashboards | `08` §4 | Design complete |
| Drift metrics/triggers/playbook | `08` §5 | Design complete |
| Tool justification | `09` | Design complete |
| Demo script ≤5 min | `12` §5 | Planned |
| Execution logs | `08` §3.5; `12` Phase 4 | Planned |

**Demo moment:** 4:30–5:00 — show approval/audit record, run log, drift dashboard; mention reproducibility/rollback.

**What could lose marks:** no lineage; no stage logs; drift only named; demo over 5 minutes; tool choices unexplained; live demo depends on network.

---

## 3. Requirement → rubric contribution

| Requirement group | RUB-01 | RUB-02 | RUB-03 | RUB-04 | RUB-05 |
|---|:---:|:---:|:---:|:---:|:---:|
| BR-01…BR-12 | ● | ● | ● | ● | ● |
| T1-01…T1-10 | ● | | | | |
| T2-01…T2-09 | | ● | | | ● |
| T3-01…T3-12 | | ● | | | |
| T4-01…T4-09 | | | ● | | |
| T5-01…T5-09 | | | | ● | |
| T6-01…T6-11 | | | | | ● |
| NFR/DR/UC/TC | ● | ● | ● | ● | ● |

● = primary contribution.

---

## 4. Evidence matrix (report + prototype + demo)

| Rubric | Report section | Prototype artefact | Demo moment | Test evidence |
|---|---|---|---|---|
| RUB-01 | CONOPS, personas, metrics | Role views, run-mode triggers | 0:00–0:30 | Persona/RBAC checks |
| RUB-02 | Ingestion/storage/quality/DPDP | Connectors, gates, quarantine, five stores | 0:30–1:30 | Gate tests, PII scans |
| RUB-03 | Feature store/safeguards | Registry, materializer, parity/leakage/fairness | 1:30–2:30 | Parity/canary/fairness tests |
| RUB-04 | Plan/rubric/schedule | Plan generator, rubrics, diff viewer | 2:30–4:30 | Prerequisite/diff tests |
| RUB-05 | Versioning/orchestration/drift | Runner, logs, drift dashboard, manifests | 4:30–5:00 | Replay/rollback/failure tests |

---

## 5. Pre-submission checklist

### 5.1 Content

- [ ] All six tasks have a dedicated report section.
- [ ] RTM shows every requirement mapped and evidenced.
- [ ] Four synthetic cases exist and are internally consistent.
- [ ] Case 4 demonstrates at least: missing JD version, exposed PII, contradictory fields.
- [ ] Quality gates show pass vs quarantine vs fallback.
- [ ] PII masking is visible in UI/logs.
- [ ] RBAC restricts interview notes, committee inputs and calendar details.
- [ ] Feature store has offline/online parity and leakage canaries.
- [ ] Fairness metrics and limitations are reported.
- [ ] Plans for all three tracks are shown.
- [ ] Every module has a rubric, threshold and reviewer.
- [ ] 6→1.5 h/week recalculation shows a versioned diff and preserved prerequisites.
- [ ] Hard-deadline infeasibility escalates (Case 3).
- [ ] Version manifest/replay/rollback evidence exists.
- [ ] Orchestration logs show end-to-end runs and failure handling.
- [ ] Drift monitoring design and sample metrics exist.
- [ ] Tool choices are justified.
- [ ] Human approval/no auto-promotion guardrails are demonstrated.

### 5.2 Packaging

- [ ] PDF report generated and reviewed.
- [ ] Demo video ≤5 min (or live demo plan).
- [ ] Bundle ≤8 MB or Drive link with access.
- [ ] No secrets, real PII, model weights or large generated data.
- [ ] README with setup/run instructions.
- [ ] Sample outputs included.

### 5.3 Quality

- [ ] Tests pass in a clean environment.
- [ ] Core demo works offline.
- [ ] Logs contain no raw PII.
- [ ] Timed demo ≤5:00.
- [ ] Spell-check and consistent terminology.
- [ ] Diagrams render correctly.

---

## 6. Self-scoring guide

| Component | Partial (50%) | Good (75%) | Full (100%) |
|---|---|---|---|
| RUB-01 | Journeys listed | Personas + modes + some metrics | All journeys, HITL, modes, metrics, boundaries, RTM |
| RUB-02 | Ingestion + one store | Multi-layer + basic gates | Five layers, four sources, gates/quarantine/PII/RBAC/DPDP, demo |
| RUB-03 | Feature list | Store + some safeguards | Shared logic, offline/online parity, leakage canaries, fairness tests |
| RUB-04 | One plan | Three plans + rubrics | Prerequisite-valid plans, rubrics, event recalc, versioned diff, all cases |
| RUB-05 | Some versioning | Orchestration + logs | Lineage/replay/rollback, drift, justified tools, polished demo |

**Target:** full on RUB-02 (3.0), RUB-03 (2.0), RUB-04 (2.0); strong on RUB-01 (1.5) and RUB-05 (1.5).

---

## 7. Rubric risks and mitigations

| Risk | Rubric impact | Mitigation |
|---|---|---|
| Over-investing in UI | RUB-02/03/04 under-evidenced | Timebox UI; prioritize pipeline/features/plan |
| Quality gates only described | RUB-02 loss | Build case 4 + quarantine demo first |
| No parity/leakage tests | RUB-03 loss | Pytest canaries + single code path |
| Plan demo only one track | RUB-04 loss | Script all three tracks |
| No versioned diff | RUB-04 loss | Diff viewer + version record |
| Demo overruns | RUB-05 loss | Timed rehearsal; cut non-essentials |
| Tool choices unexplained | RUB-05 loss | `09` in report |
| DPDP claims unsupported | RUB-02 loss | Control map + evidence + limitations |
| Fairness only stated | RUB-03 loss | Metrics + report + limitations |
| 8 MB exceeded | Submission risk | Exclude models/data; Drive link |

---

## 8. Final traceability audit

Before submission, verify:

1. Every row in `02-requirements-traceability-matrix.md` is `D` or `P` with evidence.
2. Every rubric component has report + prototype + demo + test evidence.
3. Every ambiguity in `14` is either resolved or explicitly flagged as an assumption.
4. Every proposed metric/target is labelled as proposed.
5. No requirement has been invented; design decisions are labelled `DD-xx`.

---

## 9. Related documents

- Requirements: `02-requirements-traceability-matrix.md`
- Roadmap/demo: `12-implementation-roadmap.md`
- Ambiguities: `14-ambiguities-and-open-questions.md`
- Architecture: `03-system-architecture.md`
