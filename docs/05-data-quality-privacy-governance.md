# 05 — Data Profiling, Quality Gates, Privacy & Governance

**Assignment task:** 3 — Data Profiling, Quality Gates & Privacy Scrubbing
**Requirements covered:** T3-01 … T3-12, BR-08/09, NFR-03/04/05/07/08, DR-04/05/08
**Status:** Architecture baseline. DPDP controls are proposed for HR/legal review; this is not legal advice.

---

## 1. Purpose

Define automated validation before data enters the feature pipeline, quarantine and fallback routing, PII detection/masking, RBAC, DPDP-aligned governance and audit. The goal is simple: **bad inputs must never silently corrupt plans, timelines or metrics.**

---

## 2. Quality gate pipeline

```mermaid
flowchart TD
    R["Incoming record/document"] --> G0{"G0 Integrity and format"}
    G0 -->|"fail"| Q["Quarantine"]
    G0 -->|"pass"| G1{"G1 Schema and types"}
    G1 -->|"fail"| Q
    G1 -->|"pass"| G2{"G2 Referential integrity"}
    G2 -->|"fail"| Q
    G2 -->|"pass"| G3{"G3 Version and effective date"}
    G3 -->|"fail"| Q
    G3 -->|"pass"| G4{"G4 Mandatory completeness"}
    G4 -->|"fail"| F["Fallback or quarantine"]
    G4 -->|"pass"| G5{"G5 Consistency and conflicts"}
    G5 -->|"fail"| H["Human review / quarantine"]
    G5 -->|"pass"| G6{"G6 PII and sensitive data"}
    G6 -->|"fail"| M["Mask, redact or quarantine"]
    G6 -->|"pass"| G7{"G7 Purpose and RBAC policy"}
    G7 -->|"fail"| Q
    G7 -->|"pass"| G8{"G8 Freshness and timeliness"}
    G8 -->|"fail"| F
    G8 -->|"pass"| G9{"G9 Business rules"}
    G9 -->|"fail"| Q
    G9 -->|"pass"| OK["Silver + provenance + audit"]
    F --> OK
    Q --> N["Notify data steward"]
    N --> REM["Remediate at source"]
    REM --> R
```

### 2.1 Gate catalogue

| Gate | Checks | Severity | Pass action | Fail action |
|---|---|---|---|---|
| **G0 Integrity/format** | File type/size, checksum, encoding, parseability, duplicate hash | Block | Continue | Quarantine `INTEGRITY_FAIL` |
| **G1 Schema/types** | Required fields, types, enums, patterns, ranges, date formats | Block | Continue | Quarantine `SCHEMA_FAIL` |
| **G2 Referential integrity** | `employee_id`, `role_id`, `jd_id`, `module_id`, prerequisite IDs exist; manager exists | Block | Continue | Quarantine `REF_FAIL` |
| **G3 Version/effective date** | Active JD/rubric/module version; effective window; not superseded; version present | Block for plans | Continue | Quarantine `VERSION_FAIL`; optional latest-approved fallback |
| **G4 Mandatory completeness** | Mandatory fields for the entity/track; missing schedule feed; missing reviewer | Block/fallback | Continue | Quarantine or approved fallback |
| **G5 Consistency/conflicts** | Rating vs summary contradiction; opposing interview recommendations; date overlaps; duplicate identities; unit mismatches | Block/flag | Continue | Quarantine or human review `CONFLICT` |
| **G6 PII/sensitive** | Direct identifiers, sensitive attributes, unmasked values in non-raw layers; PII in documents | Block/mask | Continue | Redact, mask, or quarantine `PII_EXPOSED` |
| **G7 Purpose/RBAC** | Declared purpose; consumer role; consent flag; data-sharing policy | Block | Continue | Quarantine/deny `POLICY_DENY` |
| **G8 Freshness** | Source timestamp age; schedule feed freshness; appraisal recency | Warn/fallback | Continue with flag | Fallback or provisional plan |
| **G9 Business rules** | Prerequisite DAG acyclic; capacity 0–168; end ≥ start; weights sum; pass threshold range; plan dates valid | Block | Continue | Quarantine/reject batch `BUSINESS_RULE` |
| **G10 Duplicate/identity** | Duplicate employee/document/module; conflicting versions | Warn/block | Deduplicate | Quarantine or merge with approval |

