---
name: chat-to-query
description: >-
  Agent workflow for turning natural-language questions into verified, read-only,
  Python-friendly SQLite queries and DataFrames using
  products/pbip-workbench/feat/lineage-and-sql-explorer/delivery/load_sqlite_to_dataframes.py.
  Use whenever a user asks to explore, aggregate, slice, join, or export data from
  a local SQLite .db file.
license: MIT
---

# Chat-to-Query Agent Skill

Let the LLM do the language reasoning and SQL authoring; let `products/pbip-workbench/feat/lineage-and-sql-explorer/delivery/load_sqlite_to_dataframes.py` handle safe read-only execution, schema grounding, and DataFrame/file output.

## Workflow (Always Follow in Order)

### 1. Discover Databases & Ground the Schema First
Never guess table names, column names, join keys, or date formats. Inspect the target database first:

```bash
# List available databases in products/pbip-workbench/shared/data/
python3 products/pbip-workbench/feat/lineage-and-sql-explorer/delivery/load_sqlite_to_dataframes.py --list-dbs

# Emit compact schema + foreign keys + 2 sample rows per table
python3 products/pbip-workbench/feat/lineage-and-sql-explorer/delivery/load_sqlite_to_dataframes.py --db cross_filter_sample --emit-context
```

Check the sample rows carefully before writing SQL:
- Notice whether date keys are integers (`20250501` `YYYYMMDD`) or ISO strings (`2025-05-01`).
- Notice whether foreign keys are formally declared or implied by column names (e.g., `payout_datekey` -> `dim_calendar.datekey`).
- Notice grain differences between tables (e.g., multiple split-commission rows per `opportunity_id`) to avoid fan-out double counting.

### 2. Author Clean, Read-Only, Python-Friendly SQLite
Write a single `SELECT` or `WITH` (CTE) statement following these conventions:
- **Explicit aliases:** Always alias tables (`c`, `cal`, `f`) and every computed column in clean `snake_case` (e.g., `AS total_commission_payout`).
- **SQLite dialect:** Use standard SQLite functions (`ROUND()`, `COALESCE()`, `STRFTIME()`, `SUBSTR()`, `CAST()`, window functions). Avoid T-SQL / Postgres-only syntax (`TOP`, `DATE_TRUNC`, `ILIKE`).
- **Deterministic order:** Include `ORDER BY` whenever returning rankings, time series, or breakdowns.
- **No fan-out surprises:** When joining 1:N tables, aggregate each grain in its own CTE before joining.

### 3. Execute & Verify via the Read-Only Runner
Run the query through `products/pbip-workbench/feat/lineage-and-sql-explorer/delivery/load_sqlite_to_dataframes.py` (opens SQLite in `mode=ro` URI mode and blocks all DDL/DML keywords and stacked statements):

```bash
python3 products/pbip-workbench/feat/lineage-and-sql-explorer/delivery/load_sqlite_to_dataframes.py --db cross_filter_sample \
  --sql "
    SELECT
      c.rep_name,
      SUBSTR(CAST(c.payout_datekey AS TEXT), 1, 6) AS year_month,
      COUNT(*) AS payout_rows,
      ROUND(SUM(c.commission_payout), 2) AS total_commission_payout
    FROM dim_comp AS c
    GROUP BY c.rep_name, year_month
    ORDER BY year_month, total_commission_payout DESC
  "
```

For longer multi-CTE queries, write to a temporary `.sql` file (e.g. `/tmp/query.sql`) and run `--sql-file /tmp/query.sql`.

When presenting results to the user:
1. Show the exact SQL executed (so it can be reused or pasted into Python/Power BI).
2. Present the rendered result table (or summary if large) and note row count / any truncation (`--max-rows`).
3. Sanity-check totals or row counts if joins were involved.

### 4. Python / DataFrame & Export Handoff
When the user wants to continue in Python (pandas analysis, plotting, Power BI Python connector, or file export):

- **CLI export** (`.csv`, `.json`, or `.md`):
  ```bash
  python3 products/pbip-workbench/feat/lineage-and-sql-explorer/delivery/load_sqlite_to_dataframes.py --db cross_filter_sample \
    --sql "SELECT ..." --export /tmp/rep_monthly_breakdown.csv
  ```
- **Direct Python import** (returns a `pandas.DataFrame`, or `SimpleTable` if pandas is not installed):
  ```python
  import sys
  from pathlib import Path

  sys.path.insert(0, str(Path("products/pbip-workbench/feat/lineage-and-sql-explorer/delivery").resolve()))
  from load_sqlite_to_dataframes import query_to_dataframe, load_tables

  df = query_to_dataframe("products/pbip-workbench/shared/data/cross_filter_sample.db", """
      SELECT rep_name, ROUND(SUM(commission_payout), 2) AS total_payout
      FROM dim_comp
      GROUP BY rep_name
      ORDER BY total_payout DESC
  """)
  ```

## Guardrails
- **Strictly read-only:** Never bypass `connect_readonly()` / `validate_readonly_sql()` when querying user databases.
- **Fixture safety:** Never overwrite, modify, or drop checked-in `.db` files in `products/pbip-workbench/shared/data/` or `products/pbip-workbench/shared/PBIP_Files/`. Direct experimental exports to `/tmp/` or a user-specified output path.
- **No fabricated numbers:** Always execute the SQL and report the actual query output.
