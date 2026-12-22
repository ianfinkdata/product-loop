---
name: tmdl-model-expander
description: >-
  Audits, documents, and enriches Power BI / Microsoft Fabric TMDL semantic models.
  Injects table and column descriptions (/// doc-comments), synthesizes subject-aware
  business measures, and implements controlled star-schema upstream cross-filtering DAX
  patterns while preserving strict TMDL indentation, UUID tags, and CRLF line endings.
license: MIT
---

# TMDL Semantic Model Expander

This skill provides repeatable, automated workflows for expanding Power BI / Microsoft Fabric semantic models authored in **Tabular Model Definition Language (TMDL)** format. It audits documentation completeness, injects context-aware descriptions for tables and columns, generates subject-aware business measures, and implements controlled **"crossfilter upstream"** DAX patterns for hub-and-satellite architectures.

---

## When to Use This Skill

Activate this skill whenever you need to:
1. **Document TMDL Models:** Add or update missing table, column, and measure descriptions using native TMDL `/// ` doc-comments.
2. **Author Subject-Aware Measures:** Inspect model tables, relationships, and business logic to generate foundational volume, rate, lifecycle conversion, and time intelligence DAX measures.
3. **Implement Hub-and-Satellite Cross-Filtering:** Solve sparse satellite filtering scenarios (e.g. slicing core spine opportunities by downstream task blockers or commission tiers) using measure-based `CROSSFILTER(..., Both)` or virtual `KEEPFILTERS(FILTER(...))` without breaking physical star schema relationships.
4. **Audit & Synchronize TMDL Models:** Validate RFC 4122 UUID `lineageTag` integrity, verify tab indentation, ensure CRLF line endings, and keep `definition/tables/*.tmdl` synchronized with `TMDLScripts/Script 1.tmdl`.

---

## Quick Start: Auditing an Existing Model

Run the bundled model auditor to inspect description coverage and UUID validity:

```bash
python .agents/skills/tmdl-model-expander/scripts/inspect_tmdl_model.py [PATH_TO_SEMANTIC_MODEL]
```

Example on default repository model:
```bash
python3 .agents/skills/tmdl-model-expander/scripts/inspect_tmdl_model.py \
  products/pbip-workbench/shared/PBIP_Files/crossfilter_demo/crossfilter_sales.SemanticModel
```

To output machine-readable JSON:
```bash
python3 .agents/skills/tmdl-model-expander/scripts/inspect_tmdl_model.py \
  products/pbip-workbench/shared/PBIP_Files/crossfilter_demo/crossfilter_sales.SemanticModel --json
```

---

## Standard Workflow

```mermaid
flowchart TD
    A["1. Inspect Model Schema & Topology<br/>(inspect_tmdl_model.py)"] --> B["2. Audit Documentation Coverage"]
    B --> C["3. Inject TMDL Descriptions (/// comments)"]
    C --> D["4. Synthesize Subject-Aware Measures"]
    D --> E["5. Implement Crossfilter Upstream Patterns"]
    E --> F["6. Sync TMDLScripts & Validate Parser"]
```

### Step 1: Inspect Model Schema & Topology
1. Identify the semantic model root folder (e.g., `*.SemanticModel/definition/`).
2. Read `relationships.tmdl` to understand cardinalities, active/inactive dates, and filter directions.
3. Read `model.tmdl` and each table file in `definition/tables/*.tmdl`.
4. Run `inspect_tmdl_model.py` to assess undocumented tables, columns, and existing measures.

### Step 2: Inject Contextual TMDL Descriptions
Follow the formatting rules documented in [`references/tmdl_syntax_rules.md`](references/tmdl_syntax_rules.md):
- **Table Doc:** Placed at indentation level 0 (no leading whitespace) immediately before `table <name>`:
  ```tmdl
  /// Central lifecycle entity spine holding exactly one row per tracked opportunity.
  table fact_opportunities
  ```
- **Column Doc:** Indented by exactly **1 tab** (`\t`) immediately before `column <name>`:
  ```tmdl
  	/// Primary key uniquely identifying each sales opportunity.
  	column opportunity_id
  		dataType: int64
  ```
- **Measure Doc:** Indented by exactly **1 tab** (`\t`) immediately before `measure '<name>' = ...`:
  ```tmdl
  	/// Total unweighted pipeline value across opportunities.
  	measure 'total estimated deal value' = SUM(fact_opportunities[estimated_deal_value])
  ```

### Step 3: Author Subject-Aware Measures
Structure new DAX measures logically based on table roles:
1. **Fact / Central Spine Measures:**
   - Base counts (`DISTINCTCOUNTNOBLANK`), totals (`SUM`), and averages (`AVERAGE`).
   - State-filtered counts (`CALCULATE([count], status[is_active] = 1)`).
   - Win rates and resolution ratios (`DIVIDE([Won], [Won + Lost], 0)`).
   - Role-playing date measures (`USERELATIONSHIP(fact[created_datekey], dim_calendar[datekey])`).
2. **Sparse Satellite Measures:**
   - Financial schedules (booked vs. recognized vs. deferred).
   - Attribution & commission splits (`SUM(comp[commission_payout])`).
   - Task throughput and blocker counts (`COUNTROWS`, blocker flags, average aging).

> [!IMPORTANT]
> Always generate genuinely unique RFC 4122 UUIDs for each measure's `lineageTag:`. Never reuse existing GUIDs.

### Step 4: Implement Upstream Cross-Filtering
When users need to filter central spine metrics by attributes belonging to sparse downstream satellites:
1. **Preserve Single-Direction Physical Relationships:** Keep relationships in `relationships.tmdl` strictly $1 \to M$ from the spine to satellites.
2. **Apply Dynamic Bidirectional Filtering in DAX:**
   ```dax
   measure 'pipeline value with actions' = 
   CALCULATE(
       [total estimated deal value],
       CROSSFILTER(dim_opportunity_actions[opportunity_id], fact_opportunities[opportunity_id], Both)
   )
   ```
3. **Transitive Inter-Satellite Propagation:** To slice revenue by task blockers:
   ```dax
   measure 'revenue with active blockers' = 
   CALCULATE(
       [recognized revenue],
       dim_opportunity_actions[is_blocker] = 1,
       CROSSFILTER(dim_opportunity_actions[opportunity_id], fact_opportunities[opportunity_id], Both)
   )
   ```
4. Consult [`references/dax_crossfilter_patterns.md`](references/dax_crossfilter_patterns.md) for deep-dive examples and virtual relationship patterns (`KEEPFILTERS(FILTER(...))`).

### Step 5: Synchronize TMDL Scripts & Verify
1. If the model includes a concatenated `TMDLScripts/Script 1.tmdl` mirror, update it to reflect the table changes, ensuring each line is indented with **1 extra tab** under the top-level `createOrReplace` statement.
2. Run the repository parser to confirm structural integrity:
   ```bash
   python3 products/pbip-workbench/feat/lineage-and-sql-explorer/delivery/extract_m_and_sql.py \
     --input-dir <path_to_tables> --output temp_check
   ```
3. Run the automated skill test suite:
   ```bash
   python3 .agents/skills/tmdl-model-expander/scripts/test_model_expansion.py
   ```

---

## Testing & Verification Rigor

For an in-depth breakdown of passing vs. failing criteria and how the test suite prevents false positives and impossible/flaky failures, see [`references/testing_and_validation.md`](references/testing_and_validation.md).

Key safeguards enforced:
1. **Negative Control Baseline:** Proves the auditor detects missing descriptions by asserting `0.0%` coverage on synthetic bare tables before testing populated tables.
2. **RFC 4122 UUID Enforcement:** Validates `lineageTag` formatting via strict regular expression matching.
3. **Independent Parser Validation:** Executes `products/pbip-workbench/feat/lineage-and-sql-explorer/delivery/extract_m_and_sql.py` against modified tables to ensure zero syntax regressions.
4. **Offline & Encoding Resilience:** Guaranteed zero network dependencies and UTF-8 console re-configuration to avoid code page crashes on Windows.

---

## Common Mistakes to Avoid

- **Using Spaces Instead of Tabs:** TMDL requires tab indentation (`\t`). Spaces for indentation cause Power BI Desktop parsing errors.
- **Converting CRLF to LF:** On Windows semantic models, committing LF line endings can cause Git churn and Power BI Desktop recovery prompts. Always preserve CRLF (`\r\n`).
- **Setting Physical Bidirectional Relationships:** Do not modify `relationships.tmdl` to force `crossFilteringBehavior: bothDirections`. Use measure-based `CROSSFILTER(..., Both)` instead.
- **Duplicating UUIDs:** Every column and measure must carry a distinct `lineageTag` GUID.
- **Forgetting Doc-Comment Slashes:** Doc-comments must use triple slashes `/// `, not `//` or `/* */`.
