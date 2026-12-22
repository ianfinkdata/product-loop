# Business Requirements Document (BRD) — Cross-Lifecycle Sales Pipeline, Revenue & Operational Action Visibility (`crossfilter_demo`)

> **Provenance & Reverse-Engineering Notice:** This document was created by
> duplicating `brd_template.md` *(see `.agents/skills/prd-brd-requirements/references/templates.md`)* and reverse-engineering the
> current-state [`crossfilter_demo`](../../../shared/PBIP_Files/crossfilter_demo/) project.
> It focuses strictly on **business needs, outcomes, and rules**—excluding
> technical implementation details. Where business intent, stakeholders, or
> strategic urgency were not explicitly documented in existing repository notes,
> they are marked as **`[Inferred from current-state artifact]`**.

> **Purpose:** Establish the business challenge, why it matters, and the
> outcomes a response should achieve. Keep this document solution-neutral until
> the problem and desired results are understood.

## Document information

| Field | Details |
|---|---|
| Initiative / project | Cross-Lifecycle Sales Pipeline, Revenue & Operational Action Visibility (`crossfilter_demo`) |
| Owner | Commercial Leadership & Revenue Operations `[Inferred from current-state artifact]` |
| Status | Draft — Reverse-Engineered from Current State |
| Version / last updated | v1.0 / 2026-11-15 |
| Related resources | [Product Requirements Document](crossfilter_demo_prd.md), [Schema Decoder Key](cross-filter-schema-decoder.md), `crossfilter_sales` summary *(regenerate on demand via `pbip-summary`)* |

## 1. Problem or challenge statement

### Summary

Commercial, finance, and operational teams manage customer deals across one
continuous lifecycle, yet the information describing that lifecycle sits across
four separate business processes: sales pipeline progression, revenue booking and
recognition, sales compensation splits, and cross-functional deal/onboarding
tasks. Because each process only applies to deals at specific points in their
journey, evaluating one area in isolation—or forcing strict matches across all
four—causes critical deals to disappear from totals, distorts win rates and
revenue pacing, and hides how operational bottlenecks affect commercial and
financial results. `[Partially inferred from current-state artifact: problem framing synthesized from cross-domain business logic and docs/cross-filter-schema-decoder.md]`

### Who is affected?

- **Executive & Commercial Sales Leadership** `[Inferred from current-state artifact]` — needs an accurate view of active pipeline value, probability-weighted forecast, win rate, and revenue booked across lifecycle stages without losing visibility into deals that have completed onboarding or closed out.
- **Finance & Revenue Accounting** `[Inferred from current-state artifact]` — tracks contractually booked Annual Recurring Revenue (ARR), current-year recognized revenue against annual targets, year-over-year performance, and deferred revenue schedules across won and late-stage deals.
- **Cross-Functional Deal & Onboarding Operations** (Sales, Solutions Architecture, Legal, Customer Success) `[Observed roles in current workflow attributes; business pain inferred]` — executes tasks such as technical proofs of concept, security reviews, legal redlines, and executive sponsor meetings, and needs to understand which open tasks or blockers put pipeline value and revenue recognition at risk.
- **Sales Operations & Compensation Teams** `[Inferred from current-state artifact]` — administers commissionable values, rep/overlay split allocations, incentive tiers, and payout approvals across won and onboarded deals, and needs to see how deal execution steps align with payout exposure.

### Current state

Today, a customer opportunity moves through six canonical lifecycle stages
grouped into four operational categories:

| Lifecycle Stage | Executive Group | Operational Tasks Present? | Revenue Schedule Present? | Compensation Split Present? |
|---|---|---|---|---|
| Discovery | Pipeline | Yes | No | No |
| Solutioning | Pipeline | Yes | No | No |
| Negotiation | Pipeline | Yes | Partial (~15%) | No |
| Closed Won - Pending Onboarding | W-Pending OB | Yes (handoff/onboarding) | Yes | Yes |
| Onboarded - Active Customer | W-Active | No (queue exited) | Yes | Yes |
| Closed Lost | Closed Lost | No | No | No |

Because participation across downstream processes is intentionally sparse:

- Early-stage deals (`Discovery`, `Solutioning`) carry active operational tasks
  and estimated deal value, but have no booked revenue or compensation records.
- Late-stage `Negotiation` deals have active tasks and partial draft revenue
  schedules (~15% of negotiation deals), creating partial overlap between
  pre-close work and financial schedules.
