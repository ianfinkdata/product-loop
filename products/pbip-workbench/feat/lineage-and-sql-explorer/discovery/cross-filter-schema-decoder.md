# Semantic Model Cross-Filter Schema Decoder Key

**Database File:** [`cross_filter_sample.db`](../../../shared/data/cross_filter_sample.db)
**Generator Script:** `generate_crossfilter_sample_db.py` *(pre-built fixture checked into `products/pbip-workbench/shared/data/`)*
**Row Cap:** `1,000` rows max per table (matching Power Query's default preview window)

---

## Purpose of This Document

This decoder key explains **how the schema works structurally**—not the business rules of B2B sales. While the sample database uses `fact_opportunities` as a familiar label, the underlying architecture is a **domain-agnostic, repeatable cross-filter pattern** designed for any product workflow where a central lifecycle entity is surrounded by **sparse, conditionally populated satellite tables**.

### For Product Managers: Why This Pattern Is a Repeatable Product Asset
Users rarely ask questions inside a single table. They want to slice a **central workflow spine** (e.g., *1,000 tracked records across all lifecycle states*) by attributes that only exist in **downstream or parallel sub-processes** (e.g., *financial recognition, incentive attribution, or open operational tasks*).
- **Intentional Sparsity:** Not every record in the spine has rows in every satellite table. A record that is *Closed-Lost* has no tasks and no revenue. A record that is *Onboarded* has left the active pipeline (zero open pipeline actions) yet still carries recognized revenue and compensation history needed for downstream operational metrics.
- **Repeatable Product Pattern:** Because the relationship mechanics stay identical regardless of industry, we can ship the exact same semantic model pattern, DAX cross-filter logic, and report layout templates across completely different customer verticals simply by swapping the labels on the spine and satellites.

### For Engineers: How the Cross-Filter Topology Works
In a naive star schema, dimensions filter the central fact table (`1 -> *`), and filters never travel back out to sibling tables unless explicitly modeled. In this **Hub-and-Satellite Cross-Filter Pattern**:
1. **The Spine (`fact_*`)** holds 1 row per core entity (`opportunity_id`, `1..1000`) and connects to standard shared lookup dimensions (`dim_opportunity_status`, `dim_calendar`).
2. **The Sparse Satellites (`dim_revenue`, `dim_comp`, `dim_opportunity_actions`)** join to the spine on `opportunity_id` (`1:M` from spine to satellite, with **partial coverage / optional participation**).
3. **Cross-Filtering Requirement:** Filtering by an attribute in one satellite (e.g., `dim_opportunity_actions[is_blocker] = 1` or `dim_comp[comp_plan_tier]`) must propagate through `fact_opportunities` to slice metrics in another satellite (`dim_revenue`)—while preserving the ability to evaluate full-lifecycle counts (such as *Onboarded* or *Closed-Lost* records that have `NULL`/zero rows in the filtering satellite).

---

## 1. Structural Architecture Diagram

```mermaid
flowchart TB
    subgraph Shared_Lookups ["1. Shared Lookup Dimensions (1 : Many -> Spine)"]
        CAL["dim_calendar<br/>(730 rows | PK: datekey)"]
        STAT["dim_opportunity_status<br/>(6 rows | PK: status_id)"]
    end

    subgraph Central_Spine ["2. Central Lifecycle Spine (1,000-Row Cap)"]
        FACT["fact_opportunities<br/>(1,000 rows | PK: opportunity_id)<br/>1 row per tracked lifecycle entity"]
    end

    subgraph Sparse_Satellites ["3. Sparse Satellite Tables (0..N rows per Spine ID — Cross-Filter Targets)"]
        REV["dim_revenue<br/>(461 rows | FK: opportunity_id)<br/>Populated only for Won / Onboarded / Late-Stage"]
        COMP["dim_comp<br/>(451 rows | FK: opportunity_id)<br/>Populated only for Won & Onboarded splits"]
        ACT["dim_opportunity_actions<br/>(840 rows | FK: opportunity_id)<br/>Populated only for Active Pipeline & Pending Handoff"]
    end

    CAL -->|"1 : M (created_datekey / close_datekey)"| FACT
    STAT -->|"1 : M (status_id)"| FACT
    FACT <-->|"1 : 0..N (Cross-Filter on opportunity_id)"| REV
    FACT <-->|"1 : 0..N (Cross-Filter on opportunity_id)"| COMP
    FACT <-->|"1 : 0..N (Cross-Filter on opportunity_id)"| ACT
```

---

## 2. Schema Decoder Key (Role, Grain & Sparsity Behavior)

Use this table to translate each physical table in `cross_filter_sample.db` into its **structural role** within the semantic model:

| Physical Table | Structural Role | Row Count | Grain & Primary Key | Join Key to Spine | Intentional Sparsity / Presence Rule (Why `< 1,000` Rows) |
| :--- | :--- | :---: | :--- | :--- | :--- |
| **`fact_opportunities`** | **Central Entity Spine (Hub)** | `1,000` | 1 row per entity (`opportunity_id`) | `opportunity_id` (PK) | **100% coverage** (`1,000` rows, matching Power Query's default sample cap). Contains every entity across all lifecycle states. |
| **`dim_opportunity_status`** | **State Machine Lookup** | `6` | 1 row per lifecycle state (`status_id`) | `status_id` | **100% coverage** on spine. Defines boolean flags (`is_in_active_pipeline`, `is_closed_won`, `has_open_actions`) that govern which satellites should exist. |
| **`dim_calendar`** | **Conformed Time Lookup** | `730` | 1 row per calendar day (`datekey`) | `created_datekey`, `close_datekey`, plus satellite datekeys | Covers 2 full calendar years (`2025-01-01` to `2026-12-31`). Can link actively to the spine and inactively (`USERELATIONSHIP`) to satellite dates. |
| **`dim_revenue`** | **Financial Outcome Satellite** | `461` | 1 row per revenue stream per entity (`revenue_id`) | `opportunity_id` (FK) | **Sparse (`340` of `1,000` entities):** Only *Closed-Won*, *Onboarded*, and ~15% of *Negotiation* records have rows. *Closed-Lost* and early-stage entities have **0 rows**. Multi-stream deals have 2 rows (ARR + Services). |
| **`dim_comp`** | **Attribution / Split Satellite** | `451` | 1 row per payee split per entity (`comp_id`) | `opportunity_id` (FK) | **Sparse (`320` of `1,000` entities):** Only *Closed-Won* and *Onboarded* entities trigger payouts. ~40% of won records have 2 rows (Primary Owner + Technical Overlay split). |
| **`dim_opportunity_actions`** | **Operational Workflow Satellite** | `840` | 1 row per workflow task (`action_id`) | `opportunity_id` (FK) | **Sparse (`610` of `1,000` entities):** Populated **only** while an entity requires action (*Active Pipeline* + *Closed-Won Pending Onboarding*). *Closed-Lost* (`200`) and *Onboarded* (`190`) have **0 rows** because they have exited the action queue. |

---

## 3. Lifecycle State Matrix (Why Sparsity Breaks Naive Joins)

This matrix illustrates how the `1,000` records in `fact_opportunities` distribute across `dim_opportunity_status`, and which satellite tables contain matching `opportunity_id` rows:

| `status_id` | `status_code` | `lifecycle_group` | Spine Rows (`fact_opportunities`) | Has `dim_opportunity_actions`? | Has `dim_revenue`? | Has `dim_comp`? | Modeling & Cross-Filter Implication |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| `1` | `DISCOVERY` | Active Pipeline | `160` | Yes (1–2 rows) | **No (0 rows)** | **No (0 rows)** | Dropped if inner-joined to `dim_revenue` or `dim_comp`. |
| `2` | `SOLUTIONING` | Active Pipeline | `180` | Yes (1–2 rows) | **No (0 rows)** | **No (0 rows)** | Dropped if inner-joined to `dim_revenue` or `dim_comp`. |
| `3` | `NEGOTIATION` | Active Pipeline | `140` | Yes (1–2 rows) | Partial (~15%) | **No (0 rows)** | Tests partial overlap between active tasks and draft revenue schedules. |
| `4` | `CLOSED_WON` | Closed Won | `130` | Yes (Onboarding tasks) | **Yes (1–2 rows)** | **Yes (1–2 rows)** | Present in **all three** satellites simultaneously. |
| `5` | `ONBOARDED` | Post-Pipeline Operational | `190` | **No (0 rows)** | **Yes (1–2 rows)** | **Yes (1–2 rows)** | Out of active pipeline (`0` actions), but **must be retained** when calculating total Closed-Won (`status_id IN (4,5)`) revenue & comp. |
| `6` | `CLOSED_LOST` | Inactive / Lost | `200` | **No (0 rows)** | **No (0 rows)** | **No (0 rows)** | Exists **only** in the central spine. Required for win-rate denominators (`Won / (Won + Lost)`). |

---

## 4. Industry Translation Callout: 3 Equivalent Schemas Outside Sales

If "Sales Opportunities" is not your domain, **do not change the architecture—only change the nouns**. Every workflow product with a lifecycle spine, financial settlement, team attribution, and operational task queues maps 1-to-1 to this exact schema:

| Structural Slot in `cross_filter_sample.db` | Industry Example 1: **Healthcare Clinical Episodes** | Industry Example 2: **Insurance Claims Management** | Industry Example 3: **Supply Chain / Capital Work Orders** |
| :--- | :--- | :--- | :--- |
| **Central Spine (`fact_opportunities`)** | **`fact_patient_episodes`**<br/>*(1,000 patient admissions across triage, active treatment, discharged, and cancelled)* | **`fact_insurance_claims`**<br/>*(1,000 filed claims across intake, adjudication, settled, subrogation, and denied)* | **`fact_maintenance_work_orders`**<br/>*(1,000 plant work orders across requested, in-repair, commissioned, and scrapped)* |
| **State Lookup (`dim_opportunity_status`)** | **`dim_episode_status`**<br/>*(Triage, Inpatient Care, Discharged - Pending Billing, Settled/Archived, Left Against Advice)* | **`dim_claim_status`**<br/>*(Under Investigation, Approved - Pending Payout, Closed-Paid, Denied / No Coverage)* | **`dim_work_order_status`**<br/>*(Backlog, Active Repair, QA Sign-off, Completed & In-Service, Cancelled)* |
| **Financial Satellite (`dim_revenue`)** | **`dim_episode_billing`**<br/>*(DRG facility charges & payer reimbursements — absent for cancelled/no-show episodes)* | **`dim_claim_indemnity_ledger`**<br/>*(Reserve payouts & salvage recoveries — absent for denied/withdrawn claims)* | **`dim_capital_cost_ledger`**<br/>*(Parts & capitalized asset value — absent for cancelled requests)* |
| **Attribution Satellite (`dim_comp`)** | **`dim_physician_rvu_credits`**<br/>*(Attending & consulting clinician RVU splits — only for completed clinical procedures)* | **`dim_adjuster_vendor_fees`**<br/>*(Independent adjuster & legal vendor fee splits — only on adjudicated claims)* | **`dim_contractor_labor_splits`**<br/>*(Internal technician & external vendor incentive payouts — only on signed-off orders)* |
| **Workflow Satellite (`dim_opportunity_actions`)** | **`dim_clinical_care_tasks`**<br/>*(Open lab orders, imaging, discharge clearances — empty once patient is fully discharged)* | **`dim_adjudication_tasks`**<br/>*(Field inspection, fraud review, police report — empty once claim is closed/denied)* | **`dim_safety_inspection_tasks`**<br/>*(Lockout/tagout permits, parts expediting — empty once asset returns to service)* |
| **Time Lookup (`dim_calendar`)** | **`dim_calendar`**<br/>*(Admission, procedure, & billing dates)* | **`dim_calendar`**<br/>*(Loss date, filing date, & settlement date)* | **`dim_calendar`**<br/>*(Failure date, target repair date, & completion date)* |

---

## 5. Quick Inspection Queries

Run these queries against `cross_filter_sample.db` to see the sparsity and cross-filter intersections in action:

```sql
-- 1. Verify row counts and distinct opportunity coverage per table
SELECT 'fact_opportunities'      AS table_name, COUNT(*) AS total_rows, COUNT(DISTINCT opportunity_id) AS distinct_opportunities FROM fact_opportunities
UNION ALL
SELECT 'dim_revenue',             COUNT(*), COUNT(DISTINCT opportunity_id) FROM dim_revenue
UNION ALL
SELECT 'dim_comp',                COUNT(*), COUNT(DISTINCT opportunity_id) FROM dim_comp
UNION ALL
SELECT 'dim_opportunity_actions', COUNT(*), COUNT(DISTINCT opportunity_id) FROM dim_opportunity_actions;

-- 2. Inspect satellite coverage by lifecycle status (demonstrates why INNER JOIN drops states)
SELECT
    s.status_id,
    s.status_code,
    s.lifecycle_group,
    COUNT(DISTINCT f.opportunity_id) AS spine_opportunities,
    COUNT(DISTINCT a.opportunity_id) AS opps_with_actions,
    COUNT(DISTINCT r.opportunity_id) AS opps_with_revenue,
    COUNT(DISTINCT c.opportunity_id) AS opps_with_comp
FROM fact_opportunities f
JOIN dim_opportunity_status s ON f.status_id = s.status_id
LEFT JOIN dim_opportunity_actions a ON f.opportunity_id = a.opportunity_id
LEFT JOIN dim_revenue r             ON f.opportunity_id = r.opportunity_id
LEFT JOIN dim_comp c                ON f.opportunity_id = c.opportunity_id
GROUP BY s.status_id, s.status_code, s.lifecycle_group
ORDER BY s.sort_order;
```
