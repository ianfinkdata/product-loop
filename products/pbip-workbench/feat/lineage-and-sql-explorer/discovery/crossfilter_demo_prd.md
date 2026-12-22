# Product Requirements Document (PRD) — Cross-Lifecycle Revenue, Pipeline & Calendar Explorer (`crossfilter_demo`)

> **Provenance & Reverse-Engineering Notice:** This document was created by
> duplicating `prd_template.md` *(see `.agents/skills/prd-brd-requirements/references/templates.md`)* and reverse-engineering the
> current-state [`crossfilter_demo`](../../../shared/PBIP_Files/crossfilter_demo/) report
> and business model. It defines **user needs, product experience, visual
> behavior, and acceptance criteria** without prescribing technical
> implementation (Python, SQL, semantic model syntax, or query code). Product
> goals, personas, and future-state opportunities not explicitly documented in
> repository notes are called out as **`[Inferred from current-state artifact]`**.

> **Purpose:** Translate an understood problem into user needs, product behavior,
> and testable acceptance criteria. Link to the BRD when one exists; do not
> restate business context unnecessarily.

## Document information

| Field | Details |
|---|---|
| Product / initiative | Cross-Lifecycle Revenue, Pipeline & Calendar Explorer (`crossfilter_demo`) |
| Product owner | Analytics & Revenue Operations Product Lead `[Inferred from current-state artifact]` |
| Status | Draft — Reverse-Engineered from Current State |
| Version / last updated | v1.0 / 2026-11-15 |
| Related BRD and resources | [Business Requirements Document](crossfilter_demo_brd.md), [Schema Decoder Key](cross-filter-schema-decoder.md), `crossfilter_sales` summary *(regenerate on demand via `pbip-summary`)* |

## 1. Problem or challenge

### Problem statement

Commercial leaders, finance partners, and deal-operations stakeholders need a
single interactive reporting product where they can review current pipeline
health, monitor booked and recognized revenue across deal lifecycle stages,
compare monthly year-over-year performance, and verify calendar boundaries and
term definitions—all without losing records when deals have partial participation
in operational workflows, revenue schedules, or compensation splits.
`[Partially inferred from current-state artifact]`

### Why it matters

When users interact with executive dashboards, clicking a lifecycle category,
month, or operational filter must cross-filter every other visual predictably:

- Users reviewing **current-month executive breakdowns** need to see active
  pipeline alongside booked and recognized revenue—even for deals that have
  already exited operational queues (`W-Active`) or lost (`Closed Lost`).
- Users checking **annual revenue pacing** need instant visual feedback on how
  current year-to-date recognized revenue compares against Target (125% of prior
  year) and Stretch (145% of prior year).
- Users coordinating **monthly close or operational handoffs** need an intuitive
  4-quarter visual calendar and an embedded glossary so dates and field meanings
  are never ambiguous.
- Product teams using `crossfilter_demo` as a reusable reference shell need
  clear product behavior rules and accessible visual defaults (`ClusteredContrast`
  high-contrast theme on a 16:9 canvas) that can be replicated across customer
  domains. `[Inferred from current-state artifact]`

### Evidence and discovery findings

- **Observed current-state report layout (2 pages, 10 visuals total, 1920×1080
  Fit-to-Page 16:9 widescreen):**
  - **Page 1 (`Revenue by Date` — landing page):** Combines 5 visuals: a
    multi-metric KPI card (top-left), a current-month `Opportunity Breakdown`
    matrix (top-center), an annual revenue pacing gauge (top-right), a
    `Booked Revenue` by status horizontal bar chart (bottom-left), and a
    monthly `CY recognized` vs. `LY recognized` clustered column chart
    (bottom-right).
  - **Page 2 (`calendar`):** Combines 5 visuals: a searchable field-definition
    glossary table (left) and four synchronized quarterly calendar grids for
    `Q1`, `Q2`, `Q3`, and `Q4` (right 2×2 grid) with start-of-month callout
    shading.
- **Observed capability gap (Discovery finding):** The underlying business metric
  catalog already defines 41 metrics—including operational blocker risk
  (`opportunities with blockers`, `open blocker actions`, `pipeline value blocked`,
  `pct pipeline blocked`, `revenue with active blockers`), task efficiency
  (`action completion rate`, `avg action days open`), and sales compensation
  (`total commission payout`, `commission payout with actions`, `avg commission
  rate`)—but **only 11 distinct metrics are currently placed on the 2-page report
  canvas**. Self-service exploration works today, while dedicated report pages
  for Operational Blockers and Compensation remain an unbuilt opportunity.