### 2.2 Validation technology

- **Pydantic models** for schema, types, enums, patterns and cross-field validation.
- **Rule configuration** in YAML/JSON for thresholds, mandatory fields and severity.
- **Pandera-style dataframe checks** (or equivalent Pandas validation) for tabular batches.
- **Custom business-rule validators** for DAG acyclicity, date logic, capacity and rubric weights.
- **PII detectors** (regex + checksum + optional local NER) applied before Silver/vector/logging.
- **Contract tests** against versioned source schemas.

### 2.3 Profiling before validation

Profiling runs on every batch and records:

| Profile | Metrics |
|---|---|
| Completeness | Null %, missing mandatory fields |
| Uniqueness | Duplicate rates by key |
| Validity | Pattern/range/enum failures |
| Consistency | Cross-field contradictions |
| Timeliness | Age vs expected freshness |
| Distribution | Min/max/mean/quantiles for numeric fields; top values for categorical |
| PII | Detected identifier counts by type/field |
| Drift | Compare to baseline distributions (PSI/KS) |

Profiles are stored as metadata and shown on the quality dashboard.

---

## 3. Quarantine and fallback routing

### 3.1 Quarantine lifecycle

```mermaid
stateDiagram-v2
    [*] --> Detected
    Detected --> Quarantined: record isolated + reason code
    Quarantined --> Triaged: steward reviews
    Triaged --> Remediation: source fix or approved override
    Triaged --> Discarded: approved discard
    Remediation --> Reprocessing: corrected record
    Reprocessing --> Closed: passes gates
    Reprocessing --> Quarantined: fails again
    Discarded --> Closed: audit recorded
    Closed --> [*]
```

| State | Meaning | Allowed actions |
|---|---|---|
| Detected | Gate failure observed | Auto-isolate |
| Quarantined | Record stored with reason codes; downstream blocked | View, assign, comment |
| Triaged | Steward assessed root cause | Remediate, discard, escalate |
| Remediation | Source/correction in progress | Edit source, re-upload |
| Reprocessing | Re-running gates | Pass → close; fail → quarantine |
| Closed | Resolved or discarded | Audit only |

**Rules:**
- Quarantined records are **never** used by features, plans or metrics.
- A plan that depends on a quarantined critical record is **blocked**, not silently generated.
- Overrides require data steward + data owner approval, justification and expiry.
- Every state change is audited.
- Quarantine reason codes are stable and machine-readable.

### 3.2 Fallback matrix

Fallback is allowed only for **non-critical** fields, must be visible, and must lower confidence.

| Missing/invalid input | Criticality | Fallback | Plan status | Approval |
|---|---|---|---|---|
| Employee ID/identity | Critical | None | Blocked | N/A |
| Active JD/version | Critical | Latest approved version if policy allows; else none | Blocked or flagged | L&D |
| Target role/competency matrix | Critical | None | Blocked | N/A |
| Learning module/rubric | Critical for that module | Exclude module; do not invent rubric | Partial plan | L&D |
| Manager/approver | Critical for approval | None | Pending approval | N/A |
| Schedule feed | Non-critical with caution | Last approved availability if ≤14 days old; else configured standard hours | Provisional | Manager confirms |
| Shift pattern | Non-critical | Last known pattern | Provisional | Manager confirms |
| Appraisal | Non-critical | Omit appraisal feature; use other evidence; lower confidence | Flagged | L&D |
| 360 feedback | Non-critical | Omit; lower confidence | Flagged | L&D |
| Resume parse | Non-critical | Use structured HR skills; manual review | Provisional | L&D |
| Week-1 note | Non-critical | Plan from JD only; mark local context missing | Flagged | Manager |
| PoC milestone dates | Critical for deadline | None | Blocked until dates confirmed | PoC manager |
| Feedback conflict | Critical for scoring | Retain both; no auto-average | Human review | SME/HR |
| PII exposure | Critical | Redact/mask; quarantine if unsafe | Blocked if identity at risk | Data steward |

