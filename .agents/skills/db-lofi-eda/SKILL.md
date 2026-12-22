---
name: db-lofi-eda
description: >-
  Runs a configurable lo-fi exploratory data analysis (EDA) on local SQLite
  database files, producing a Markdown (.md) prototype with (1) a deterministic
  summary of tables, columns, PBIP visuals, and TMDL measures, (2) a
  non-deterministic inferred dictionary and domain ontology, and (3) a lo-fi
  visual representation using the paired PBIP report side as a rough template.
license: MIT
---

# Lo-Fi Database EDA & PBIP-Templated Prototype Skill

Use this skill whenever the user wants a rapid, token-efficient, Markdown-based EDA and lo-fi visual prototype for one or more local SQLite `.db` / `.sqlite` files in the repository.

> **Why SQLite?** It serves as a **zero-cost, warehouse-free, Python-native prototype proxy** for a regularly refreshing database (e.g., Databricks Gold tables or data-warehouse extracts)—so teams can profile schema/data drift and validate reporting layouts in Git before spending warehouse compute or Power BI build time.

## Workflow

### 1. Discover Available Databases
List available database files in `products/pbip-workbench/shared/data/` and see which PBIP projects they auto-match:

```bash
python3 products/pbip-workbench/feat/lineage-and-sql-explorer/delivery/db_lofi_eda.py --list
```

### 2. Generate Lo-Fi EDA Markdown Prototype(s)
Run the stdlib-only, strictly read-only (`?mode=ro`) script against a selected database or across all databases:

```bash
# Target a specific database
python3 products/pbip-workbench/feat/lineage-and-sql-explorer/delivery/db_lofi_eda.py \
  --db cross_filter_sample.db

python3 products/pbip-workbench/feat/lineage-and-sql-explorer/delivery/db_lofi_eda.py \
  --db calendar.db

# Generate for all databases in shared/data/
python3 products/pbip-workbench/feat/lineage-and-sql-explorer/delivery/db_lofi_eda.py --all

# Optional: supply explicit PBIP template, ontology overrides, or output path
python3 products/pbip-workbench/feat/lineage-and-sql-explorer/delivery/db_lofi_eda.py \
  --db cross_filter_sample.db \
  --pbip products/pbip-workbench/shared/PBIP_Files/crossfilter_demo/crossfilter_sales.pbip \
  --ontology-json path/to/ontology.json \
  --output /tmp/custom_eda.md
```

### 3. Output Structure (3 Parts)
Generated Markdown files default to `products/pbip-workbench/feat/lineage-and-sql-explorer/discovery/generated_eda/<db_stem>_lofi_eda.md` and contain:

1. **Part 1 — Deterministic Summary:** Exact SQLite `sqlite_master` / `PRAGMA` tables, views, columns, null %, distinct counts, min/max/mean/top-3 values, foreign keys, plus PBIR report visuals and TMDL measures from the matched `.pbip` project.
2. **Part 2 — Non-Deterministic Dictionary & Ontology:** Clearly separated inferred semantic layer with entity roles, FK sparsity coverage ratios, Mermaid `erDiagram`, `Subject → Predicate → Object` ontology triples, and inferred business column definitions (overridable via `--ontology-json`).
3. **Part 3 — Lo-Fi Visual Prototype:** ASCII wireframe mirroring the matched PBIP report layout plus live SQLite footprint KPIs, entity row-volume bars, FK participation/sparsity bars, and a Mermaid `xychart-beta` chart.

### 4. Guardrails
- Strictly read-only SQLite URI mode (`?mode=ro`) with double-quote-escaped identifiers.
- Refuses writes inside `products/pbip-workbench/shared/data/` or `products/pbip-workbench/shared/PBIP_Files/`.
- Keep Part 1 (deterministic facts) visibly separated from Part 2 (non-deterministic semantic inferences).
- *Note:* Scheduled fiscal/calendar-gate automation (`check_calendar_gate.py` / cron workflow) was intentionally omitted to keep v1 lean; invoke on demand or add a PR/CI step only if a regularly refreshing upstream DB is wired in.