## 2. Product outcomes and success measures

| Outcome | Metric / signal | Baseline | Target or direction | Instrumentation / source |
|---|---|---|---|---|
| **Rapid executive health scan** | Time for a commercial leader to assess active pipeline, win rate, YTD target pacing, and current-month status breakdown on Page 1 | Multiple fragmented spreadsheets / ad-hoc lookups `[Inferred]` | Under 60 seconds on the landing page (`Revenue by Date`) without page switching | User observation / stakeholder feedback `[Inferred]` |
| **Predictable cross-visual filtering** | Accuracy of cross-filtered totals when selecting status groups, months, or operational action-linked metrics | Naive joins dropping `W-Active` or `Closed Lost` records | 100% reconciliation across `Pipeline`, `W-Pending OB`, `W-Active`, and `Closed Lost` | Reconciled against reference portfolio test scenarios |
| **Accessible visual readability** | Visual contrast and layout readability across 16:9 displays | Unstandardized themes | Full adherence to `ClusteredContrast` high-contrast palette, rounded card borders, and 12pt–19pt readable labels | Theme & visual inspection |
| **Self-service glossary & calendar adoption** | Users verify field definitions and quarter/month boundaries directly in Page 2 rather than asking analysts | Manual analyst inquiries `[Inferred]` | Calendar layout and field descriptions available directly inside the report | Stakeholder UAT feedback `[Inferred]` |

## 3. Users and use cases

### Target users

`[Target user personas below are inferred from the two report pages, status groupings, and metric catalog observed in crossfilter_demo.]`

| User / persona | Needs and context | Relevant barriers |
|---|---|---|
| **Commercial Executive / VP of Sales** | Needs an instant Monday-morning pulse on active pipeline, probability-weighted forecast, win rate, YTD revenue vs. Target/Stretch, and monthly YoY trend | Cluttered dashboards or metrics that silently drop onboarded/lost deals when filtered |
| **Finance / Revenue Operations Analyst** | Needs to inspect current-month `Active Pipeline`, `Booked`, and `Recognized` revenue across `Pipeline`, `W-Pending OB`, `W-Active`, and `Closed Lost`, plus monthly YoY variance | Confusion between booked ARR, recognized revenue, deferred revenue, and partial negotiation schedules |
| **Deal Operations / Onboarding Manager** | Needs to see how much booked/pipeline value sits in `W-Pending OB` vs. `W-Active`, and explore action aging and blocker exposure across teams | Operational task tracking lives separately from revenue and commission reporting |
| **Self-Service Business Explorer / PM** | Needs to explore additional slices (region, segment, product family, compensation, blockers) and understand what every date/calendar field means | Unfamiliar field names or inconsistent definitions of fiscal week/month starts |

### Primary use cases

- **When** preparing for a weekly or monthly commercial review, **a Commercial
  Executive** needs to see Active Pipeline, Weighted Pipeline, Win Rate, and YTD
  Recognized Revenue against Target (125%) and Stretch (145%) on one screen,
  **so that** leadership can immediately judge pipeline coverage and annual
  revenue attainment.
- **When** reviewing current-month commercial activity, **a Revenue Operations
  Analyst** needs to compare `Active Pipeline`, `Booked` (linked to operational
  actions), and `Recognized` revenue grouped by `Pipeline`, `W-Pending OB`,
  `W-Active`, and `Closed Lost`, **so that** deals awaiting onboarding are clearly
  separated from active customers and pipeline deals.
- **When** investigating seasonal performance or monthly revenue dips, **a
  Finance Partner** needs to compare current-year vs. prior-year recognized
  revenue by month and hover for the formatted month/year context (`mmm 'yy`),
  **so that** year-over-year pacing gaps can be spotted by month.
- **When** selecting a status group on the `Booked Revenue` bar chart, **any
  report viewer** needs the KPI card, breakdown table, gauge, and monthly trend
  to cross-filter cleanly, **so that** cohort behavior can be explored
  interactively without leaving the page.
- **When** checking quarter dates, week start boundaries, or field meanings, **a
  business consumer** needs to switch to the `calendar` page to view all four
  2026 quarters side-by-side with start-of-month highlights alongside a live
  field glossary, **so that** date-based metrics and report cutoffs are never
  misunderstood.