**Fallback rules:**
- Never fabricate a value; use an approved, labelled default.
- Show "provisional" and the fallback reason in the UI.
- Record fallback in plan/timeline metadata.
- Require human confirmation before activation.

### 3.3 Quarantine record schema (proposed)

| Field | Type | Description |
|---|---|---|
| `quarantine_id` | UUID | Primary key |
| `source_system` | string | Origin |
| `source_record_id` | string | Source key |
| `raw_record_uri` | string | Bronze location |
| `record_hash` | string | Content hash |
| `entity_type` | string | employee/jd/module/etc. |
| `failed_gate_ids` | array | G0–G10 |
| `reason_codes` | array | Stable codes |
| `severity` | enum | block/warn |
| `detected_at` | timestamp | Detection time |
| `detected_by` | string | Service/run |
| `status` | enum | quarantined/triaged/remediating/reprocessed/closed |
| `assigned_to` | string | Steward |
| `resolution_notes` | text | Human notes |
| `resolved_at` | timestamp | Closure |
| `audit_correlation_id` | UUID | Trace |

### 3.4 Case 4 — malformed records and expected outcomes

The synthetic malformed case contains multiple independent defects so the gates can be demonstrated.

| Variant | Defect | Gate(s) | Expected outcome |
|---|---|---|---|
| M1 | JD referenced without a version | G3 | Quarantine `VERSION_MISSING`; plan blocked |
| M2 | Unmasked phone/email/Aadhaar-like value in a PoC brief | G6 | Redact; quarantine if raw PII cannot be safely masked |
| M3 | Appraisal overall rating 5 but summary says "consistently below expectations" | G5 | Quarantine/flag `CONFLICT`; human review |
| M4 | Interview feedback says "strong hire" and "do not hire" in same record | G5 | Quarantine/flag `CONFLICT`; no auto-average |
| M5 | Missing schedule/availability feed | G4/G8 | Provisional plan with configured fallback + manager confirmation |
| M6 | Outdated rubric version | G3 | Use latest approved rubric or quarantine if none |
| M7 | Prerequisite cycle (A→B→A) in catalogue batch | G9 | Reject catalogue batch; no plan uses it |
| M8 | Assignment end date before start date | G1/G5 | Quarantine `DATE_INVALID` |
| M9 | Duplicate employee record with conflicting department | G2/G10 | Quarantine `DUPLICATE_IDENTITY`; steward merge |
| M10 | Missing manager/approver | G4 | Plan pending approval; cannot activate |

**Demo expectation:** M1–M4 and M7 are shown as **quarantined**; M5 shows a **provisional fallback**; M6 shows **version remediation**. This proves pass vs quarantine handling.

---

## 4. PII and sensitive data handling

### 4.1 Classification

| Class | Examples | Handling |
|---|---|---|
| **Public** | Published course titles | No restriction |
| **Internal** | Module descriptions, role levels | Authenticated employees |
| **Confidential** | Plans, availability, project history, PoC briefs | Need-to-know roles; masked where possible |
| **Restricted** | Interview notes, appraisals, 360 raw comments, promotion committee inputs, PII, health/disability | Explicit role + purpose; field-level masking; audit |

### 4.2 Direct and sensitive identifiers

| Type | Detection | Storage/masking |
|---|---|---|
| Name | NER/dictionary | Tokenized in analytics/logs; visible to authorized manager/HR |
| Email | Regex + domain check | Masked (e.g., `a***@example.com`) in non-privileged views |
| Phone | Regex + country format | Masked; last 2 digits only |
| Address | NER/pattern | Redacted in vector/logs; restricted Silver |
| Date of birth | Date pattern + context | Masked; age band only where needed |
| Aadhaar-like | 12-digit pattern + checksum heuristic | **Never** stored in Silver/vector/logs; redact/quarantine |
| PAN-like | 10-char pattern | Redact; restricted |
| Passport/bank | Pattern/context | Redact; restricted |
| Employee ID | Known pattern | Pseudonymous internal ID; not displayed publicly |
| Gender/caste/religion/marital status/disability | Structured fields/NER | **Excluded from features**; restricted access; not used in scoring |
| Photos/biometrics | File type/metadata | Not ingested by default; if present, quarantine |