- Deals in `Closed Won - Pending Onboarding` participate in all three downstream
  processes simultaneously (onboarding tasks, revenue schedules, and
  compensation splits).
- Fully `Onboarded - Active Customer` deals have exited the operational task
  queue entirely (zero tasks), yet remain essential to total booked revenue,
  recognized revenue, and commission payouts.
- `Closed Lost` deals exist only as core opportunity records, yet must remain
  visible so win-rate denominators accurately reflect all resolved deals.

Without unified cross-domain visibility, filtering or analyzing by operational
workflow attributes risks accidentally excluding `Onboarded` revenue and
`Closed Lost` outcomes, leaving leadership with an incomplete picture of the
business.

### Evidence

- **Observed portfolio distribution (1,000-opportunity reference portfolio):**
  - 480 opportunities in active pipeline (`160` Discovery, `180` Solutioning,
    `140` Negotiation), `130` Closed Won - Pending Onboarding, `190` Onboarded -
    Active Customer, and `200` Closed Lost.
  - Only `610` of `1,000` opportunities have operational workflow tasks (`840`
    tasks total), `340` have revenue recognition schedules (`461` schedule lines
    covering Subscription ARR, Professional Services, and Platform Add-ons), and
    `320` have compensation split records (`451` payee split lines).
- **Observed cross-domain metrics in the current model:** Current business
  definitions explicitly pair standard pipeline/revenue measures with
  action-filtered counterparts (such as booked revenue with actions, recognized
  revenue with actions, commission payout with actions, pipeline value blocked,
  and revenue with active blockers), demonstrating that cross-process visibility
  cannot rely on naive single-table views.
- **Observed dual-role domain pattern:** Documentation in
  [`cross-filter-schema-decoder.md`](cross-filter-schema-decoder.md)
  notes that this hub-and-satellite lifecycle pattern is also intended as a
  repeatable business model template across non-sales domains (such as
  healthcare clinical episodes, insurance claims, and capital work orders).

## 2. Why it matters

Leaving pipeline, financial recognition, compensation, and operational task data
disconnected creates real commercial and governance risks:

| Impact area | Current evidence or estimate | Source / confidence |
|---|---|---|
| **Revenue pacing & target visibility** | Executive leadership monitors current-year recognized revenue against an aggressive growth benchmark of **125% of prior-year revenue (Target)** and **145% of prior-year revenue (Stretch)**, alongside month-over-month comparisons. Blind spots across pending-onboarding vs. active-customer cohorts obscure whether revenue targets are on track. | Observed target ratios in current metrics; business impact `[Inferred from current-state artifact]` (Medium confidence) |
| **Stalled pipeline & blocker exposure** | Operational tasks flagged as critical blockers across Legal, Security, Solutions Architecture, and Customer Success can stall deal closure and revenue recognition; the current business catalog tracks blocked pipeline %, blocked pipeline value, open blocker counts, and revenue encumbered by blockers. | Observed metric definitions in current model; urgency `[Inferred from current-state artifact]` (Medium confidence) |
| **Forecast & win-rate accuracy** | Excluding `Onboarded` or `Closed Lost` deals during operational slicing breaks win-rate calculations (both deal-count win rate and value-weighted win rate) and understates total closed-won revenue. | Observed lifecycle coverage matrix in `cross-filter-schema-decoder.md` (High confidence) |
| **Compensation & handoff governance** | With ~40% of won deals involving multi-rep splits (Primary Owner + Technical Specialist/Overlay) and a distinct `Closed Won - Pending Onboarding` handoff state (`130` deals), leadership needs clean separation between deals booked-but-not-yet-onboarded and fully active customers. | Observed split distribution and status groupings (High confidence) |
| **Cross-vertical repeatability** | Standardizing this lifecycle reporting pattern allows the organization to reuse one proven business framework across other multi-stage operational domains without re-inventing reporting logic. | Observed in `cross-filter-schema-decoder.md` (High confidence) |

### Timing and urgency

`[Inferred from current-state artifact]` Monthly revenue pacing against current
year-to-date targets (`CY Target` and `CY Stretch`), active month-to-date deal
breakdowns (`Start of Month` focus), and ongoing onboarding handoffs require
timely visibility during regular commercial review cadences (weekly pipeline
calls, monthly close reviews, and quarterly calendar planning).

## 3. Desired business outcomes