## 4. Scope and non-goals

### In scope

- **Page 1 — `Revenue by Date` (Default Landing Page):**
  - 3-metric executive KPI card (`Active Pipeline Value`, `Weighted Pipeline Value`, `Win Rate`)
  - Current-month `Opportunity Breakdown` table by `Opportunity Status Group`
  - Annual Revenue Pacing Gauge (`CY Recognized`, `Target Revenue` at 125% LY, `Stretch` at 145% LY)
  - `Booked Revenue` by `Opportunity Status Group` horizontal bar chart
  - Monthly `CY recognized` vs. `LY recognized` clustered column chart with custom month tooltip
- **Page 2 — `calendar`:**
  - Field-level Business Glossary table (`Name` and `Description`) scoped to calendar attributes
  - 2×2 four-quarter (`Q1`–`Q4`) calendar matrix view with `Start of Month` visual highlighting (`#bed5ed`)
- **Shared Self-Service Metric & Attribute Catalog:**
  - Full set of 41 business metrics (pipeline, revenue, YoY pacing, operational actions, blockers, and sales compensation) and descriptive slicing attributes (market segment, region, product family, lead source, primary sales rep, revenue stream, billing frequency, action type, owning team, priority, compensation role, plan tier, and payout status) available for interactive report authoring and drill-down.

### Out of scope / non-goals

- In-place transaction editing, task completion, or commission approval actions inside the report.
- Native mobile portrait layout optimization inside `crossfilter_demo` (current layout targets 1920×1080 widescreen Fit-to-Page; mobile layout would be a separate deliverable).
- Real-time streaming refresh (portfolio reflects snapshot/scheduled batch updates).
- Automated row-level security enforcement for individual rep logins (current portfolio is an open, sanitized demonstration model). `[Inferred from current-state artifact]`

## 5. User experience and workflow

1. **User lands on `Revenue by Date` (default active page):**
   - Views a high-contrast 16:9 executive canvas framed with the horizontal template background banner and the `ClusteredContrast` custom palette.
   - Scans the top row left-to-right:
     1. Top-left vertical KPI card displaying `active pipeline value`, `weighted pipeline value`, and `win rate`.
     2. Top-center `Opportunity Breakdown` matrix automatically scoped to the **current calendar month** (`Start of Month = Current Month`), showing `active pipeline`, `booked` (action-linked), and `recognized` revenue in `$M` (2 decimal places) across `Opportunity Status Group`.
     3. Top-right annual `Gauge` showing `CY Recognized` vs. `Target Revenue (Line)` (`125%` of LY) and `Stretch (Max Value)` (`145%` of LY) in `$M` (1 decimal place).
   - Scans the bottom row left-to-right:
     1. Bottom-left horizontal clustered bar chart showing `Booked Revenue` sorted descending across `Opportunity Status Group` with distinct semantic fills (`Proposal & Commercial Review` / `Pipeline`, `Closed Won - Pending Onboarding`, etc.) and 19pt data labels.
     2. Bottom-right clustered column chart comparing `CY recognized` (accent fill with border) vs. `LY recognized` (softened contrasting fill with border) by `Month`, with top legend and 15pt data labels.
2. **User explores interactively:**
   - Selects a status bar, table row, or month column to cross-filter companion visuals (cross-visual filtering enabled across all charts and tables).
   - Hovers over monthly revenue columns to inspect the tooltip displaying the formatted period (`selected start of month`, e.g., `Nov '26`).
3. **User switches to `calendar` (Page 2):**
   - Inspects the left-hand glossary table (`Name` and `Description`) for calendar attributes (internal system row-number columns hidden).
   - Reviews the 2×2 quarterly grid (`Q1` top-left, `Q2` top-right, `Q3` bottom-left, `Q4` bottom-right) spanning the 2026 calendar year, where rows represent `Start of Week` (sorted chronologically ascending), columns represent day-of-week name, cells show the centered `day number` with subtotals hidden, and the 1st of every month is shaded in soft blue (`#bed5ed`).

### Accessibility, content, and error states