> Aadhaar/PAN patterns are used only for **detection and redaction** in synthetic data. No real identifiers are used.

### 4.3 Masking techniques

| Technique | Use |
|---|---|
| Redaction | Remove PII from documents/chunks before embedding/logging |
| Tokenization | Replace identifiers with stable tokens for joins/analytics |
| Pseudonymization | Replace employee identifiers with case tokens in analytics |
| Hashing | Store hashes for dedup/audit without exposing values |
| Field-level masking | UI/API returns masked values based on role |
| Aggregation/small-cell suppression | Prevent re-identification in reports |

### 4.4 PII control points

| Stage | Control |
|---|---|
| Ingestion | Detect/classify; reject unsupported sensitive files; restrict Bronze |
| Bronze | Encrypted/restricted; access logged; no broad queries |
| Silver | Mask/tokenize; sensitive fields segregated |
| Vector | Redact before chunking/embedding; no PII in embeddings |
| Logs | Redaction filter; no raw notes/PII |
| UI | Role-based field masking; no download of restricted fields |
| Exports | Approval + watermark + audit |
| Backups | Encrypted; same access controls |

---

## 5. RBAC and field-level access

### 5.1 Role model

| Role | Scope | Key permissions |
|---|---|---|
| Employee | Self | View own plan/timeline/evaluations; submit evidence; request change; view own masked profile |
| Reporting manager | Team | View team plans/aggregates; approve plans; confirm capacity; view relevant evidence |
| Hiring manager | New-hire case | View onboarding case; confirm Week-1 expectations |
| PoC manager | Assignment | Create assignment; view PoC plan; approve scope/deadline changes |
| L&D partner | Catalogue + plans | Manage modules/rubrics; approve plans; resolve escalations; view analytics |
| SME assessor | Assigned evaluations | View assigned evidence; score rubric; sign off |
| HR / People Ops | HR data + process | Manage employee data; promotion cycles; policy; restricted committee data |
| Promotion committee | Promotion cases | View advisory dossier; record decision (human) |
| Compliance auditor | Audit/evidence | Read-only audit, access and DPDP evidence; masked PII |
| Data steward | Quality | View/resolve quarantine; reprocess; no business approval |
| Platform admin | Operations | Health/logs/config; no standing access to restricted HR content |

### 5.2 Permission matrix (data domains)

Legend: **V** view, **E** edit, **A** approve, **–** no access, **M** masked view.

| Data domain | Employee | Manager | L&D | SME | HR | Committee | Auditor | Steward | Admin |
|---|---|---|---|---|---|---|---|---|---|
| Own profile | V/E | V | V | – | V/E | – | M | M | – |
| Team profiles | – | V/M | V/M | – | V | – | M | M | – |
| Resume | V | V/M | V/M | – | V | V/M | M | M | – |
| Interview notes | – | – | M | – | V | – | M | – | – |
| Appraisal raw | – | M | M | – | V | V/M | M | – | – |
| 360 raw comments | – | – | M | – | V | V/M | M | – | – |
| Promotion committee inputs | – | – | M | – | V | V | M | – | – |
| Calendar/availability | V (own) | V (team) | V | – | V | – | M | – | – |
| Learning catalogue | V | V | V/E/A | V | V | V | V | V | V |
| Plans/timelines | V (own) | V/A (team) | V/A | V (assigned) | V | V/M | V | – | – |
| Evaluations | V (own) | V (team) | V | V/E/A (assigned) | V | V/M | V | – | – |
| Quarantine | – | – | V | – | V | – | V | V/E | V |
| Audit logs | – | – | M | – | M | – | V | M | V |
| Config/policies | – | – | V | – | V | – | V | – | V/E |

