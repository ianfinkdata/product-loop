# Hardened Power Query M-to-Python SQLite Connector Reference

> **Purpose:** Companion security note for the checked-in reference fixture `products/pbip-workbench/shared/PBIP_Files/crossfilter_demo/crossfilter_sales.SemanticModel/definition/expressions.tmdl`.  
> **Why this exists:** Red Team audit finding **R-P1-3** flagged three hardening gaps in the fixture's `DbTables` expression if copied verbatim into production models. The checked-in fixture stays read-only and untouched here so Power BI Desktop compatibility is preserved; **use the hardened pattern below whenever copying this connector into a new project.**

---

## Hardening Gaps in the Legacy Fixture Pattern

1. **Unescaped path interpolation:** `db_path = '" & CleanDbPath & "'` breaks or executes unintended Python if `DbFilePath` contains a single quote (`'`).
2. **Read-write SQLite connection:** `sqlite3.connect(db_path)` omits `?mode=ro` URI mode, allowing unintended writes or `-wal`/`-shm` side-effect creation.
3. **Unescaped SQL identifier + `globals()` mutation:** `globals()[tbl] = pd.read_sql_query(f'SELECT * FROM "{tbl}"', conn)` neither escapes embedded `"` in table names nor isolates loaded DataFrames from module globals (`sqlite3`, `pd`, `conn`).

## Recommended Hardened Pattern (Copy-Paste)

Use `json.dumps`-style escaping (or double-escaped quotes / raw Power Query parameters), open SQLite strictly in read-only URI mode, quote identifiers safely, and collect tables into a local dictionary (or explicit allowlisted table variables) rather than mutating `globals()`:

```powerquery
expression DbTables =
    let
        // Escape backslashes and double quotes before embedding into Python
        EscapedDbPath = Text.Replace(Text.Replace(DbFilePath, "\", "\\"), """", "\"""),
        PythonScript = Text.Combine({
            "from pathlib import Path",
            "import sqlite3",
            "import pandas as pd",
            "",
            "db_path = Path(""" & EscapedDbPath & """).resolve()",
            "if not db_path.is_file():",
            "    raise FileNotFoundError(f'SQLite DB not found: {db_path}')",
            "uri = f'file:{db_path.as_posix()}?mode=ro'",
            "tables_out = {}",
            "with sqlite3.connect(uri, uri=True) as conn:",
            "    cur = conn.execute(""SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"")",
            "    for (tbl,) in cur.fetchall():",
            "        quoted = '""' + str(tbl).replace('""', '""""') + '""'",
            "        tables_out[tbl] = pd.read_sql_query(f'SELECT * FROM {quoted}', conn)",
            "# Bind explicitly only expected tables (avoid unrestricted globals()[tbl]):",
            "fact_opportunities = tables_out.get('fact_opportunities')",
            "dim_calendar = tables_out.get('dim_calendar')",
            "dim_comp = tables_out.get('dim_comp')",
            "dim_opportunity_actions = tables_out.get('dim_opportunity_actions')",
            "dim_opportunity_status = tables_out.get('dim_opportunity_status')",
            "dim_revenue = tables_out.get('dim_revenue')"
        }, "#(lf)"),
        Source = Python.Execute(PythonScript)
    in
        Source
```

## Notes for Databricks / Production Promotion
- For production enterprise models, prefer **native Power BI / Databricks connectors** (Direct Lake or Databricks SQL Warehouse with Unity Catalog governance) rather than embedded `Python.Execute`.
- Keep consumer access and Row-Level Security inside Power BI Workspaces / Apps so you manage permissions once where customers already work.
- For offline Python / Agent analysis outside Power BI Desktop, use [`load_sqlite_to_dataframes.py`](./load_sqlite_to_dataframes.py), which enforces `?mode=ro` URI mode and single-statement read-only SQL validation.
