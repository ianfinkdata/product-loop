#!/usr/bin/env python3
"""
db_lofi_eda.py - Zero-Dependency Lo-Fi SQLite EDA & PBIP-Templated Prototype Generator.

Why SQLite? It serves as a zero-cost, warehouse-free, Python-native prototype proxy
for a regularly refreshing database (e.g., Databricks Gold tables or DW extracts).

Produces a 3-part Markdown (.md) prototype:
  1. Part 1 — Deterministic Summary (SQLite PRAGMA/profiling + PBIR visuals + TMDL measures)
  2. Part 2 — Non-Deterministic Dictionary & Ontology (inferred roles, sparsity, erDiagram, triples)
  3. Part 3 — Lo-Fi Visual Prototype (ASCII PBIP wireframe + live SQLite KPI/bar/chart previews)

Hardening:
  - Strictly read-only SQLite URI connections (?mode=ro)
  - Double-quote-escaped SQL identifiers everywhere
  - Refuses writes inside products/pbip-workbench/shared/ reference fixtures
  - Python 3.9+ standard library only, UTF-8, zero network calls
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import re
import sqlite3
import sys
from typing import Any, Dict, List, Optional, Tuple

PRODUCT_ROOT = pathlib.Path(__file__).resolve().parents[3]
REPO_ROOT = pathlib.Path(__file__).resolve().parents[5]
DEFAULT_DATA_DIR = PRODUCT_ROOT / "shared" / "data"
DEFAULT_PBIP_ROOT = PRODUCT_ROOT / "shared" / "PBIP_Files"
DEFAULT_OUT_DIR = (
    PRODUCT_ROOT / "feat" / "lineage-and-sql-explorer" / "discovery" / "generated_eda"
)
PROTECTED_DIRS = (
    (PRODUCT_ROOT / "shared" / "PBIP_Files").resolve(),
    (PRODUCT_ROOT / "shared" / "data").resolve(),
)

NUMERIC_TYPE_RE = re.compile(r"INT|REAL|FLOA|DOUB|NUM|DEC", re.I)
MEASURE_BLOCK_RE = re.compile(r"^\tmeasure\s+(.+?)\s*=\s*(.*)$")
LINE_COMMENT_RE = re.compile(r"^\s*///\s?(.*)$")


# ---------------------------------------------------------------------------
# Security & Read-Only Helpers
# ---------------------------------------------------------------------------

def quote_ident(name: str) -> str:
    return '"' + str(name).replace('"', '""') + '"'


def connect_readonly(db_path: pathlib.Path) -> sqlite3.Connection:
    resolved = db_path.resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"SQLite database not found: {resolved}")
    return sqlite3.connect(f"file:{resolved.as_posix()}?mode=ro", uri=True)


def _is_within(path: pathlib.Path, parent: pathlib.Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def guard_output_path(out_path: pathlib.Path) -> pathlib.Path:
    resolved = out_path.resolve()
    for protected in PROTECTED_DIRS:
        if _is_within(resolved, protected):
            raise PermissionError(
                f"Refusing to write inside protected fixture directory {protected}: {resolved}"
            )
    return resolved


def _md_cell(value: Any, limit: int = 72) -> str:
    if value is None:
        return "—"
    text = str(value).replace("\r", " ").replace("\n", " ").replace("|", "\\|").strip()
    if len(text) > limit:
        text = text[: limit - 1] + "…"
    return text or "—"


def _human_label(name: str) -> str:
    return re.sub(r"[_\-]+", " ", name).strip()


# ---------------------------------------------------------------------------
# Discovery & PBIP Matching
# ---------------------------------------------------------------------------

def discover_dbs(data_dir: pathlib.Path = DEFAULT_DATA_DIR) -> List[pathlib.Path]:
    if not data_dir.is_dir():
        return []
    return sorted(
        p for p in data_dir.iterdir()
        if p.is_file() and p.suffix.lower() in {".db", ".sqlite", ".sqlite3"}
    )


def resolve_db_path(db_arg: str, data_dir: pathlib.Path = DEFAULT_DATA_DIR) -> pathlib.Path:
    p = pathlib.Path(db_arg)
    if p.is_file():
        return p.resolve()
    for cand in discover_dbs(data_dir):
        if cand.name.lower() == db_arg.lower() or cand.stem.lower() == db_arg.lower():
            return cand.resolve()
    raise FileNotFoundError(f"Database '{db_arg}' not found in {data_dir}.")


def match_pbip_for_db(
    db_path: pathlib.Path,
    pbip_root: pathlib.Path = DEFAULT_PBIP_ROOT,
) -> Tuple[Optional[pathlib.Path], str]:
    """Match a .pbip project by scanning expressions.tmdl for db filename; fallback to first active .pbip."""
    if not pbip_root.is_dir():
        return None, "no PBIP directory found"
    pbips = sorted(p for p in pbip_root.rglob("*.pbip") if "legacy" not in p.parts)
    if not pbips:
        return None, "no active .pbip projects found"

    needle = db_path.name.lower()
    for pbip in pbips:
        for expr in pbip.parent.rglob("expressions.tmdl"):
            if needle in expr.read_text(encoding="utf-8", errors="replace").lower():
                return pbip.resolve(), f"matched via expressions.tmdl reference to `{db_path.name}`"

    return pbips[0].resolve(), "rough layout template fallback (no direct semantic model binding)"


# ---------------------------------------------------------------------------
# Part 1A — Deterministic SQLite Profiling
# ---------------------------------------------------------------------------

def _is_numeric_col(col_type: str, sample_vals: List[Any]) -> bool:
    if NUMERIC_TYPE_RE.search(col_type or ""):
        return True
    non_null = [v for v in sample_vals if v is not None]
    return bool(non_null) and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in non_null)


def profile_sqlite(db_path: pathlib.Path) -> Dict[str, Any]:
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

        entities: List[Dict[str, Any]] = []
        foreign_keys: List[Dict[str, str]] = []
        for obj_name, obj_type in objs:
            q_obj = quote_ident(obj_name)
            row_count = int(cur.execute(f"SELECT COUNT(*) FROM {q_obj}").fetchone()[0])
            cols_raw = cur.execute(f"PRAGMA table_info({q_obj})").fetchall()
            fks_raw = cur.execute(f"PRAGMA foreign_key_list({q_obj})").fetchall() if obj_type == "table" else []

            fk_map: Dict[str, str] = {}
            for fk in fks_raw:
                fk_map[fk[3]] = f"{fk[2]}.{fk[4]}"
                foreign_keys.append({
                    "from_table": obj_name,
                    "from_col": fk[3],
                    "to_table": fk[2],
                    "to_col": fk[4],
                })

            columns: List[Dict[str, Any]] = []
            for c in cols_raw:
                cname = c[1]
                ctype = (c[2] or "TEXT").upper()
                is_pk = bool(c[5])
                q_col = quote_ident(cname)

                null_count, distinct_count, min_val, max_val = cur.execute(
                    f"SELECT SUM(CASE WHEN {q_col} IS NULL THEN 1 ELSE 0 END), "
                    f"COUNT(DISTINCT {q_col}), MIN({q_col}), MAX({q_col}) FROM {q_obj}"
                ).fetchone()
                null_count = int(null_count or 0)
                distinct_count = int(distinct_count or 0)
                null_pct = (null_count / row_count * 100.0) if row_count else 0.0

                sample_vals = [
                    r[0] for r in cur.execute(
                        f"SELECT {q_col} FROM {q_obj} WHERE {q_col} IS NOT NULL LIMIT 50"
                    ).fetchall()
                ]
                mean_val: Optional[float] = None
                top_vals: List[Tuple[Any, int]] = []
                is_num = _is_numeric_col(ctype, sample_vals)
                if is_num and row_count > null_count:
                    raw_avg = cur.execute(f"SELECT AVG({q_col}) FROM {q_obj}").fetchone()[0]
                    if raw_avg is not None:
                        mean_val = float(raw_avg)
                if 0 < distinct_count <= 20:
                    top_vals = [
                        (r[0], int(r[1]))
                        for r in cur.execute(
                            f"SELECT {q_col}, COUNT(*) AS cnt FROM {q_obj} "
                            f"WHERE {q_col} IS NOT NULL GROUP BY {q_col} "
                            f"ORDER BY cnt DESC, {q_col} ASC LIMIT 3"
                        ).fetchall()
                    ]

                columns.append({
                    "name": cname,
                    "type": ctype,
                    "is_pk": is_pk,
                    "fk_target": fk_map.get(cname),
                    "null_pct": null_pct,
                    "distinct": distinct_count,
                    "min": min_val,
                    "max": max_val,
                    "mean": mean_val,
                    "top_vals": top_vals,
                    "is_numeric": is_num,
                })

            entities.append({
                "name": obj_name,
                "type": obj_type,
                "row_count": row_count,
                "columns": columns,
                "outgoing_fks": [fk for fk in foreign_keys if fk["from_table"] == obj_name],
            })

        # Compute FK coverage ratios against target PK tables
        coverage: Dict[Tuple[str, str, str], Tuple[int, int]] = {}
        row_lookup = {e["name"]: e["row_count"] for e in entities}
        for fk in foreign_keys:
            q_from = quote_ident(fk["from_table"])
            q_from_col = quote_ident(fk["from_col"])
            covered = int(
                cur.execute(
                    f"SELECT COUNT(DISTINCT {q_from_col}) FROM {q_from} WHERE {q_from_col} IS NOT NULL"
                ).fetchone()[0]
            )
            total = row_lookup.get(fk["to_table"], 0)
            coverage[(fk["from_table"], fk["from_col"], fk["to_table"])] = (covered, total)
    finally:
        conn.close()

    return {
        "db_path": db_path.resolve(),
        "size_kb": round(db_path.stat().st_size / 1024.0, 1),
        "entities": entities,
        "foreign_keys": foreign_keys,
        "coverage": coverage,
    }


# ---------------------------------------------------------------------------
# Part 1B — Deterministic PBIR Visuals & TMDL Measures Parsing
# ---------------------------------------------------------------------------

def _collect_field_roles(obj: Any, out: Dict[str, List[str]], role: str = "Fields") -> None:
    if isinstance(obj, dict):
        if "Column" in obj and isinstance(obj["Column"], dict):
            ent = obj["Column"].get("Expression", {}).get("SourceRef", {}).get("Entity", "")
            prop = obj["Column"].get("Property", "")
            label = f"{ent}.{prop}" if ent else str(prop)
            if label and label not in out.setdefault(role, []):
                out[role].append(label)
        if "Measure" in obj and isinstance(obj["Measure"], dict):
            ent = obj["Measure"].get("Expression", {}).get("SourceRef", {}).get("Entity", "")
            prop = obj["Measure"].get("Property", "")
            label = f"{ent}.{prop}" if ent else str(prop)
            if label and label not in out.setdefault(role, []):
                out[role].append(label)
        for key, val in obj.items():
            next_role = key if key in {"Category", "Rows", "Columns", "Values", "Y", "Data", "TargetValue", "MaxValue", "Tooltips"} else role
            _collect_field_roles(val, out, next_role)
    elif isinstance(obj, list):
        for item in obj:
            _collect_field_roles(item, out, role)


def parse_pbip_metadata(pbip_path: Optional[pathlib.Path]) -> Dict[str, Any]:
    if not pbip_path or not pbip_path.is_file():
        return {"pages": [], "measures": []}

    pbip_dir = pbip_path.parent
    report_dirs = sorted(pbip_dir.glob("*.Report"))
    model_dirs = sorted(pbip_dir.glob("*.SemanticModel"))

    pages: List[Dict[str, Any]] = []
    if report_dirs:
        pages_dir = report_dirs[0] / "definition" / "pages"
        page_order: List[str] = []
        pages_json = pages_dir / "pages.json"
        if pages_json.is_file():
            page_order = json.loads(pages_json.read_text(encoding="utf-8-sig")).get("pageOrder", [])
        active_page = ""
        if pages_json.is_file():
            active_page = json.loads(pages_json.read_text(encoding="utf-8-sig")).get("activePageName", "")

        dirs = {p.name: p for p in pages_dir.iterdir() if p.is_dir() and (p / "page.json").is_file()} if pages_dir.is_dir() else {}
        ordered = [pid for pid in page_order if pid in dirs] + [pid for pid in sorted(dirs) if pid not in page_order]

        for pid in ordered:
            pdir = dirs[pid]
            pdata = json.loads((pdir / "page.json").read_text(encoding="utf-8-sig"))
            visuals: List[Dict[str, Any]] = []
            vdir = pdir / "visuals"
            if vdir.is_dir():
                for vj in sorted(vdir.rglob("visual.json")):
                    vdata = json.loads(vj.read_text(encoding="utf-8-sig"))
                    vis = vdata.get("visual", {})
                    pos = vdata.get("position", {})
                    roles: Dict[str, List[str]] = {}
                    _collect_field_roles(vis.get("query", {}).get("queryState", {}), roles)
                    visuals.append({
                        "type": vis.get("visualType", "unknown"),
                        "x": int(round(pos.get("x", 0))),
                        "y": int(round(pos.get("y", 0))),
                        "w": int(round(pos.get("width", 0))),
                        "h": int(round(pos.get("height", 0))),
                        "roles": roles,
                    })
            pages.append({
                "name": pdata.get("displayName", pid),
                "is_active": pid == active_page,
                "width": int(pdata.get("width", 1920)),
                "height": int(pdata.get("height", 1080)),
                "visuals": visuals,
            })

    measures: List[Dict[str, str]] = []
    if model_dirs:
        tables_dir = model_dirs[0] / "definition" / "tables"
        if tables_dir.is_dir():
            for tf in sorted(tables_dir.glob("*.tmdl")):
                tname = tf.stem
                lines = tf.read_text(encoding="utf-8", errors="replace").splitlines()
                pending_doc: List[str] = []
                i = 0
                while i < len(lines):
                    line = lines[i]
                    doc_m = LINE_COMMENT_RE.match(line)
                    if doc_m:
                        pending_doc.append(doc_m.group(1).strip())
                        i += 1
                        continue
                    meas_m = MEASURE_BLOCK_RE.match(line)
                    if meas_m:
                        raw_name = meas_m.group(1).strip().strip("'")
                        expr = meas_m.group(2).strip()
                        fmt = "—"
                        j = i + 1
                        while j < len(lines) and (lines[j].startswith("\t\t") or not lines[j].strip()):
                            s = lines[j].strip()
                            if s.startswith("formatString:"):
                                fmt = s.split(":", 1)[1].strip()
                            elif not expr and s and not s.startswith(("lineageTag:", "annotation ", "displayFolder:")):
                                expr = s
                            j += 1
                        measures.append({
                            "table": tname,
                            "name": raw_name,
                            "format": fmt,
                            "expr": expr or "(multi-line DAX)",
                            "doc": " ".join(pending_doc) or "—",
                        })
                        pending_doc = []
                        i = j
                        continue
                    if line.strip():
                        pending_doc = []
                    i += 1

    return {"pages": pages, "measures": measures}


# ---------------------------------------------------------------------------
# Part 2 — Non-Deterministic Semantic Inference (Ontology & Dictionary)
# ---------------------------------------------------------------------------

def infer_entity_role(entity: Dict[str, Any], incoming_fk_count: int) -> str:
    low = entity["name"].lower()
    if entity["type"] == "view":
        return "Derived Reporting View"
    if "calendar" in low or "date" in low:
        return "Conformed Temporal Dimension"
    if "status" in low or "state" in low or (entity["row_count"] <= 20 and incoming_fk_count > 0):
        return "State Machine / Lifecycle Lookup"
    if low.startswith("fact_") or incoming_fk_count >= 2:
        return "Core Entity Spine (Fact Hub)"
    if entity["outgoing_fks"]:
        return "Sparse / Detail Satellite"
    return "Reference Table"


def infer_column_semantic(col: Dict[str, Any]) -> Tuple[str, str]:
    low = col["name"].lower()
    label = _human_label(col["name"])
    if col["is_pk"]:
        return "Primary Key", f"Unique identifier for each row ({label})."
    if col["fk_target"]:
        return "Foreign Key", f"Links to `{col['fk_target']}`."
    if low.startswith("is_") or low.startswith("has_") or low.endswith("_flag"):
        return "Boolean Flag (0/1)", f"Binary operational indicator for `{label}`."
    if "date" in low and col["type"] in {"TEXT", "DATE", "DATETIME"}:
        return "Calendar Date", f"Date attribute capturing `{label}`."
    if "datekey" in low:
        return "Surrogate Date Key", f"Integer/key reference for `{label}`."
    if any(k in low for k in ("pct", "rate", "ratio", "probability")):
        return "Percentage / Rate", f"Proportional metric representing `{label}`."
    if any(k in low for k in ("rev", "arr", "value", "payout", "amount", "cost", "price")):
        return "Monetary Metric", f"Financial value tracking `{label}`."
    if col["is_numeric"]:
        return "Numeric Attribute", f"Quantitative attribute capturing `{label}`."
    return "Categorical / Text Attribute", f"Descriptive attribute for `{label}`."


def _format_num(val: Any) -> str:
    if isinstance(val, float):
        if abs(val) >= 1_000_000:
            return f"{val / 1_000_000:,.2f}M"
        return f"{val:,.2f}"
    if isinstance(val, int):
        return f"{val:,}"
    return _md_cell(val, 24)


def _ascii_bar(ratio: float, width: int = 20) -> str:
    clamped = max(0.0, min(1.0, ratio))
    filled = int(round(clamped * width))
    return "█" * filled + "░" * (width - filled)


# ---------------------------------------------------------------------------
# Markdown Renderer (3 Parts)
# ---------------------------------------------------------------------------

def render_markdown(
    profile: Dict[str, Any],
    pbip_path: Optional[pathlib.Path],
    pbip_reason: str,
    pbip_meta: Dict[str, Any],
    ontology_override: Optional[Dict[str, Any]] = None,
) -> str:
    db_path: pathlib.Path = profile["db_path"]
    entities: List[Dict[str, Any]] = profile["entities"]
    fks: List[Dict[str, str]] = profile["foreign_keys"]
    coverage = profile["coverage"]

    total_tables = sum(1 for e in entities if e["type"] == "table")
    total_views = sum(1 for e in entities if e["type"] == "view")
    total_rows = sum(e["row_count"] for e in entities if e["type"] == "table")
    total_cols = sum(len(e["columns"]) for e in entities)
    try:
        db_display = db_path.relative_to(REPO_ROOT).as_posix()
    except ValueError:
        db_display = db_path.name
    try:
        pbip_display = pbip_path.relative_to(REPO_ROOT).as_posix() if pbip_path else "None"
    except ValueError:
        pbip_display = pbip_path.name if pbip_path else "None"

    lines: List[str] = [
        f"# Lo-Fi EDA Prototype: `{db_path.name}`",
        "",
        "> **Prototype Status:** `exploratory` | Generated by `products/pbip-workbench/feat/lineage-and-sql-explorer/delivery/db_lofi_eda.py`",
        "",
        f"- **Generated:** {dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}",
        f"- **Database Source:** `{db_display}` ({profile['size_kb']} KB) — zero-cost SQLite proxy for a regularly refreshing database",
        f"- **PBIP Template / Model:** `{pbip_display}` ({pbip_reason})",
        f"- **Deterministic Footprint:** {total_tables} table(s), {total_views} view(s), {total_rows:,} table rows, {total_cols} columns, {len(fks)} SQLite FK(s)",
        "",
        "---",
        "",
        "## Part 1: Deterministic Summary (Tables, Columns, Visuals & Measures)",
        "",
        "> [!NOTE]",
        "> Everything in **Part 1** is 100% deterministic—extracted read-only (`?mode=ro`) via SQLite `sqlite_master` / `PRAGMA` queries and PBIR / TMDL metadata parsing.",
        "",
        "### 1.1 Tables & Views Inventory",
        "",
        "| Object | Type | Rows | Columns | Primary Key(s) | Outgoing FKs |",
        "| :--- | :---: | ---: | ---: | :--- | :--- |",
    ]

    for e in entities:
        pks = ", ".join(f"`{c['name']}`" for c in e["columns"] if c["is_pk"]) or "—"
        out_fks = ", ".join(f"`{fk['from_col']}` → `{fk['to_table']}.{fk['to_col']}`" for fk in e["outgoing_fks"]) or "—"
        lines.append(f"| `{e['name']}` | {e['type']} | {e['row_count']:,} | {len(e['columns'])} | {pks} | {out_fks} |")

    lines.extend(["", "### 1.2 Column Profile Summary"])
    for e in entities:
        lines.extend([
            "",
            f"#### `{e['name']}` ({e['type']}, {e['row_count']:,} rows)",
            "",
            "| Column | Type | Keys | Null % | Distinct | Min | Max | Mean / Top Values |",
            "| :--- | :--- | :---: | ---: | ---: | :--- | :--- | :--- |",
        ])
        for c in e["columns"]:
            key_tags = []
            if c["is_pk"]:
                key_tags.append("PK")
            if c["fk_target"]:
                key_tags.append(f"FK→`{c['fk_target'].split('.')[0]}`")
            keys_str = ", ".join(key_tags) or "—"
            if c["mean"] is not None:
                stats_str = f"avg `{_format_num(c['mean'])}`"
            elif c["top_vals"]:
                stats_str = ", ".join(f"`{_md_cell(v, 18)}` ({cnt:,})" for v, cnt in c["top_vals"])
            else:
                stats_str = "—"
            lines.append(
                f"| `{c['name']}` | `{c['type']}` | {keys_str} | {c['null_pct']:.1f}% | "
                f"{c['distinct']:,} | `{_md_cell(c['min'], 18)}` | `{_md_cell(c['max'], 18)}` | {stats_str} |"
            )

    lines.extend(["", "### 1.3 PBIP Report Visuals Inventory", ""])
    if pbip_meta["pages"]:
        lines.append(f"Source PBIP: `{pbip_display}` ({pbip_reason})")
        for page in pbip_meta["pages"]:
            active_tag = " *(active)*" if page["is_active"] else ""
            lines.extend([
                "",
                f"#### Page: **{page['name']}**{active_tag} — `{page['width']}x{page['height']}` ({len(page['visuals'])} visuals)",
                "",
                "| Visual Type | Position (`x, y, w × h`) | Projected Fields (`Role: Fields`) |",
                "| :--- | :--- | :--- |",
            ])
            for v in page["visuals"]:
                role_str = "; ".join(
                    f"**{r}**: " + ", ".join(f"`{f}`" for f in fs)
                    for r, fs in v["roles"].items()
                ) or "—"
                lines.append(f"| `{v['type']}` | `{v['x']}, {v['y']}, {v['w']}×{v['h']}` | {role_str} |")
    else:
        lines.append("_No paired PBIP report pages detected._")

    lines.extend(["", "### 1.4 Semantic Model Measures Inventory", ""])
    if pbip_meta["measures"]:
        lines.extend([
            f"Total measures parsed from TMDL: **{len(pbip_meta['measures'])}** (showing up to 50).",
            "",
            "| Table | Measure | Format | DAX Expression (Compact) | Doc Comment (`///`) |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ])
        for m in pbip_meta["measures"][:50]:
            lines.append(
                f"| `{m['table']}` | `{_md_cell(m['name'], 36)}` | `{_md_cell(m['format'], 22)}` | "
                f"`{_md_cell(m['expr'], 64)}` | {_md_cell(m['doc'], 64)} |"
            )
    else:
        lines.append("_No TMDL measures detected._")

    # Part 2 — Non-Deterministic Semantic Inference
    incoming_counts: Dict[str, int] = {}
    for fk in fks:
        incoming_counts[fk["to_table"]] = incoming_counts.get(fk["to_table"], 0) + 1

    overrides_entities = (ontology_override or {}).get("entities", {})
    overrides_cols = (ontology_override or {}).get("columns", {})

    lines.extend([
        "",
        "---",
        "",
        "## Part 2: Non-Deterministic Dictionary & Domain Ontology",
        "",
        "> [!IMPORTANT]",
        "> **Part 2** is a **non-deterministic semantic interpretation layer**. Entity roles, ontology triples, and column definitions are inferred from schema topology and naming conventions (overridable via `--ontology-json`). Treat these as living hypotheses rather than database constraints.",
        "",
        "### 2.1 Entity-Relationship Ontology Graph",
        "",
        "```mermaid",
        "erDiagram",
    ])
    for e in entities:
        safe_ent = re.sub(r"[^A-Za-z0-9_]", "_", e["name"])
        lines.append(f"    {safe_ent} {{")
        for c in e["columns"][:8]:
            safe_col = re.sub(r"[^A-Za-z0-9_]", "_", c["name"])
            safe_typ = re.sub(r"[^A-Za-z0-9_]", "_", c["type"] or "TEXT")
            tag = " PK" if c["is_pk"] else (" FK" if c["fk_target"] else "")
            lines.append(f"        {safe_typ} {safe_col}{tag}")
        if len(e["columns"]) > 8:
            lines.append(f"        string _more_{len(e['columns']) - 8}_cols")
        lines.append("    }")
    for fk in fks:
        s_from = re.sub(r"[^A-Za-z0-9_]", "_", fk["from_table"])
        s_to = re.sub(r"[^A-Za-z0-9_]", "_", fk["to_table"])
        lines.append(f'    {s_from} }}o--|| {s_to} : "{_md_cell(fk["from_col"], 30)}"')
    lines.extend(["```", "", "### 2.2 Entity Roles, Grain & Sparsity Taxonomy", ""])
    lines.extend([
        "| Entity | Inferred Role | PK / Grain | Coverage / Sparsity Behavior |",
        "| :--- | :--- | :--- | :--- |",
    ])
    for e in entities:
        role = overrides_entities.get(e["name"], infer_entity_role(e, incoming_counts.get(e["name"], 0)))
        pk_cols = ", ".join(f"`{c['name']}`" for c in e["columns"] if c["is_pk"]) or "composite / view"
        cov_notes = []
        for fk in e["outgoing_fks"]:
            key = (fk["from_table"], fk["from_col"], fk["to_table"])
            covered, total = coverage.get(key, (0, 0))
            if total > 0:
                pct = covered / total * 100.0
                if pct < 99.9:
                    cov_notes.append(f"**{covered:,}/{total:,}** ({pct:.1f}%) of `{fk['to_table']}`")
        cov_str = "; ".join(cov_notes) if cov_notes else "Full / self-contained coverage."
        lines.append(f"| `{e['name']}` | **{role}** | {pk_cols} | {cov_str} |")

    lines.extend(["", "### 2.3 Semantic Ontology Triples (`Subject → Predicate → Object`)", ""])
    if fks:
        for fk in fks:
            key = (fk["from_table"], fk["from_col"], fk["to_table"])
            covered, total = coverage.get(key, (0, 0))
            pct_note = f" ({covered / total * 100.0:.0f}% coverage)" if total > 0 else ""
            pred = "anchored_in_time_by" if "date" in fk["from_col"].lower() or "calendar" in fk["to_table"].lower() else "references"
            lines.append(f"- **`{fk['from_table']}`** —*{pred} (`{fk['from_col']}` → `{fk['to_col']}`){pct_note}*→ **`{fk['to_table']}`**")
    else:
        lines.append("- _No foreign keys declared; verify join keys from column names before modeling._")

    lines.extend(["", "### 2.4 Inferred Business Data Dictionary"])
    for e in entities:
        role = overrides_entities.get(e["name"], infer_entity_role(e, incoming_counts.get(e["name"], 0)))
        lines.extend([
            "",
            f"#### `{e['name']}` — {role}",
            "",
            "| Column | Inferred Semantic Type | Inferred Business Definition |",
            "| :--- | :--- | :--- |",
        ])
        for c in e["columns"]:
            sem_type, sem_desc = infer_column_semantic(c)
            override_key = f"{e['name']}.{c['name']}"
            if override_key in overrides_cols:
                sem_desc = str(overrides_cols[override_key])
            lines.append(f"| `{c['name']}` | {sem_type} | {sem_desc} |")

    # Part 3 — Generic Lo-Fi Visual Prototype
    lines.extend([
        "",
        "---",
        "",
        "## Part 3: Lo-Fi Visual Prototype (Data-Driven Wireframe)",
        "",
        "### Wireframe Blueprint (PBIP Layout Reference)",
        "",
        "```text",
    ])
    active_page = next((p for p in pbip_meta["pages"] if p["is_active"]), pbip_meta["pages"][0] if pbip_meta["pages"] else None)
    if active_page:
        lines.append(f"+------------------------------------------------------------------------------+")
        lines.append(f"| TEMPLATE PAGE: {active_page['name']} ({active_page['width']}x{active_page['height']}) — {db_path.name}")
        lines.append(f"+------------------------------------------------------------------------------+")
        for v in active_page["visuals"]:
            lines.append(f"|  [{v['type']}] x:{v['x']} y:{v['y']} w:{v['w']} h:{v['h']}")
        lines.append(f"+------------------------------------------------------------------------------+")
    else:
        lines.append("+------------------------------------------------------------------------------+")
        lines.append(f"| GENERIC LO-FI EDA PREVIEW — {db_path.name}")
        lines.append("+------------------------------------------------------------------------------+")
    lines.extend([
        "```",
        "",
        "### Visual 1 — Database Footprint KPI Strip",
        "",
        "| Tables | Views | Total Table Rows | Columns | Foreign Keys | Max Null % |",
        "| :---: | :---: | :---: | :---: | :---: | :---: |",
    ])
    max_null = max((c["null_pct"] for e in entities for c in e["columns"]), default=0.0)
    lines.append(f"| **{total_tables}** | **{total_views}** | **{total_rows:,}** | **{total_cols}** | **{len(fks)}** | **{max_null:.1f}%** |")

    lines.extend(["", "### Visual 2 — Entity Row Volume Bars", "", "```text"])
    max_rows = max((e["row_count"] for e in entities), default=1) or 1
    for e in sorted(entities, key=lambda item: item["row_count"], reverse=True):
        ratio = e["row_count"] / max_rows
        lines.append(f"  {e['name']:<28} {e['row_count']:>8,}  {_ascii_bar(ratio, 24)}  ({e['type']})")
    lines.append("```")

    if fks:
        lines.extend(["", "### Visual 3 — Foreign-Key Participation & Sparsity", "", "```text"])
        for fk in fks:
            key = (fk["from_table"], fk["from_col"], fk["to_table"])
            covered, total = coverage.get(key, (0, 0))
            ratio = (covered / total) if total else 0.0
            label = f"{fk['from_table']}.{fk['from_col']} -> {fk['to_table']}"
            lines.append(f"  {label:<44} {covered:>6,}/{total:<6,}  {_ascii_bar(ratio, 18)}  {ratio * 100:5.1f}%")
        lines.append("```")

    # Mermaid bar chart of row counts per entity (always valid xychart-beta)
    chart_entities = entities[:12]
    if chart_entities:
        x_labels = ", ".join(f'"{e["name"]}"' for e in chart_entities)
        y_vals = ", ".join(str(e["row_count"]) for e in chart_entities)
        y_max = max(int(max_rows * 1.15), 10)
        lines.extend([
            "",
            "### Visual 4 — Row Volume Distribution (`xychart-beta`)",
            "",
            "```mermaid",
            "xychart-beta",
            f'    title "Row Count by Table / View — {db_path.name}"',
            f"    x-axis [{x_labels}]",
            f'    y-axis "Rows" 0 --> {y_max}',
            f"    bar [{y_vals}]",
            "```",
        ])

    return "\n".join(lines).rstrip() + "\n"


def generate_eda(
    db_path: pathlib.Path,
    output_path: pathlib.Path,
    pbip_path: Optional[pathlib.Path] = None,
    ontology_json: Optional[pathlib.Path] = None,
) -> pathlib.Path:
    safe_out = guard_output_path(output_path)
    profile = profile_sqlite(db_path)

    if pbip_path:
        resolved_pbip = pbip_path.resolve()
        pbip_reason = "explicit --pbip override"
    else:
        resolved_pbip, pbip_reason = match_pbip_for_db(db_path)

    pbip_meta = parse_pbip_metadata(resolved_pbip)
    ontology_override = None
    if ontology_json:
        ontology_override = json.loads(ontology_json.read_text(encoding="utf-8-sig"))

    md = render_markdown(profile, resolved_pbip, pbip_reason, pbip_meta, ontology_override)
    safe_out.parent.mkdir(parents=True, exist_ok=True)
    safe_out.write_text(md, encoding="utf-8")
    return safe_out


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate a 3-part lo-fi Markdown EDA prototype from a local SQLite database (read-only)."
    )
    parser.add_argument("--list", action="store_true", help="List available SQLite databases and auto-matched PBIP projects.")
    parser.add_argument("--db", type=str, default=None, help="SQLite database path, filename, or stem.")
    parser.add_argument("--all", action="store_true", help="Generate EDA prototypes for all databases in shared/data/.")
    parser.add_argument("--pbip", type=pathlib.Path, default=None, help="Optional explicit .pbip file.")
    parser.add_argument("--ontology-json", type=pathlib.Path, default=None, help="Optional JSON overriding entity roles/column descriptions.")
    parser.add_argument("--output", "-o", type=pathlib.Path, default=None, help="Explicit output .md path (single DB mode).")
    parser.add_argument("--out-dir", type=pathlib.Path, default=DEFAULT_OUT_DIR, help="Output directory when --output is omitted.")
    args = parser.parse_args()

    if args.list:
        dbs = discover_dbs()
        print(f"Available databases in {DEFAULT_DATA_DIR}:")
        for db in dbs:
            matched, reason = match_pbip_for_db(db)
            mname = matched.name if matched else "none"
            print(f"  - {db.name} ({db.stat().st_size / 1024:.1f} KB) -> PBIP: {mname} ({reason})")
        return 0

    if args.all:
        targets = discover_dbs()
        if not targets:
            print(f"No SQLite databases found in {DEFAULT_DATA_DIR}", file=sys.stderr)
            return 1
    elif args.db:
        targets = [resolve_db_path(args.db)]
    else:
        dbs = discover_dbs()
        if not dbs:
            print(f"No SQLite databases found in {DEFAULT_DATA_DIR}", file=sys.stderr)
            return 1
        targets = [dbs[0]]

    for db in targets:
        out_path = args.output if (args.output and len(targets) == 1) else (args.out_dir / f"{db.stem}_lofi_eda.md")
        written = generate_eda(db, out_path, pbip_path=args.pbip, ontology_json=args.ontology_json)
        print(f"Generated lo-fi EDA: {written}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