| Outcome | Measure / indicator | Baseline | Target or direction | Measurement owner |
|---|---|---|---|---|
| **Complete, undistorted lifecycle visibility** | Accurate tracking of opportunities, booked ARR, and recognized revenue across all 4 executive status groups (`Pipeline`, `W-Pending OB`, `W-Active`, `Closed Lost`) | Disconnected or single-process views drop sparse stages (`Onboarded` or `Closed Lost`) `[Inferred]` | 100% inclusion of applicable lifecycle stages in executive totals and win-rate denominators | Revenue Operations `[Inferred]` |
| **Annual recognized revenue growth pacing** | Current-year-to-date recognized revenue vs. prior-year recognized revenue on a monthly and cumulative basis | Prior-year (LY) recognized revenue baseline | Achieve **125% of prior-year recognized revenue** (Target) with **145%** upside (Stretch) | Commercial Leadership & Finance `[Inferred]` |
| **Operational bottleneck accountability** | Visibility into active pipeline and recognized revenue stalled by critical blocker tasks, plus task completion rate and aging (`days open`) | Unconnected task tracking `[Inferred]` | Timely identification and escalation of open blockers across Legal, Security, SA, and CS | Deal Operations & CS Leadership `[Inferred]` |
| **Accurate win-rate & forecast quality** | Unweighted pipeline, probability-weighted pipeline, count-based win rate, and value-weighted win rate | Unweighted or incomplete stage summaries `[Inferred]` | Single trusted calculation covering both `W-Pending OB` and `W-Active` as won deals | Sales Leadership & Sales Ops `[Inferred]` |
| **Clear metric transparency for consumers** | Self-service access to plain-language definitions for business terms and calendar rules inside the reporting experience | Ad-hoc tribal knowledge `[Inferred]` | All surfaced calendar/report attributes documented in an in-report reference view | Analytics Steward `[Inferred]` |

## 4. Stakeholders and decision roles

`[All stakeholder role assignments below are inferred from the business domains, teams, and metrics present in the current-state project.]`

| Person / role / group | Interest or responsibility | Decision or contribution |
|---|---|---|
| **Commercial / VP of Sales Leadership** | Monitors active pipeline, weighted forecast, win rate, booked ARR by status, and YTD revenue pacing vs. target/stretch | Approver for commercial KPIs, status groupings, and growth targets (125% / 145%) |
| **Finance & Revenue Accounting** | Validates booked ARR, recognized vs. deferred revenue classification, and YoY monthly recognition trends | Subject-matter expert and approver for revenue recognition rules |
| **Cross-Functional Deal & Onboarding Teams** (Solutions Architecture, Legal, Security, Customer Success) | Resolves pre-close technical/legal tasks and executes post-close onboarding handoffs | Contributors on workflow task definitions, blocker criteria, and aging thresholds |
| **Sales Operations & Compensation Administration** | Manages territory/segment attribution, split credit rules, commission tiers, and payout approvals | Subject-matter expert for compensation rules, win-rate definitions, and pipeline hygiene |
| **Analytics / BI Product Steward** | Maintains metric consistency, visual clarity, calendar alignment, and reusable cross-domain blueprint | Responsible for delivering and documenting the reporting experience |

## 5. Business requirements

