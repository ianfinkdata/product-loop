# PRD / BRD Document Templates

Select the template that fits the initiative size:
- **Template A (Lean):** Single combined `PRD_BRD.md` for small-to-medium features, scripts, or focused enhancements.
- **Template B (Full Split):** Separate `BRD.md` and `PRD.md` for larger, multi-phase, or cross-functional projects.

---

## Template A — Lean Combined `PRD_BRD.md`

```markdown
# PRD / BRD: <Project or Feature Name>

- **Status:** Draft | In Review | Approved
- **Owner:** <Name / Role>
- **Date:** YYYY-MM-DD
- **Related Issue / Link:** <Issue # or URL, if any>
- **Usage Cadence & Reusability *(Mandatory)*:** One-time | Recurring (→ package as Agent Skill) | Reusable / Scheduled (→ configure Skill + GitHub Action)

## 1. Problem Statement
- **Who is impacted:** <User, operator, or team>
- **Current pain / gap:** <Concrete description of what is broken, slow, or missing>
- **Status quo (cost of doing nothing):** <What happens if we don't solve this>

## 2. Expected Value & ROI
| Value Dimension | Baseline (Today) | Target (Post-Delivery) | Estimated Savings / Impact | Confidence / Assumptions |
|---|---|---|---|---|
| **Time** | <e.g., 45 min/week manual> | <e.g., <2 min automated> | <e.g., ~37 hrs/year> | <State frequency & basis> |
| **Cost** | <e.g., $X/mo or N/A> | <e.g., $Y/mo> | <e.g., $Z/year saved> | <State pricing/rate basis> |
| **Quality / Risk / Other** | <e.g., manual drift, missed errors> | <e.g., deterministic checks> | <e.g., zero silent failures> | <State assumption> |

## 3. Unit of Work & Progress Tracking
- **Primary Unit of Work:** <e.g., 1 PBIP model summarized / 1 workflow step automated / 1 claim module completed>
- **Total Scope / Target:** <e.g., 5 models, 9 modules, or 100% of weekly runs>
- **Progress Formula / Cadence:** <How progress is measured and reviewed>

| Milestone | Unit-of-Work Target | Verification / Done Signal |
|---|---|---|
| M1 — <Name> | <Countable output> | <How we verify it> |
| M2 — <Name> | <Countable output> | <How we verify it> |

## 4. Scope
### In Scope (v1)
- <Item 1>
- <Item 2>

### Out of Scope (Non-Goals)
- <Explicitly excluded item 1>
- <Explicitly excluded item 2>

## 5. Functional & Non-Functional Requirements
- **FR-1:** <Specific, testable behavior>
- **FR-2:** <Specific, testable behavior>
- **NFR-1:** <Constraint: performance, offline/local, security, compatibility>

## 6. Acceptance Criteria (Definition of Done)
- [ ] <Observable, verifiable check 1>
- [ ] <Observable, verifiable check 2>

## 7. Open Questions & Assumptions
- `[ASSUMPTION]` <Any assumption used for scope or value math>
- `[OPEN QUESTION]` <Any unresolved decision needed before/during build>
```

---

## Template B — Full Split (`BRD.md` + `PRD.md`)

### `BRD.md` (Business Requirements Document)

```markdown
# BRD: <Initiative Name>

- **Status:** Draft | In Review | Approved
- **Sponsor / Owner:** <Name>
- **Date:** YYYY-MM-DD

## 1. Executive Summary & Problem Statement
<Concise statement of the business problem, who experiences it, why now, and the cost of inaction.>

## 2. Stakeholders & Beneficiaries
| Role / Persona | Current Pain | Desired Outcome |
|---|---|---|
| <Persona 1> | <Pain> | <Outcome> |

## 3. Expected Value & Business Case
| Value Dimension | Baseline | Target | Quantified Impact | Assumptions |
|---|---|---|---|---|
| **Time Savings** | | | | |
| **Cost Savings / Avoidance** | | | | |
| **Quality / Risk / Strategic Value** | | | | |

## 4. Unit of Work & Success Metrics (KPIs)
- **Primary Unit of Work:** <Atomic countable unit tracking delivery toward the business outcome>
- **Leading Indicators:** <Metrics visible during build/rollout>
- **Lagging Indicators:** <Outcome metrics post-launch>

## 5. Scope Boundaries & Constraints
- **In Scope:** <High-level capabilities>
- **Out of Scope:** <Explicit exclusions>
- **Constraints & Dependencies:** <Budget, timeline, tooling, compliance, security>

## 6. Risks & Mitigations
| Risk | Likelihood / Impact | Mitigation |
|---|---|---|
| <Risk 1> | <Med / High> | <Mitigation> |
```

### `PRD.md` (Product Requirements Document)

```markdown
# PRD: <Initiative Name>

- **Status:** Draft | In Review | Approved
- **Companion BRD:** [BRD.md](./BRD.md)
- **Date:** YYYY-MM-DD

## 1. Objective & Problem Recap
<2–3 sentences linking product capabilities back to the BRD problem statement and primary unit of work.>

## 2. User Workflows & Experience
1. **Primary Flow:** <Step-by-step happy path>
2. **Edge / Failure Flows:** <How errors, empty states, or retries behave>

## 3. Functional Requirements
| ID | Priority | Requirement | Tied Unit of Work / Milestone |
|---|---|---|---|
| FR-1 | Must | <Testable requirement> | M1 |
| FR-2 | Should | <Testable requirement> | M2 |

## 4. Non-Functional Requirements
- **Performance / Latency:** <Target>
- **Reliability / Idempotency:** <Target>
- **Security / Privacy:** <Target>
- **Maintainability / Portability:** <Target>

## 5. Unit-of-Work Breakdown & Delivery Plan
| Milestone | Unit-of-Work Deliverable | Exit / Acceptance Criteria |
|---|---|---|
| M1 | <Deliverable> | <Testable criteria> |
| M2 | <Deliverable> | <Testable criteria> |

## 6. Acceptance Criteria (Definition of Done)
- [ ] <Verifiable check 1>
- [ ] <Verifiable check 2>

## 7. Open Questions & Assumptions
- `[OPEN QUESTION]` <Unresolved item>
- `[ASSUMPTION]` <Stated assumption>
```