- **High-contrast theme:** Uses the `ClusteredContrast` high-contrast theme layered over standard platform styling to maintain legible color differentiation across chart series and status bars.
- **Typography & scannability:** Large chart data labels (`15pt`–`19pt`), readable table/matrix text (`12pt`–`16pt`), bold gauge callout (`18pt`), and clear unit scaling (`$M` with 1–2 decimals) prevent visual crowding.
- **Consistent zero/blank handling:** Rate and ratio metrics (win rate, completion rate, % pipeline blocked) safely return `0` when denominators are zero rather than error indicators; status grouping maps unassigned states explicitly to `(Blank)`.
- **Container framing:** Calendar matrices feature `1px` light gray borders (`#E6E6E6`), `8px` corner radius, consistent inner padding (`14–16px`), and clean white backgrounds (`0%` transparency).

## 6. Functional requirements

| ID | Requirement / behavior | Priority | Acceptance criteria |
|---|---|---|---|
| **PR-01** | **Executive Pipeline & Win-Rate KPI Card:** The landing page must display a stacked vertical multi-metric card for `active pipeline value`, `weighted pipeline value`, and `win rate`. | Must | **Given** the user opens `Revenue by Date` with no active selections, **When** the KPI card renders, **Then** it displays total active pipeline (Discovery/Solutioning/Negotiation only) in currency, probability-weighted pipeline in currency, and win rate (`Closed Won + Onboarded` divided by `Closed Won + Onboarded + Closed Lost`) as a percentage with 1 decimal place. |
| **PR-02** | **Executive Opportunity Status Grouping:** The product must group the six detailed opportunity stages into four executive categories: `Pipeline`, `W-Pending OB` (`Closed Won - Pending Onboarding`), `W-Active` (`Onboarded - Active Customer`), and `Closed Lost`. | Must | **Given** opportunities exist across all six lifecycle stages, **When** `Opportunity Status Group` is placed on rows or axes, **Then** every deal maps to one of the four groups (or `(Blank)` if unassigned) without losing `W-Active` or `Closed Lost` deals. |
| **PR-03** | **Current-Month Opportunity Breakdown Table:** The top-center matrix must list `Opportunity Breakdown` by `Opportunity Status Group` filtered to the current calendar month (`Start of Month`), showing `active pipeline`, `booked` (with action cross-filtering enabled), and `recognized` formatted in millions (`$M`, 2 decimals, right-aligned). | Must | **Given** the current calendar date falls within a month in the calendar window, **When** `Revenue by Date` loads, **Then** the breakdown matrix automatically scopes to that current `Start of Month` and renders all three dollar metrics in `$M` to 2 decimal places. |
| **PR-04** | **Annual Revenue Pacing Gauge:** The top-right gauge must track `CY Recognized` against `Target Revenue (Line)` equal to **125% of prior-year recognized revenue** and `Stretch (Max Value)` equal to **145% of prior-year recognized revenue**, scaled in `$M` (1 decimal). | Must | **Given** prior-year and current-year YTD recognized revenue exist, **When** the gauge renders, **Then** the filled arc reflects `CY recognized`, the target marker equals `1.25 × LY recognized`, and the maximum arc equals `1.45 × LY recognized`. |
| **PR-05** | **Booked Revenue by Status Bar Chart:** The bottom-left horizontal bar chart must rank `Booked Revenue` descending by `Opportunity Status Group` with visible value labels and distinct status colors. | Must | **Given** multiple status groups have booked ARR, **When** the bar chart renders, **Then** bars sort highest-to-lowest `Booked Revenue` with 19pt data labels and distinct colors separating `Pipeline`, `W-Pending OB`, and `W-Active`. |
| **PR-06** | **Monthly CY vs. LY Recognized Revenue Column Chart:** The bottom-right chart must compare `CY recognized` (YTD through current date) vs. `LY recognized` across calendar `Month` with top legend, bordered series columns, data labels, and a formatted month tooltip (`mmm 'yy`). | Must | **Given** monthly calendar attributes are available, **When** the user views or hovers over any month column, **Then** months appear in chronological order (January–December), both CY and LY bars display with 15pt labels, and the tooltip shows the `mmm 'yy` start-of-month label. |
| **PR-07** | **Cross-Visual Filtering & Action-Linked Propagation:** Selecting a value in any visual must cross-filter companion visuals, and action-enabled metrics (`booked revenue with actions`, `recognized revenue with actions`, `commission payout with actions`, `opportunities with actions`, `pipeline value with actions`, `weighted pipeline with actions`) must propagate operational action selections across unrelated satellites while preserving non-action portfolio metrics. | Must | **Given** an analyst filters by an operational task attribute (e.g., owning team = `Legal` or active blocker = `Yes`), **When** viewing action-enabled revenue or compensation metrics alongside portfolio totals, **Then** action-linked metrics reflect only deals matching the filtered tasks while unconstrained portfolio metrics remain intact for denominator/benchmark context. |
| **PR-08** | **Four-Quarter Visual Calendar Matrix (`calendar` page):** Page 2 must render four single-quarter matrices (`Q1`, `Q2`, `Q3`, `Q4`) in a 2×2 grid scoped to the 2026 calendar year, displaying `Start of Week` rows ascending, day-of-week name columns, centered day-of-month values, hidden subtotals, and `#bed5ed` shading on the 1st day of each month. | Must | **Given** the user navigates to `calendar`, **When** all four matrices render, **Then** `Q1` (top-left), `Q2` (top-right), `Q3` (bottom-left), and `Q4` (bottom-right) each enforce single-quarter selection, suppress row/column subtotals, and highlight every `Start of Month` day cell in `#bed5ed`. |
| **PR-09** | **In-Report Business Glossary Table (`calendar` page):** Page 2 must include a left-side reference table showing plain-language field `Name` and `Description` for surfaced calendar attributes while excluding internal technical row-number helper fields. | Should | **Given** a user opens `calendar`, **When** the glossary table loads, **Then** it lists human-readable attribute names and descriptions for the calendar table and hides any row-number system columns. |
| **PR-10** | **Extended Self-Service Metric Catalog (Blocker Risk, Task Aging & Compensation):** The underlying semantic workspace must expose business-friendly, formatted metrics with plain-language descriptions for operational task completion (`action completion rate`, `avg action days open`, `open blocker actions`, `total actions`), blocker financial exposure (`opportunities with blockers`, `pipeline value blocked`, `pct pipeline blocked`, `revenue with active blockers`), intake vs. close counts (`created opportunities`), value-weighted win rate (`win rate by value`), deferred revenue, and sales compensation (`total commissionable value`, `total commission payout`, `avg commission rate`, `commission payout with actions`). | Should | **Given** an analyst opens the field list for ad-hoc exploration or a future report page, **When** inspecting any metric, **Then** the metric carries clear business formatting (`$`, `%`, or `#,0`) and an accurate description consistent with the lifecycle rules. |