| ID | Requirement | Rationale / outcome supported | Priority | Acceptance evidence |
|---|---|---|---|---|
| **BR-01** | **Unified opportunity lifecycle tracking:** The solution must track every tracked opportunity across all six lifecycle states (`Discovery`, `Solutioning`, `Negotiation`, `Closed Won - Pending Onboarding`, `Onboarded - Active Customer`, `Closed Lost`) and roll them up into four executive summary groups (`Pipeline`, `W-Pending OB`, `W-Active`, `Closed Lost`). | Prevents onboarded customers and lost deals from vanishing when analyzing active pipeline or operational tasks; distinguishes deals awaiting onboarding from active customers. | Must | Executive breakdown totals reconcile all 4 status groups without dropping sparse stages. |
| **BR-02** | **Revenue booking, recognition, and growth pacing:** The business must be able to measure contractually booked ARR, recognized revenue (current year-to-date and prior year), deferred revenue, and annual performance against a **125% YoY Target** and **145% YoY Stretch**. | Enables Finance and Commercial Leadership to monitor revenue realization and YoY momentum at both monthly and annual levels. | Must | Executive view clearly displays Booked ARR, CY vs. LY Recognized Revenue by month, and CY progress against Target (125%) and Stretch (145%). |
| **BR-03** | **Cross-domain operational task & blocker impact:** The business must be able to evaluate how operational workflow actions—and specifically critical blockers across owning teams (Sales, SA, Legal, CS)—affect pipeline value, deal counts, booked revenue, recognized revenue, and commission payouts, without corrupting non-task portfolio metrics. | Connects operational bottlenecks directly to financial and pipeline impact so teams prioritize high-value blockers. | Must | Action-scoped metrics (e.g., pipeline blocked, revenue with blockers, booked revenue with actions) coexist cleanly alongside unconstrained portfolio totals. |
| **BR-04** | **Pipeline valuation & win-rate governance:** The business must be able to track active pipeline value, stage-probability-weighted pipeline value, average deal size, and win rates (both by opportunity count and by deal value), treating both `Closed Won - Pending Onboarding` and `Onboarded - Active Customer` as won outcomes. | Ensures forecast realism and consistent win-rate math across leadership reviews. | Must | KPI summaries display Active Pipeline, Weighted Pipeline, and Win Rate consistent with resolved Won / (Won + Lost) rules. |
| **BR-05** | **Sales compensation & split attribution:** The business must be able to track commissionable value, split percentages across Primary Owner and Technical/Overlay roles, commission rates, incentive plan tiers, payout statuses (`Pending Approval`, `Approved`, `Paid`), and payouts associated with operational action records. | Supports compensation transparency and links rep incentive payouts back to underlying opportunity lifecycle health. | Should | Compensation metrics are defined and available for commercial and Sales Ops analysis across won and onboarded deals. |
| **BR-06** | **Dual-date business analysis (Close vs. Created):** The business must evaluate revenue and pipeline primarily by target/actual close date while preserving the ability to analyze new opportunity creation volume by created date, plus task due dates, revenue recognition dates, and payout dates. | Supports both revenue/close forecasting and top-of-funnel intake analysis on a common calendar. | Should | Close-date analysis works seamlessly alongside an explicit created-opportunity count metric. |
| **BR-07** | **Standardized calendar & period visibility:** The business must share a consistent calendar reference supporting calendar years, quarters (`Q1`–`Q4`), fiscal quarters, month boundaries (`Start of Month`), and week boundaries (`Start of Week` on Monday). | Aligns commercial reviews, monthly cutoffs, and quarterly planning across teams without calendar ambiguity. | Must | Dedicated calendar reference view renders all quarters with week/day alignment and clear start-of-month callouts. |
| **BR-08** | **In-report business glossary & transparency:** Report consumers must be able to look up plain-language definitions for fields and metrics directly within the reporting workspace. | Reduces misinterpretation of dates, metrics, and lifecycle rules by business users. | Should | Reference view surfaces human-readable attribute names and descriptions to users. |

## 6. Scope

### In scope

- Business tracking of opportunities across `North America`, `EMEA`, `APAC`, and
  `LATAM` regions; `Enterprise`, `Mid-Market`, and `SMB` market segments; and
  acquisition channels (`Inbound`, `Outbound`, `Partner`, `Referral`).
- Executive visibility into current-month lifecycle breakdown (`Pipeline`,
  `W-Pending OB`, `W-Active`, `Closed Lost`), annual revenue target/stretch
  pacing, monthly YoY recognized revenue comparison, and booked revenue by
  status.
- Cross-domain analytical coverage of operational workflow tasks/blockers and
  sales compensation splits in the shared business metric catalog.
- Reference calendar and field-definition visibility for business users.
- Reuse of the underlying hub-and-satellite business model as an architectural
  pattern across analogous enterprise domains.

### Out of scope

- Live write-back to CRM, ERP, billing, or commission payout execution systems
  (this is an analytical visibility solution, not a system of record for deal
  edits or payroll disbursement). `[Inferred from current-state artifact]`
- Individual customer-level contract redlining or task-assignment workflow
  management (users view aggregated action/blocker impact, not an interactive
  ticketing inbox). `[Inferred from current-state artifact]`
- Segment- or region-specific custom growth quotas (the current state applies a
  uniform 125% Target and 145% Stretch multiplier over prior year).
  `[Observed in current-state metrics; confirmation needed]`
- Production-scale historical archiving beyond the active reporting window
  (current reference workspace operates on a curated 1,000-opportunity portfolio
  and 2-year calendar window).

## 7. Assumptions, constraints, and dependencies

### Assumptions to validate

- **Target & stretch multipliers:** `[Inferred / Needs business sign-off]`
  Annual revenue Target is defined as **125%** of prior-year recognized revenue
  and Stretch as **145%** of prior-year recognized revenue uniformly across the
  business. Commercial Leadership and Finance should confirm whether these
  multipliers should remain uniform or become quota-table driven.