**Field-level rules:**
- Interview notes, 360 comments, promotion committee inputs and calendar details are **never** returned to roles marked `–`.
- Masked (`M`) values are redacted or aggregated; unmasking requires an approved, time-bound exception.
- Managers see team plans but not peers' confidential feedback.
- SMEs see only evidence for assigned evaluations.
- Auditors see metadata and masked samples, not raw content.

### 5.3 Enforcement points

1. **API gateway/controller:** authentication, role, purpose header.
2. **Service layer:** policy checks before business logic.
3. **Repository/query layer:** row filters and field projections.
4. **Serialization:** field-level masking.
5. **UI:** hide unauthorized fields; never rely on UI alone.
6. **Export/download:** additional approval and audit.
7. **Vector retrieval:** metadata access-class filter before returning chunks.
8. **Logs:** redaction middleware.

### 5.4 Access governance

- Least privilege; role grants time-bound where possible.
- Quarterly access reviews (proposed).
- Break-glass access with justification, expiry and audit.
- Segregation of duties: platform admin cannot approve business decisions.
- No shared accounts in production; demo accounts clearly labelled.

---

## 6. DPDP-aligned governance

> **Disclaimer:** This is an engineering control map, not legal advice. HR/legal must confirm applicability, consent language, retention and cross-border posture.

### 6.1 Control mapping

| DPDP principle/obligation | Platform control | Evidence |
|---|---|---|
| **Notice and consent** | Purpose-specific consent flags; consent notice; withdrawal workflow; consent version stored | Consent record + audit |
| **Purpose limitation** | Purpose registry; API `purpose` binding; policies deny unrelated use | Access logs + policy config |
| **Data minimization** | Only required fields collected; PII redaction; vector chunks redacted | Data inventory + scans |
| **Accuracy** | Validation gates; correction workflow; effective dates | Quality reports |
| **Storage limitation** | Per-class retention; deletion jobs; legal hold | Retention report |
| **Security safeguards** | RBAC, masking, encryption, audit, incident process | Security controls + tests |
| **Data principal rights** | Access/correction/erasure request workflow; grievance channel | Request log + SLA |
| **Breach notification** | Incident runbook; detection; notification process | Incident record |
| **Cross-border transfer** | Local-only processing by default; no external paid APIs; vendor review if changed | Architecture + config |
| **Significant Data Fiduciary duties** | DPO/DPIA/audit if applicable; not assumed for prototype | Governance decision |
| **Children's data** | Not applicable to employee dataset | Scope statement |
| **Consent manager** | Out of scope for prototype | Scope statement |

### 6.2 Consent model (proposed)

| Purpose | Consent required? | Withdrawal effect |
|---|---|---|
| Onboarding plan generation | Employment-related; confirm policy basis | Plan generation stops; HR process fallback |
| Promotion development plan | Yes/confirm policy basis | Development plan stops; promotion process unaffected |
| 360/appraisal use in AI recommendation | Yes, where required | Exclude from features; human-only review |
| Vector indexing of notes | Yes | Remove chunks; rebuild index |
| Analytics/aggregation | Notice; aggregated only | Exclude from analytics |
| Model training/fine-tuning | Explicit consent + approval | Not used; no training without consent |

**Rules:** consent is recorded with version, timestamp, purpose and scope; withdrawal is honoured within a defined SLA; legal basis is determined by HR/legal, not by the platform.

### 6.3 Data principal rights workflow (proposed)

1. Request received via HR/portal.
2. Identity verification by HR.
3. Locate data via lineage/registry.
4. Access: provide masked/structured copy; correction: update source of truth; erasure: delete/anonymize where lawful.
5. Propagate to Silver/vector/features/plans as applicable; retain audit evidence.
6. Respond within policy SLA; log every step.

### 6.4 Retention (proposed, requires approval)

