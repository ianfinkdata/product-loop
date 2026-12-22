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

> [!WARNING]
> **RESTORE NEEDED — Scripts Not Present in `product-loop`:** The companion scripts and workflow referenced below (`scripts/db_lofi_eda.py`, `scripts/check_calendar_gate.py`, and `.github/workflows/calendar-gated-db-eda.yml`) are not currently checked into this repository. Do not execute those commands until the scripts are restored; use `products/pbip-workbench/feat/lineage-and-sql-explorer/delivery/load_sqlite_to_dataframes.py` (via `chat-to-query`) for read-only SQLite inspection in the meantime.

Use this skill whenever the user wants a rapid, token-efficient, Markdown-based EDA and lo-fi visual prototype for one or more local SQLite `.db` / `.sqlite` files in the repository.

## Workflow

### 1. Discover Available Databases
List available database files in `data/` and see which PBIP projects they auto-match:

```bash
python3 scripts/db_lofi_eda.py --list
```

### 2. Generate Lo-Fi EDA Markdown Prototype(s)
Run the stdlib-only script against a selected database (or interactively in a terminal, or across all databases):

```bash
# Interactive numbered menu (in a terminal)
python3 scripts/db_lofi_eda.py

# Target a specific database
python3 scripts/db_lofi_eda.py --db cross_filter_sample.db
python3 scripts/db_lofi_eda.py --db calendar.db

# Generate for all databases in data/
python3 scripts/db_lofi_eda.py --all

# Optional: supply explicit PBIP template or custom non-deterministic ontology JSON
python3 scripts/db_lofi_eda.py --db cross_filter_sample.db \
  --pbip PBIP_Files/crossfilter_demo/crossfilter_sales.pbip \
  --ontology-json path/to/ontology.json \
  --output discovery/prototypes/db-lofi-eda/custom_eda.md
```

### 3. Output Structure (3 Parts)
Each generated `.md` file defaults to `discovery/prototypes/db-lofi-eda/<db_stem>_lofi_eda.md` and contains:
1. **Part 1 — Deterministic Summary:** Exact SQLite `sqlite_master`/`PRAGMA` table, view, column, null %, cardinality, min/max/mean/top-value profiles, foreign keys, plus PBIR report visuals and TMDL measures from the matched `.pbip` project.
2. **Part 2 — Non-Deterministic Dictionary & Ontology:** Clearly separated inferred semantic layer with entity roles, sparsity coverage ratios, Mermaid `erDiagram`, `Subject → Predicate → Object` ontology triples, and inferred business column definitions.
3. **Part 3 — Lo-Fi Visual Prototype:** ASCII wireframe mirroring the PBIP report page layout, populated with live SQLite query outputs (KPI card strip, Unicode progress gauge, horizontal bar chart, pivot/calendar matrix, and Mermaid `xychart-beta` chart).

### 4. Calendar-Gated Automation
For recurring scheduled runs gated on fiscal/calendar patterns (e.g., `first_fiscal_monday`, `last_fiscal_friday`), use:
- Gate script: `scripts/check_calendar_gate.py`
- GitHub Actions workflow: `.github/workflows/calendar-gated-db-eda.yml`

### 5. Guardrails
- Never overwrite checked-in `.db`, `.pbip`, `.Report`, or `.SemanticModel` fixtures.
- Keep Part 1 (deterministic facts) visibly separated from Part 2 (non-deterministic semantic inferences).
- Direct generated outputs to `discovery/prototypes/db-lofi-eda/` or a user-specified `--output` path.