- **Won definition includes pending onboarding:** Both `Closed Won - Pending
  Onboarding` and `Onboarded - Active Customer` are treated as wins in win-rate
  and closed-won counts. Sales Ops should confirm this aligns with official
  bookings policy.
- **Current-month focus in breakdown view:** The executive breakdown table
  defaults to the current calendar month (`Start of Month`), while YTD pacing
  evaluates year-to-date recognized revenue through the current calendar date.
  Leadership should confirm whether current-month vs. full-quarter default
  filtering fits executive review cadences.
- **Surface gap for blockers and compensation:** While blocker risk and
  compensation attribution metrics are fully defined in the business catalog,
  they are not yet surfaced as dedicated visuals on the two current executive
  report pages. Stakeholders must confirm whether Phase 2 requires dedicated
  Operations/Blocker and Compensation pages. `[Observed gap in current-state artifact]`

### Constraints

- **Sparse downstream participation:** Revenue schedules, compensation splits,
  and operational tasks do not exist for every opportunity; business reporting
  must never require an opportunity to appear in all domains simultaneously.
- **Reference portfolio size:** The current demonstration workspace is bounded
  to 1,000 sample opportunities across 2025–2026 to keep exploration
  lightweight and fast.
- **Synthetic / sanitized sample data:** All customer names, rep names, deal
  values, and commission figures in the demonstration portfolio are synthetic and
  must remain free of confidential client or employee PII.

### Dependencies

- Upstream CRM opportunity stage governance (consistent stage transitions and
  probability assignments).
- Finance revenue recognition schedule classification (`Booked ARR`,
  `Recognized`, `Deferred`).
- Cross-functional task tracking hygiene (accurate blocker flags, action
  statuses, and days-open aging updates across SA, Legal, CS, and Sales).
- Sales compensation plan tier and split attribution policies.

## 8. Risks and open questions

| Item | Type (risk / question) | Impact if unresolved | Owner / next step |
|---|---|---|---|
| **Should blocker risk and sales compensation metrics have dedicated report pages?** | Question | High-value blocker exposure (`pct pipeline blocked`, `revenue with active blockers`) and commission metrics exist in the catalog but remain hidden from casual report viewers unless explored ad hoc. | Commercial Leadership & Analytics Steward to prioritize Phase 2 Operational Blocker and Compensation views. |
| **Are 125% Target and 145% Stretch uniform corporate rules or placeholders?** | Question | Reporting an across-the-board 125%/145% multiplier could misstate targets if specific regions or segments carry distinct annual quotas. | Finance & Commercial Leadership to confirm quota governance. |
| **Do partial revenue schedules in `Negotiation` (~15%) distort `Booked ARR` expectations?** | Risk | Stakeholders might assume `Booked ARR` only counts closed-won deals unless draft/negotiation revenue inclusion is clearly communicated. | Finance & Revenue Ops to confirm whether late-stage negotiation schedules should remain included in `Booked ARR` visuals or be isolated. |
| **Calendar page defaults to 2026 weekly grid and calendar-attribute glossary only.** | Question | Users expecting multi-year calendar browsing or full-model glossary definitions (beyond calendar fields) may not find them on Page 2. | Analytics Steward to confirm whether the glossary filter should expand to all subject areas and metrics. |
| **Stage naming consistency (`Negotiation` vs. `Proposal & Commercial Review`)** | Risk | Minor label differences between reference documentation and visual styling selectors could confuse stakeholders reviewing stage-level breakdowns. | Revenue Ops to confirm canonical customer-facing stage labels. |

## 9. Decisions and approval

| Decision / approval | Owner | Status | Date / notes |
|---|---|---|---|
| Confirm 4-group executive status rollup (`Pipeline`, `W-Pending OB`, `W-Active`, `Closed Lost`) | Commercial Leadership | Open (Observed in current build; awaiting formal sign-off) | Reverse-engineered 2026-11-15 |
| Confirm 125% Target / 145% Stretch annual recognized revenue benchmarks | Finance & Commercial Leadership | Open (Observed in current build; awaiting formal sign-off) | Reverse-engineered 2026-11-15 |
| Decide priority for surfacing Blocker & Compensation views on dedicated report pages | Revenue Ops & Deal Operations | Open | Metrics already exist in business catalog |

> Approval records agreement on this document's scope and business intent. It
> does not by itself approve a technical design or delivery plan.
