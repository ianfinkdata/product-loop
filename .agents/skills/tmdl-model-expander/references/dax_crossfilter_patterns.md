# DAX Cross-Filter Architectural Patterns

This guide outlines the architectural theory and DAX implementation patterns for **Hub-and-Satellite** data models, specifically addressing when and how to propagate filter context **upstream** from satellite tables to central fact spines and sibling satellites.

---

## 1. Star Schema vs. Hub-and-Satellite Topology

In a standard star schema, filtering naturally travels downstream:
$$\text{Dimension (1)} \xrightarrow{\text{Filters}} \text{Fact (*)}$$

In a **Hub-and-Satellite** architecture (such as `crossfilter_sales`):
1. **The Spine (`fact_*`)** is the central entity tracking 100% of lifecycle records (e.g. 1,000 opportunities).
2. **Conformed Dimensions (`dim_calendar`, `dim_status`)** filter the central spine ($1 \to M$).
3. **Sparse Satellites (`dim_revenue`, `dim_comp`, `dim_actions`)** connect to the spine ($1 \to 0..N$) and only hold rows when specific workflow or commercial events occur.

```mermaid
flowchart TD
    CAL["dim_calendar<br/>(Conformed Date)"] -->|"1 : M"| FACT["fact_opportunities<br/>(Central Spine Hub)"]
    STAT["dim_opportunity_status<br/>(State Lookup)"] -->|"1 : M"| FACT
    FACT -->|"1 : M (Physical default)"| ACT["dim_opportunity_actions<br/>(Sparse Workflow Tasks)"]
    FACT -->|"1 : M (Physical default)"| REV["dim_revenue<br/>(Sparse Booked ARR)"]
    FACT -->|"1 : M (Physical default)"| COMP["dim_comp<br/>(Sparse Commission Splits)"]
```

---

## 2. Why Static Bidirectional Relationships are Discouraged

Configuring `crossFilteringBehavior: bothDirections` on the physical relationships in `relationships.tmdl` is anti-pattern in enterprise semantic models:
- **Ambiguity & Filter Cycles:** Bidirectional paths can form circular filter loops across multiple satellites.
- **Engine Overhead & Invalidation:** The VertiPaq engine must build and evaluate bidirectional bitmap indexes across all queries, impacting cache efficiency.
- **Loss of Sparsity Isolation:** Selecting a slicer on one table unexpectedly filters unrelated dimensions.

---

## 3. The Recommended Pattern: Dynamic Upstream Cross-Filtering in DAX

Keep physical relationships **single-direction** ($1 \to M$). When a report or business question requires slicing by a downstream satellite attribute (e.g., "Show me pipeline value for deals that have open blocker tasks"):

### Pattern A: Explicit `CROSSFILTER(..., Both)`
Enables bidirectional propagation across an existing active relationship **strictly within the measure's calculation context**:

```dax
measure 'pipeline value with actions' = 
CALCULATE(
    [total estimated deal value],
    CROSSFILTER(dim_opportunity_actions[opportunity_id], fact_opportunities[opportunity_id], Both)
)
```

### Pattern B: Upstream Attribute Filtering + `CROSSFILTER`
Combines a satellite attribute filter with bidirectional propagation to slice the spine:

```dax
measure 'pipeline value blocked' = 
CALCULATE(
    [total estimated deal value],
    dim_opportunity_actions[is_blocker] = 1,
    CROSSFILTER(dim_opportunity_actions[opportunity_id], fact_opportunities[opportunity_id], Both)
)
```

### Pattern C: Transitive Inter-Satellite Cross-Filtering
Filters travel:
$$\text{Satellite A (Actions)} \xrightarrow[\text{Both}]{\text{Upstream}} \text{Spine (Opportunities)} \xrightarrow[\text{Standard}]{\text{Downstream}} \text{Satellite B (Revenue)}$$

```dax
measure 'revenue with active blockers' = 
CALCULATE(
    [recognized revenue],
    dim_opportunity_actions[is_blocker] = 1,
    CROSSFILTER(dim_opportunity_actions[opportunity_id], fact_opportunities[opportunity_id], Both)
)
```

### Pattern D: Virtual Semi-Additive Filter (`KEEPFILTERS` / `TREATAS`)
For scenarios where relationship cross-filtering cannot be overridden or when filtering across non-related tables:

```dax
measure 'opportunities crossfilter upstream' = 
CALCULATE(
    [distinct opportunities],
    KEEPFILTERS(
        FILTER(
            ALLSELECTED(fact_opportunities[opportunity_id]),
            fact_opportunities[opportunity_id] IN VALUES(dim_opportunity_actions[opportunity_id])
        )
    )
)
```
Or via `TREATAS`:
```dax
measure 'opportunities via treatas' = 
CALCULATE(
    [distinct opportunities],
    TREATAS(VALUES(dim_opportunity_actions[opportunity_id]), fact_opportunities[opportunity_id])
)
```