## 7. Data, reporting, and integrations

- **Inputs and sources:** Consumes curated portfolio data spanning four core business entities (opportunities, revenue recognition schedules, compensation splits, and workflow actions) alongside two shared lookups (lifecycle status state machine and calendar table covering 2025–2026), plus an auto-generated in-model metadata glossary.
- **Outputs:** Two interactive 16:9 report pages (`Revenue by Date` and `calendar`) and a reusable 41-metric business catalog supporting summarized data exports.
- **Data quality and freshness:**
  - `CY recognized revenue` dynamically anchors to the current calendar year through today's calendar date.
  - Current-month filtering on `Opportunity Breakdown` dynamically evaluates against the current calendar month (`Start of Month`).
  - Calendar page matrices are currently pinned to the 2026 calendar year (late Dec 2025 week start through Dec 31, 2026).
- **Privacy and retention:** Reference demonstration inputs are synthetic/sanitized (1,000-opportunity ceiling) and contain no sensitive production PII or live credentials.
- **Integrations:** Designed as a portable, domain-agnostic hub-and-satellite blueprint so product teams can swap industry labels (e.g., clinical episodes, insurance claims, capital work orders) without redesigning cross-filter behaviors.

## 8. Quality attributes and constraints

| Area | Requirement / constraint | Verification |
|---|---|---|
| **Accessibility & visual contrast** | Palette uses `ClusteredContrast` custom theme with large labels (`12pt`–`19pt`), clear data-bar contrast, and distinct visual borders (`#E6E6E6`, `8px` radius). | Visual review and contrast validation across all charts and cards |
| **Viewport & layout standardization** | All pages target `1920×1080` `FitToPage` widescreen proportions with consistent outer margins and card spacing. | Report page layout inspection |
| **Cross-domain metric integrity** | Filtering on sparse satellites must never silently drop `W-Active` or `Closed Lost` deals from full-lifecycle win-rate or portfolio metrics. | Cross-filter test verification across all 6 lifecycle states |
| **Self-documenting transparency** | Core measures and tables carry plain-language business descriptions visible in tooling and on Page 2. | Glossary table inspection on `calendar` page |

