#!/usr/bin/env python3
"""
load_sqlite_to_dataframes.py - Read-Only SQLite Schema Context & DataFrame Runner.

Provides two clean workflows for Python 3.9+ (pandas optional, stdlib fallback):
  1. Power BI / Python connector compatibility via `load_tables(db_path)`.
  2. Agent-driven Chat-to-Query execution:
       - Discover local SQLite databases (`--list-dbs`)
       - Emit compact schema + FK + sample-row context for an LLM (`--schema` / `--emit-context`)
       - Execute validated read-only SELECT/WITH SQL into a DataFrame (`--sql` / `--sql-file`)
       - Render Markdown/table/CSV/JSON previews and export results (`--format`, `--export`)
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import pathlib
import re
import sqlite3
from typing import Any, Dict, List, Optional, Tuple

try:
    import pandas as pd
except ImportError:  # pragma: no cover - graceful fallback per repo standards
    pd = None  # type: ignore[assignment]


PRODUCT_ROOT = pathlib.Path(__file__).resolve().parents[3]
DEFAULT_DATA_DIR = PRODUCT_ROOT / "shared" / "data"
DEFAULT_DB = DEFAULT_DATA_DIR / "cross_filter_sample.db"

FORBIDDEN_SQL_KEYWORDS = {
    "INSERT",
    "UPDATE",
    "DELETE",
    "DROP",
    "ALTER",
    "CREATE",
    "REPLACE",
    "ATTACH",
    "DETACH",
    "VACUUM",
    "REINDEX",
    "PRAGMA",
}


# ---------------------------------------------------------------------------
# Lightweight fallback when pandas is not installed
# ---------------------------------------------------------------------------

class SimpleTable:
    """Minimal DataFrame-like fallback when pandas is unavailable."""

    def __init__(self, columns: List[str], rows: List[Tuple[Any, ...]]) -> None:
        self.columns = columns
        self.rows = rows

    def __len__(self) -> int:
        return len(self.rows)

    def head(self, n: int = 25) -> "SimpleTable":
        return SimpleTable(self.columns, self.rows[:n])

    def to_dict(self, orient: str = "records") -> List[Dict[str, Any]]:
        return [dict(zip(self.columns, r)) for r in self.rows]


# ---------------------------------------------------------------------------
# Backward-Compatible Power BI / Python Loader API
# ---------------------------------------------------------------------------

def get_sqlite_tables(conn: sqlite3.Connection) -> List[str]:
    """Retrieve all user table names from SQLite, ignoring internal sqlite tables."""
    cursor = conn.cursor()
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;"
    )
    return [row[0] for row in cursor.fetchall()]


def load_tables(db_path: str | pathlib.Path) -> Dict[str, Any]:
    """Connect to SQLite database (read-only) and read all tables into a dict of DataFrames."""
    path = pathlib.Path(db_path).resolve()
    conn = connect_readonly(path)
    try:
        tables = get_sqlite_tables(conn)
        dfs: Dict[str, Any] = {}
        for tbl in tables:
            sql = f"SELECT * FROM {quote_ident(tbl)}"
            if pd is not None:
                dfs[tbl] = pd.read_sql_query(sql, conn)
            else:
                cur = conn.execute(sql)
                cols = [d[0] for d in cur.description or []]
                dfs[tbl] = SimpleTable(cols, cur.fetchall())
        return dfs
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Read-Only Connection, Validation & Query Execution
# ---------------------------------------------------------------------------

def quote_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def connect_readonly(db_path: pathlib.Path) -> sqlite3.Connection:
    resolved = db_path.resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"Database file not found: {resolved}")
    return sqlite3.connect(f"file:{resolved.as_posix()}?mode=ro", uri=True)


def validate_readonly_sql(sql: str) -> str:
    """Ensure SQL is a single read-only SELECT / WITH / EXPLAIN statement."""
    cleaned = sql.strip().rstrip(";").strip()
    if not cleaned:
        raise ValueError("SQL query is empty.")
    no_comments = re.sub(r"--[^\n]*", " ", cleaned)
    no_comments = re.sub(r"/\*.*?\*/", " ", no_comments, flags=re.S)
    outside_strings = re.sub(r"'[^']*'", "''", no_comments)
    if ";" in outside_strings:
        raise ValueError("Multiple SQL statements are not permitted in read-only mode.")
    tokens = re.findall(r"\b[A-Za-z_]+\b", outside_strings.upper())
    if not tokens or tokens[0] not in {"SELECT", "WITH", "EXPLAIN"}:
        raise ValueError(
            f"Only read-only SELECT/WITH/EXPLAIN queries are allowed (got {tokens[0] if tokens else 'empty'})."
        )
    bad = [t for t in tokens if t in FORBIDDEN_SQL_KEYWORDS]
    if bad:
        raise ValueError(f"Forbidden write/DDL keyword(s) in read-only query: {', '.join(sorted(set(bad)))}")
    return cleaned


def query_to_dataframe(db_path: str | pathlib.Path, sql: str) -> Any:
    """Execute a validated read-only SQL query and return a DataFrame (or SimpleTable)."""
    safe_sql = validate_readonly_sql(sql)
    conn = connect_readonly(pathlib.Path(db_path))
    try:
        if pd is not None:
            return pd.read_sql_query(safe_sql, conn)
        cur = conn.execute(safe_sql)
        cols = [d[0] for d in cur.description or []]
        return SimpleTable(cols, cur.fetchall())
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Schema Introspection & Agent Context Formatting
# ---------------------------------------------------------------------------

def inspect_schema(db_path: pathlib.Path, sample_rows: int = 0) -> Dict[str, Any]:
    """Return structured schema metadata: tables, views, columns, PKs, FKs, and optional sample rows."""
    conn = connect_readonly(db_path)
    try:
        cur = conn.cursor()
        objs = cur.execute(
            """
            SELECT name, type FROM sqlite_master
            WHERE type IN ('table', 'view') AND name NOT LIKE 'sqlite_%'
            ORDER BY CASE type WHEN 'table' THEN 0 ELSE 1 END, name
            """
        ).fetchall()

        tables: Dict[str, Dict[str, Any]] = {}
        fks: List[Dict[str, str]] = []
        for name, typ in objs:
            qn = quote_ident(name)
            cols_raw = cur.execute(f"PRAGMA table_info({qn})").fetchall()
            row_count = cur.execute(f"SELECT COUNT(*) FROM {qn}").fetchone()[0]
            cols = [
                {
                    "name": c[1],
                    "type": (c[2] or "TEXT").upper(),
                    "is_pk": bool(c[5]),
                }
                for c in cols_raw
            ]
            samples: List[Dict[str, Any]] = []
            if sample_rows > 0 and row_count > 0:
                s_cur = conn.execute(f"SELECT * FROM {qn} LIMIT ?", (sample_rows,))
                s_cols = [d[0] for d in s_cur.description or []]
                samples = [dict(zip(s_cols, row)) for row in s_cur.fetchall()]

            tables[name] = {
                "name": name,
                "type": typ,
                "row_count": row_count,
                "columns": cols,
                "samples": samples,
            }
            if typ == "table":
                for fk in cur.execute(f"PRAGMA foreign_key_list({qn})").fetchall():
                    fks.append(
                        {
                            "from_table": name,
                            "from_column": fk[3],
                            "to_table": fk[2],
                            "to_column": fk[4],
                        }
                    )
    finally:
        conn.close()
    return {"db_path": db_path.resolve(), "tables": tables, "foreign_keys": fks}


def format_schema_summary(schema: Dict[str, Any]) -> str:
    """Format compact, LLM-ready schema context (tables, types, PKs, FKs, and optional sample rows)."""
    lines = [f"Database: {schema['db_path'].name} ({schema['db_path']})", ""]
    for tname, tinfo in schema["tables"].items():
        cols_s = ", ".join(
            f"{c['name']} ({c['type']}{' PK' if c['is_pk'] else ''})"
            for c in tinfo["columns"]
        )
        lines.append(f"- [{tinfo['type']}] {tname} ({tinfo['row_count']:,} rows): {cols_s}")
        for idx, sample in enumerate(tinfo.get("samples") or [], start=1):
            compact = ", ".join(f"{k}={v!r}" for k, v in sample.items())
            lines.append(f"    sample {idx}: {compact}")
    if schema["foreign_keys"]:
        lines.append("\nForeign Keys:")
        for fk in schema["foreign_keys"]:
            lines.append(
                f"- {fk['from_table']}.{fk['from_column']} -> {fk['to_table']}.{fk['to_column']}"
            )
    else:
        lines.append("\nForeign Keys: (none declared in PRAGMA foreign_key_list — verify join keys from column names/samples)")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Rendering, Export & DB Discovery
# ---------------------------------------------------------------------------

def df_to_markdown(df: Any, max_rows: int = 25) -> str:
    cols = list(df.columns)
    total = len(df)
    if pd is not None and isinstance(df, pd.DataFrame):
        rows = [tuple(r) for r in df.head(max_rows).itertuples(index=False, name=None)]
    else:
        rows = df.head(max_rows).rows

    if not cols:
        return "_No columns returned._"
    lines = [
        "| " + " | ".join(str(c) for c in cols) + " |",
        "| " + " | ".join("---" for _ in cols) + " |",
    ]
    for r in rows:
        vals = [str(v if v is not None else "—").replace("|", "\\|").replace("\n", " ") for v in r]
        lines.append("| " + " | ".join(vals) + " |")
    if total > max_rows:
        lines.append(f"\n_Showing {max_rows} of {total:,} rows._")
    return "\n".join(lines)


def render_output(df: Any, fmt: str = "markdown", max_rows: int = 25) -> str:
    if fmt == "json":
        if pd is not None and isinstance(df, pd.DataFrame):
            return df.head(max_rows).to_json(orient="records", indent=2)
        return json.dumps(df.head(max_rows).to_dict(orient="records"), indent=2, default=str)
    if fmt == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(list(df.columns))
        rows = (
            df.head(max_rows).itertuples(index=False, name=None)
            if (pd is not None and isinstance(df, pd.DataFrame))
            else df.head(max_rows).rows
        )
        for r in rows:
            writer.writerow(list(r))
        return buf.getvalue().rstrip()
    if fmt == "table" and pd is not None and isinstance(df, pd.DataFrame):
        return df.head(max_rows).to_string(index=False)
    return df_to_markdown(df, max_rows=max_rows)


def export_dataframe(df: Any, export_path: pathlib.Path) -> pathlib.Path:
    export_path.parent.mkdir(parents=True, exist_ok=True)
    ext = export_path.suffix.lower()
    if ext == ".csv":
        if pd is not None and isinstance(df, pd.DataFrame):
            df.to_csv(export_path, index=False, encoding="utf-8")
        else:
            export_path.write_text(render_output(df, fmt="csv", max_rows=len(df)) + "\n", encoding="utf-8")
    elif ext == ".json":
        export_path.write_text(render_output(df, fmt="json", max_rows=len(df)) + "\n", encoding="utf-8")
    else:
        export_path.write_text(df_to_markdown(df, max_rows=len(df)) + "\n", encoding="utf-8")
    return export_path


def discover_dbs(data_dir: pathlib.Path = DEFAULT_DATA_DIR) -> List[pathlib.Path]:
    if not data_dir.is_dir():
        return []
    return sorted(
        [p for p in data_dir.iterdir() if p.is_file() and p.suffix.lower() in {".db", ".sqlite", ".sqlite3"}]
    )


def resolve_db_path(db_arg: str) -> pathlib.Path:
    p = pathlib.Path(db_arg)
    if p.is_file():
        return p.resolve()
    for cand in discover_dbs():
        if cand.name.lower() == db_arg.lower() or cand.stem.lower() == db_arg.lower():
            return cand.resolve()
    raise FileNotFoundError(
        f"Database '{db_arg}' not found. Available in data/: {[c.name for c in discover_dbs()]}"
    )


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Inspect SQLite schema context or run read-only SQL into DataFrames."
    )
    parser.add_argument(
        "--db-path",
        "--db",
        dest="db_path",
        type=str,
        default=str(DEFAULT_DB),
        help=f"SQLite database path, filename, or stem (default: data/{DEFAULT_DB.name}).",
    )
    parser.add_argument("--list-dbs", action="store_true", help="List available SQLite databases in data/.")
    parser.add_argument("--schema", action="store_true", help="Print schema summary (tables, columns, FKs) and exit.")
    parser.add_argument(
        "--emit-context",
        action="store_true",
        help="Print schema context with sample rows for LLM SQL authoring and exit.",
    )
    parser.add_argument(
        "--samples",
        type=int,
        default=None,
        help="Number of sample rows per table for --schema/--emit-context (default: 2 for --emit-context, 0 for --schema).",
    )
    parser.add_argument("--sql", type=str, default=None, help="Explicit read-only SELECT/WITH/EXPLAIN SQL query.")
    parser.add_argument("--sql-file", type=pathlib.Path, default=None, help="Path to a .sql file to execute read-only.")
    parser.add_argument(
        "--format",
        choices=["markdown", "table", "csv", "json"],
        default="markdown",
        help="Output preview format (default: markdown).",
    )
    parser.add_argument("--max-rows", type=int, default=25, help="Max rows to print in preview (default: 25).")
    parser.add_argument("--export", type=pathlib.Path, default=None, help="Optional output file (.csv, .json, or .md).")
    args = parser.parse_args()

    if args.list_dbs:
        dbs = discover_dbs()
        print("Available databases in data/:")
        for d in dbs:
            print(f"  - {d.name} ({round(d.stat().st_size / 1024, 1)} KB)")
        return

    db_path = resolve_db_path(args.db_path)

    if args.schema or args.emit_context:
        sample_n = args.samples if args.samples is not None else (2 if args.emit_context else 0)
        schema = inspect_schema(db_path, sample_rows=max(0, sample_n))
        print(format_schema_summary(schema))
        return

    sql: Optional[str] = None
    if args.sql:
        sql = validate_readonly_sql(args.sql)
    elif args.sql_file:
        sql = validate_readonly_sql(args.sql_file.read_text(encoding="utf-8"))

    if sql is not None:
        df = query_to_dataframe(db_path, sql)
        print(render_output(df, fmt=args.format, max_rows=args.max_rows))
        print(f"\nReturned {len(df):,} row(s) x {len(df.columns)} column(s).")
        if args.export:
            export_dataframe(df, args.export)
            print(f"Exported to: {args.export}")
        return

    # Default backward-compatible behavior: load all tables into DataFrames
    print(f"Connecting to: {db_path}")
    dataframes = load_tables(db_path)
    print(f"Successfully loaded {len(dataframes)} tables:\n")
    for name, df in dataframes.items():
        print(f"  - {name}: {len(df):,} rows x {len(df.columns)} columns")


if __name__ == "__main__":
    main()