| Data class | Proposed retention | Notes |
|---|---|---|
| Bronze raw PII | 90 days after successful Silver build | Restricted; then delete |
| Silver employee/evidence | 1 year after employment end or policy | Legal hold overrides |
| Plans/timelines | 3 years after plan end | Audit/business need |
| Evaluations | 3 years | Skill/audit evidence |
| Audit logs | 7 years or policy | Tamper-evident |
| Vector chunks | Life of document version + 1 year | Rebuildable |
| Feature snapshots | 1 year / model lifecycle | Versioned |
| Quarantine records | 1 year after closure | Quality evidence |
| Consent records | Life of processing + 3 years | Legal evidence |

**Open:** AMB-08 requires HR/legal confirmation.

---

## 7. Audit trail

### 7.1 Audit events

| Event | Captured fields |
|---|---|
| Data access | actor, role, purpose, entity, fields, timestamp, outcome |
| Data change | before/after hash, source, actor, reason |
| Approval/rejection | entity, version, approver, comments, timestamp |
| Quarantine/reprocess | record, gate, reason, resolution, actor |
| Plan/timeline change | plan/version, diff, event, approver |
| Access exception | grantee, scope, purpose, expiry, approver |
| Export/download | entity, fields, destination, actor, approval |
| Config/policy change | before/after, actor, version |
| Drift alert/review | metric, threshold, decision, owner |

### 7.2 Audit integrity

- Append-only table; application roles cannot update/delete.
- Hash chain: `event_hash = H(previous_hash + canonical_event)`.
- Daily anchor hash stored separately.
- Correlation ID links business action to pipeline runs.
- Audit retention independent of business data deletion.
- Auditor read-only access; exports watermarked.

---

## 8. Governance roles and RACI

| Activity | Data owner (HR/L&D) | Data steward | Platform owner | DPO/Legal | Security |
|---|---|---|---|---|---|
| Define data contracts | A | R | C | C | C |
| Quality thresholds | A | R | C | – | – |
| Quarantine resolution | C | R/A | C | – | – |
| Access policy | A | C | R | C | C |
| Consent/notice | A | C | C | R | C |
| Retention/deletion | A | R | C | C | C |
| Incident/breach | C | C | R | A | R |
| Drift review | A | C | R | – | – |
| Audit evidence | C | C | R | C | A |

R = responsible, A = accountable, C = consulted.

---

## 9. Quality and governance KPIs

| KPI | Definition | Proposed target |
|---|---|---|
| Gate pass rate | Records passing all gates / total | ≥98% |
| Quarantine rate | Quarantined / ingested | ≤2% (valid synthetic data) |
| Quarantine MTTR | Mean time to resolve | ≤2 business days |
| False quarantine rate | Wrongly quarantined / quarantined | ≤2% |
| PII exposure incidents | Unmasked PII in logs/UI/exports | 0 |
| RBAC violations | Denied unauthorized accesses | 0 successful; all attempts logged |
| Consent coverage | Records with valid purpose/consent | 100% |
| Retention compliance | Records past retention / eligible | 0 |
| Audit completeness | High-impact actions with audit record | 100% |
| Access review completion | Reviews completed on time | 100% |

---

## 10. Acceptance criteria

- [ ] Gates G0–G10 are defined with severity and routing.
- [ ] Quarantine lifecycle prevents downstream use.
- [ ] Fallback is explicit, labelled and approval-gated.
- [ ] Case 4 variants produce expected pass/quarantine/fallback outcomes.
- [ ] PII detection covers direct and sensitive identifiers.
- [ ] Masking is applied before vector indexing and logging.
- [ ] RBAC matrix covers all personas and restricted fields.
- [ ] DPDP controls are mapped to evidence.
- [ ] Audit trail is append-only, hash-chained and queryable.
- [ ] Retention and consent decisions are flagged for HR/legal approval.

---

## 11. Related documents

- Ingestion/storage: `04-data-ingestion-and-storage.md`
- Feature safeguards: `06-feature-store-skew-leakage-fairness.md`
- Dataset malformed variants: `11-synthetic-dataset-schema.md`
- Ambiguities: `14-ambiguities-and-open-questions.md`