## 9. Dependencies, assumptions, and risks

### Dependencies

- Consistent lifecycle status assignments (`Discovery` through `Closed Lost`) across opportunity records.
- Accurate date tagging for opportunity close date, opportunity created date, revenue recognition date, task due date, and commission payout date aligned to the shared calendar.
- Active maintenance of the `ClusteredContrast` theme and horizontal background visual assets.

### Assumptions to validate

- **Current-month default scope vs. user-selectable period slicer:** `[Inferred from current-state artifact]` Page 1 currently has no visible date slicer on the canvas; instead, the breakdown matrix defaults to the current month while the monthly column chart shows Jan–Dec. Product owners should validate whether users need an explicit Year/Quarter/Region/Segment slicer bar on Page 1.
- **Phase 2 dedicated pages for Blockers & Compensation:** `[Inferred from current-state artifact]` Because `crossfilter_demo` already defines rich blocker and compensation measures (`pct pipeline blocked`, `pipeline value blocked`, `revenue with active blockers`, `total commission payout`, `commission payout with actions`) that are not yet surfaced on Pages 1–2, product owners should decide whether to add a **Page 3: Operational Blockers & Deal Aging** and/or **Page 4: Sales Compensation & Splits**.
- **Calendar year rollover beyond 2026:** Page 2's page-level date filter is currently fixed around 2026 (`Q1`–`Q4` 2026). Moving into 2027 will require rolling the page filter or adding a year selector.

### Risks and open questions

| Item | Impact | Owner / next step |
|---|---|---|
| **No on-canvas slicers for Region, Segment, Product Family, or Owner Team** | Users cannot slice Page 1 by Region (`North America`, `EMEA`, `APAC`, `LATAM`) or Segment (`Enterprise`, `Mid-Market`, `SMB`) without opening the Filters pane. | Product Lead to confirm if top-bar slicers should be added in next iteration. |
| **Hidden blocker and compensation value on current canvas** | Key differentiators of the cross-filter model (showing how Legal/Security blockers stall revenue and commissions) are only visible in the metric catalog today. | Product Lead & Operations Manager to design dedicated Blocker & Comp views. |
| **Calendar page date filter hardcoded to 2026** | Starting Jan 2027, the `calendar` page will show stale 2026 weeks unless updated to a relative-year or slicer-driven filter. | Analytics Steward to align with dynamic calendar roadmap. |
| **Mixed metric naming conventions in card/chart labels vs. catalog** | Minor capitalization/abbreviation differences (`CY Recognized` vs. `cy recognized revenue`; `W-Pending OB` vs. `Closed Won - Pending Onboarding`) could confuse new users if not documented in the glossary. | Analytics Steward to confirm whether the Page 2 glossary should expand to cover status groups and all measures. |

## 10. Release, rollout, and validation

- **Release approach:** Currently delivered as a working two-page reference PBIP report and semantic model (`crossfilter_demo`) ready for stakeholder walkthroughs and pattern cloning. `[Observed current state]`
- **Enablement / support:** Pair executive walkthroughs with [`cross-filter-schema-decoder.md`](cross-filter-schema-decoder.md) when onboarding product teams to adapt the template for other verticals.
- **Validation plan:**
  1. Verify that Page 1 renders cleanly at `1920×1080` (`FitToPage`) with `Active Pipeline`, `Weighted Pipeline`, `Win Rate`, current-month `Opportunity Breakdown`, `CY vs. Target/Stretch` Gauge, `Booked Revenue` by status, and `CY vs. LY` monthly columns.
  2. Verify cross-filtering across status groups and verify that action-linked metrics reconcile against portfolio totals when filtering sparse operational tasks.
  3. Verify Page 2 displays all four 2026 quarters (`Q1`–`Q4`) with `#bed5ed` start-of-month highlights and calendar field descriptions.
- **Rollout or rollback signals:** Confirm stakeholder alignment on open questions (slicers, Phase 2 Blocker/Comp pages, and 2027 calendar rollover) before cloning into domain-specific production reports.

## 11. Decisions and change history

| Date | Decision or change | Owner | Rationale |
|---|---|---|---|
| 2026-11-15 | Reverse-engineered initial PRD (`v1.0`) from `PBIP_Files/crossfilter_demo` | Analytics / AI Assistant | Establish clear business/product baseline separated from technical implementation, calling out inferences explicitly |
