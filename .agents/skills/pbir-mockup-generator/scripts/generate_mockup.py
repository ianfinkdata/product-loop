#!/usr/bin/env python3
"""
PBIR HTML Mockup Generator for Power BI Reports
Dynamically parses Power BI Developer Mode (.pbip / .Report) PBIR folder structures
and their paired .SemanticModel (TMDL tables, relationships, measures, embedded M
partitions, DATATABLEs, INFO.VIEW metadata, and linked SQLite databases) to compile
a standalone, browser-viewable interactive HTML mockup with zero hardcoded report values.
"""

import argparse
import base64
import datetime
import html as html_lib
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import sys
import zlib


# ---------------------------------------------------------------------------
# 1. Path & Theme Resolution
# ---------------------------------------------------------------------------

def resolve_report_dir(input_path=None, search_root=".") -> Path:
    """Resolves a .pbip file, parent directory, or .Report directory to the .Report Path."""
    root = Path(search_root)
    if input_path:
        p = Path(input_path)
        if p.is_file() and p.suffix.lower() == ".pbip":
            try:
                pbip_data = json.loads(p.read_text(encoding="utf-8-sig"))
                rel_rep = pbip_data.get("artifacts", [{}])[0].get("report", {}).get("path")
                if rel_rep:
                    candidate = (p.parent / rel_rep).resolve()
                    if candidate.is_dir():
                        return candidate
            except Exception:
                pass
        if p.is_dir():
            if (p / "definition" / "pages" / "pages.json").exists():
                return p.resolve()
            for child in sorted(p.iterdir()):
                if child.is_dir() and child.name.endswith(".Report"):
                    if (child / "definition" / "pages" / "pages.json").exists():
                        return child.resolve()

    matches = []
    for r, dirs, _ in os.walk(root):
        for d in sorted(dirs):
            if d.endswith(".Report") and not d.startswith("."):
                cand = Path(r) / d
                if (cand / "definition" / "pages" / "pages.json").exists():
                    matches.append(cand.resolve())
    if not matches:
        raise FileNotFoundError("No valid *.Report directory found.")
    return matches[0]


def resolve_semantic_model_dir(report_dir: Path):
    """Follows definition.pbir datasetReference.byPath to locate the .SemanticModel directory."""
    pbir_file = report_dir / "definition.pbir"
    if pbir_file.exists():
        try:
            pbir = json.loads(pbir_file.read_text(encoding="utf-8-sig"))
            rel = pbir.get("datasetReference", {}).get("byPath", {}).get("path")
            if rel:
                cand = (report_dir / rel).resolve()
                if cand.is_dir():
                    return cand
        except Exception:
            pass
    for sib in sorted(report_dir.parent.iterdir()):
        if sib.is_dir() and sib.name.endswith(".SemanticModel"):
            return sib.resolve()
    return None


def adjust_hex_color(hex_str: str, percent: float) -> str:
    """Applies Power BI ThemeDataColor Percent tint (>0 toward white) or shade (<0 toward black)."""
    if not hex_str or not isinstance(hex_str, str):
        return "#118DFF"
    h = hex_str.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) < 6:
        return hex_str
    try:
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        p = float(percent or 0.0)
        if p > 0:
            r = round(r + (255 - r) * p)
            g = round(g + (255 - g) * p)
            b = round(b + (255 - b) * p)
        elif p < 0:
            factor = 1.0 + p
            r = round(r * factor)
            g = round(g * factor)
            b = round(b * factor)
        r = max(0, min(255, r))
        g = max(0, min(255, g))
        b = max(0, min(255, b))
        return f"#{r:02X}{g:02X}{b:02X}"
    except Exception:
        return hex_str


def extract_theme_config(report_dir: Path) -> dict:
    """Extracts merged BaseTheme + CustomTheme configuration from report.json and StaticResources."""
    theme = {
        "name": "Default",
        "baseThemeName": None,
        "customThemeName": None,
        "background": "#FFFFFF",
        "foreground": "#242424",
        "foregroundNeutralSecondary": "#616161",
        "foregroundNeutralTertiary": "#8E8C93",
        "backgroundLight": "#F0EEF8",
        "backgroundNeutral": "#EFEDFB",
        "tableAccent": "#118DFF",
        "good": "#27A481",
        "neutral": "#2464B1",
        "bad": "#E56E1D",
        "maximum": "#14482C",
        "center": "#7758C9",
        "minimum": "#AC1D2A",
        "dataColors": [
            "#118DFF", "#12239E", "#E66C37", "#6B007B", "#E044A7",
            "#744EC2", "#D9B300", "#D64550", "#197278", "#1AAB40"
        ],
    }

    base_dir = report_dir / "StaticResources" / "SharedResources" / "BaseThemes"
    if base_dir.exists():
        for bf in sorted(base_dir.glob("*.json")):
            try:
                bdata = json.loads(bf.read_text(encoding="utf-8-sig"))
                theme["baseThemeName"] = bdata.get("name", bf.stem)
                for k in ("name", "background", "foreground", "foregroundNeutralSecondary",
                          "foregroundNeutralTertiary", "backgroundLight", "backgroundNeutral",
                          "tableAccent", "good", "neutral", "bad", "maximum", "center", "minimum", "dataColors"):
                    if k in bdata and bdata[k]:
                        theme[k] = bdata[k]
            except Exception:
                pass

    reg_dir = report_dir / "StaticResources" / "RegisteredResources"
    preferred_custom = None
    report_json_path = report_dir / "definition" / "report.json"
    if report_json_path.exists():
        try:
            rj = json.loads(report_json_path.read_text(encoding="utf-8-sig"))
            preferred_custom = rj.get("themeCollection", {}).get("customTheme", {}).get("name")
        except Exception:
            pass

    if reg_dir.exists():
        for cf in sorted(reg_dir.glob("*.json")):
            if preferred_custom and cf.name != preferred_custom:
                continue
            try:
                cdata = json.loads(cf.read_text(encoding="utf-8-sig"))
                theme["customThemeName"] = cdata.get("name", cf.stem)
                for k in ("name", "background", "foreground", "foregroundNeutralSecondary",
                          "foregroundNeutralTertiary", "backgroundLight", "backgroundNeutral",
                          "tableAccent", "good", "neutral", "bad", "maximum", "center", "minimum", "dataColors"):
                    if k in cdata and cdata[k]:
                        theme[k] = cdata[k]
            except Exception:
                pass

    return theme


def resolve_pbi_color_expr(color_obj: dict, theme: dict):
    """Resolves a PBIR solid.color or expr dictionary (Literal or ThemeDataColor) to a hex color string."""
    if not isinstance(color_obj, dict):
        return None
    expr = color_obj
    if "solid" in expr:
        expr = expr["solid"].get("color", {})
    if "color" in expr and isinstance(expr["color"], dict):
        expr = expr["color"]
    if "expr" in expr:
        expr = expr["expr"]
    if "Literal" in expr:
        val = expr["Literal"].get("Value", "")
        if isinstance(val, str):
            return val.strip("'\"")
    if "ThemeDataColor" in expr:
        tdc = expr["ThemeDataColor"]
        cid = int(tdc.get("ColorId", 0))
        pct = float(tdc.get("Percent", 0.0))
        if cid == 0:
            base = theme.get("background", "#FFFFFF")
        elif cid == 1:
            base = theme.get("foreground", "#111111")
        else:
            dcols = theme.get("dataColors", [])
            idx = cid - 2
            base = dcols[idx % len(dcols)] if dcols else "#118DFF"
        return adjust_hex_color(base, pct)
    return None


# ---------------------------------------------------------------------------
# 2. Semantic Model (TMDL + SQLite + Embedded M / DAX) Parser
# ---------------------------------------------------------------------------

def unquote_tmdl_name(raw_name: str) -> str:
    s = raw_name.strip()
    if (s.startswith("'") and s.endswith("'")) or (s.startswith('"') and s.endswith('"')):
        return s[1:-1]
    return s


def parse_single_tmdl_table(tf: Path, model: dict):
    """Parses a single table .tmdl file for columns, measures, descriptions, and partitions."""
    lines = tf.read_text(encoding="utf-8-sig").splitlines()
    table_name = tf.stem
    table_desc = []
    pending_desc = []

    columns = {}
    measures = {}
    partition_lines = []
    in_partition = False
    current_obj_type = None
    current_obj_name = None
    in_fenced_block = False

    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        indent = len(line) - len(line.lstrip("\t "))

        if stripped.startswith("///"):
            pending_desc.append(stripped[3:].strip())
            i += 1
            continue

        # Top-level table declaration
        if indent == 0 and stripped.startswith("table "):
            table_name = unquote_tmdl_name(stripped[len("table "):])
            table_desc = pending_desc[:]
            pending_desc = []
            i += 1
            continue

        # Inside table (indent == 1 tab)
        if not in_fenced_block and line.startswith("\t") and not line.startswith("\t\t"):
            in_partition = False
            if stripped.startswith("column "):
                current_obj_type = "column"
                rest = stripped[len("column "):]
                if "=" in rest:
                    cname_raw, cexpr_raw = rest.split("=", 1)
                    cname = unquote_tmdl_name(cname_raw)
                    cexpr_lines = [cexpr_raw.strip()]
                    i += 1
                    while i < len(lines):
                        nl = lines[i]
                        ns = nl.strip()
                        if nl.startswith("\t\t") and not re.match(
                            r"^(dataType|formatString|lineageTag|summarizeBy|sourceColumn|sortByColumn|isHidden|isKey|isNameInferred|changedProperty|annotation|extendedProperty)\b",
                            ns,
                        ):
                            cexpr_lines.append(ns)
                            i += 1
                        else:
                            break
                    columns[cname] = {
                        "name": cname,
                        "description": " ".join(pending_desc),
                        "expression": "\n".join(cexpr_lines).strip(),
                        "dataType": "string",
                        "formatString": None,
                        "sortByColumn": None,
                        "groupingDesignState": None,
                        "lineageTag": None,
                    }
                    current_obj_name = cname
                    pending_desc = []
                    continue
                else:
                    cname = unquote_tmdl_name(rest)
                    columns[cname] = {
                        "name": cname,
                        "description": " ".join(pending_desc),
                        "expression": None,
                        "dataType": "string",
                        "formatString": None,
                        "sortByColumn": None,
                        "groupingDesignState": None,
                        "lineageTag": None,
                    }
                    current_obj_name = cname
                    pending_desc = []
                    i += 1
                    continue

            elif stripped.startswith("measure "):
                current_obj_type = "measure"
                rest = stripped[len("measure "):]
                if "=" in rest:
                    mname_raw, mexpr_raw = rest.split("=", 1)
                    mname = unquote_tmdl_name(mname_raw)
                    mexpr_start = mexpr_raw.strip()
                    mexpr_lines = []
                    if mexpr_start.startswith("```"):
                        in_fenced_block = True
                        after_fence = mexpr_start[3:].strip()
                        if after_fence:
                            mexpr_lines.append(after_fence)
                        i += 1
                        while i < len(lines):
                            fl = lines[i].strip()
                            if fl.endswith("```"):
                                before_fence = fl[:-3].strip()
                                if before_fence:
                                    mexpr_lines.append(before_fence)
                                in_fenced_block = False
                                i += 1
                                break
                            mexpr_lines.append(lines[i].strip())
                            i += 1
                    else:
                        if mexpr_start:
                            mexpr_lines.append(mexpr_start)
                        i += 1
                        while i < len(lines):
                            nl = lines[i]
                            ns = nl.strip()
                            if nl.startswith("\t\t") and not re.match(
                                r"^(formatString|lineageTag|displayFolder|annotation|changedProperty)\b",
                                ns,
                            ):
                                mexpr_lines.append(ns)
                                i += 1
                            else:
                                break
                    mobj = {
                        "name": mname,
                        "table": table_name,
                        "description": " ".join(pending_desc),
                        "expression": "\n".join(mexpr_lines).strip(),
                        "formatString": None,
                        "lineageTag": None,
                    }
                    measures[mname] = mobj
                    model["measures"][mname.lower()] = mobj
                    current_obj_name = mname
                    pending_desc = []
                    continue

            elif stripped.startswith("partition "):
                current_obj_type = "partition"
                in_partition = True
                pending_desc = []
                i += 1
                continue
            else:
                pending_desc = []

        # Properties inside column / measure / partition
        if in_partition:
            partition_lines.append(line)
        elif current_obj_type == "column" and current_obj_name in columns:
            cobj = columns[current_obj_name]
            if stripped.startswith("dataType:"):
                cobj["dataType"] = stripped.split(":", 1)[1].strip()
            elif stripped.startswith("formatString:"):
                cobj["formatString"] = stripped.split(":", 1)[1].strip()
            elif stripped.startswith("sortByColumn:"):
                cobj["sortByColumn"] = unquote_tmdl_name(stripped.split(":", 1)[1].strip())
            elif stripped.startswith("lineageTag:"):
                cobj["lineageTag"] = stripped.split(":", 1)[1].strip()
            elif stripped.startswith("annotation GroupingDesignState ="):
                raw_json = stripped.split("=", 1)[1].strip()
                try:
                    cobj["groupingDesignState"] = json.loads(raw_json)
                except Exception:
                    pass
        elif current_obj_type == "measure" and current_obj_name in measures:
            mobj = measures[current_obj_name]
            if stripped.startswith("formatString:"):
                mobj["formatString"] = stripped.split(":", 1)[1].strip()
            elif stripped.startswith("lineageTag:"):
                mobj["lineageTag"] = stripped.split(":", 1)[1].strip()

        i += 1

    model["tables_meta"][table_name] = {
        "name": table_name,
        "description": " ".join(table_desc),
        "columns": columns,
        "measures": measures,
        "partition_source": "\n".join(partition_lines),
    }


def finalize_model_tables(model: dict):
    """Populates table data from embedded M partitions, DATATABLEs, M date steps, GroupingDesignState, and INFO.VIEW."""
    for tname, tmeta in model["tables_meta"].items():
        psrc = tmeta.get("partition_source", "")

        # Case 1: Embedded Base64 Deflate M table (Binary.FromText(..., BinaryEncoding.Base64))
        b64_m = re.search(r'Binary\.FromText\("([^"]+)",\s*BinaryEncoding\.Base64\)', psrc)
        if b64_m and tname not in model["data"]:
            try:
                raw_bytes = zlib.decompress(base64.b64decode(b64_m.group(1)), -zlib.MAX_WBITS)
                rows_list = json.loads(raw_bytes.decode("utf-8"))
                col_defs = re.search(r"type table \[([^\]]+)\]", psrc)
                col_names = []
                if col_defs:
                    for part in col_defs.group(1).split(","):
                        cname = part.split("=")[0].strip()
                        col_names.append(unquote_tmdl_name(cname.lstrip("#")))
                else:
                    col_names = list(tmeta["columns"].keys())

                # Check for Table.RenameColumns
                for old_c, new_c in re.findall(r'\{\s*"([^"]+)"\s*,\s*"([^"]+)"\s*\}', psrc):
                    col_names = [new_c if c == old_c else c for c in col_names]

                records = []
                for r in rows_list:
                    rec = {}
                    for idx, c in enumerate(col_names):
                        val = r[idx] if idx < len(r) else None
                        if val == "":
                            val = None
                        cmeta = tmeta["columns"].get(c, {})
                        dtype = cmeta.get("dataType", "string")
                        if val is not None and dtype in ("int64", "double", "decimal"):
                            try:
                                val = int(val) if dtype == "int64" else float(val)
                            except Exception:
                                pass
                        rec[c] = val
                    records.append(rec)
                model["data"][tname] = records
            except Exception as e:
                print(f"Warning: Failed decoding M table {tname}: {e}", file=sys.stderr)

        # Case 2: DAX DATATABLE(...) partition
        if "DATATABLE(" in psrc and tname not in model["data"]:
            try:
                dt_body = psrc.split("DATATABLE(", 1)[1]
                hdr_part, rows_part = dt_body.split("{", 1)
                cnames = re.findall(r'"([^"]+)"', hdr_part)
                row_tuples = re.findall(r"\{([^{}]+)\}", rows_part)
                records = []
                for rt in row_tuples:
                    vals = [v.strip().strip('"') for v in rt.split(",")]
                    rec = {cnames[idx]: (vals[idx] if idx < len(vals) else None) for idx in range(len(cnames))}
                    records.append(rec)
                model["data"][tname] = records
            except Exception as e:
                print(f"Warning: Failed parsing DATATABLE {tname}: {e}", file=sys.stderr)

        # Case 3: Apply M Table.AddColumn date functions (Start of Week, Start of Month, Start of Quarter)
        if tname in model["data"] and "Table.AddColumn" in psrc:
            for row in model["data"][tname]:
                d_str = row.get("date")
                if d_str and isinstance(d_str, str):
                    try:
                        dt = datetime.date.fromisoformat(d_str[:10])
                        if "Date.StartOfWeek" in psrc:
                            sow = dt - datetime.timedelta(days=dt.weekday())
                            row["Start of Week"] = sow.isoformat()
                        if "Date.StartOfMonth" in psrc:
                            som = dt.replace(day=1)
                            row["Start of Month"] = som.isoformat()
                        if "Date.StartOfQuarter" in psrc:
                            q_month = ((dt.month - 1) // 3) * 3 + 1
                            soq = dt.replace(month=q_month, day=1)
                            row["Start of Quarter"] = soq.isoformat()
                    except Exception:
                        pass

        # Case 4: Apply M Table.TransformColumns multiplications (e.g. split_pct * 0.01)
        if tname in model["data"] and "Table.TransformColumns" in psrc:
            for col_m, factor_m in re.findall(r'\{\s*"([^"]+)"\s*,\s*each\s+_\s*\*\s*([0-9.]+)', psrc):
                factor = float(factor_m)
                for row in model["data"][tname]:
                    if row.get(col_m) is not None:
                        try:
                            row[col_m] = float(row[col_m]) * factor
                        except Exception:
                            pass

        # Case 5: Evaluate GroupingDesignState columns on existing table rows
        if tname in model["data"]:
            for cname, cmeta in tmeta["columns"].items():
                gstate = cmeta.get("groupingDesignState")
                if gstate:
                    grouped_cols = [
                        gc.get("Column", {}).get("Property")
                        for gc in gstate.get("GroupedColumns", [])
                    ]
                    src_col = grouped_cols[0] if grouped_cols else None
                    if src_col:
                        mapping = {}
                        default_group = "Other"
                        for gitem in gstate.get("GroupItems", []):
                            if gitem.get("BlankDefaultPlaceholder"):
                                continue
                            dname = gitem.get("DisplayName", "")
                            expr = gitem.get("Expression", {})
                            if "In" in expr:
                                for vg in expr["In"].get("Values", []):
                                    for lit_item in vg:
                                        v = lit_item.get("Literal", {}).get("Value", "")
                                        v = v.strip("'\"")
                                        mapping[v] = dname
                            else:
                                default_group = dname
                        for row in model["data"][tname]:
                            raw_v = row.get(src_col)
                            if raw_v is None or raw_v == "":
                                row[cname] = "(Blank)"
                            else:
                                row[cname] = mapping.get(str(raw_v), default_group)

    # Case 6: Populate INFO.VIEW metadata tables (e.g., __metadata)
    for tname, tmeta in model["tables_meta"].items():
        psrc = tmeta.get("partition_source", "")
        if "INFO.VIEW.COLUMNS()" in psrc or "INFO.VIEW.MEASURES()" in psrc:
            meta_rows = []
            idx_id = 1
            for src_tname, src_tmeta in model["tables_meta"].items():
                if src_tname == tname:
                    continue
                for mname, mobj in src_tmeta["measures"].items():
                    meta_rows.append({
                        "ID": idx_id,
                        "Name": mname,
                        "Description": mobj.get("description") or "",
                        "Expression": mobj.get("expression") or "",
                        "DisplayFolder": "",
                        "DataCategory": "",
                        "DataType": "Variant",
                        "FormatString": mobj.get("formatString") or "",
                        "Table": src_tname,
                        "LineageTag": mobj.get("lineageTag") or "",
                    })
                    idx_id += 1
                for cname, cobj in src_tmeta["columns"].items():
                    meta_rows.append({
                        "ID": idx_id,
                        "Name": cname,
                        "Description": cobj.get("description") or "",
                        "Expression": cobj.get("expression") or "",
                        "DisplayFolder": "",
                        "DataCategory": "",
                        "DataType": cobj.get("dataType") or "string",
                        "FormatString": cobj.get("formatString") or "",
                        "Table": src_tname,
                        "LineageTag": cobj.get("lineageTag") or "",
                    })
                    idx_id += 1
            model["data"][tname] = meta_rows


def parse_tmdl_model(model_dir: Path, search_root: Path) -> dict:
    """Parses relationships, expressions, tables, columns, measures, and loads data rows."""
    model = {
        "tables_meta": {},
        "measures": {},
        "relationships": [],
        "data": {},
    }
    if not model_dir or not model_dir.exists():
        return model

    def_dir = model_dir / "definition"
    if not def_dir.exists():
        return model

    sqlite_db_path = None
    expr_file = def_dir / "expressions.tmdl"
    if expr_file.exists():
        etext = expr_file.read_text(encoding="utf-8-sig")
        db_matches = re.findall(r'["\']([^"\']+\.db)["\']', etext, flags=re.IGNORECASE)
        for dbm in db_matches:
            normalized = dbm.replace("\\", "/")
            basename = Path(normalized).name
            candidates = [
                Path(normalized),
                model_dir / basename,
                model_dir.parent / basename,
                search_root / basename,
            ]
            for c in candidates:
                if c.exists() and c.is_file():
                    sqlite_db_path = c.resolve()
                    break
            if sqlite_db_path:
                break

    if not sqlite_db_path:
        for dbf in sorted(search_root.glob("*.db")):
            sqlite_db_path = dbf.resolve()
            break

    if sqlite_db_path and sqlite_db_path.exists():
        try:
            db_uri = f"file:{Path(sqlite_db_path).resolve().as_posix()}?mode=ro"
            conn = sqlite3.connect(db_uri, uri=True)
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
            for (tname,) in cur.fetchall():
                quoted = '"' + str(tname).replace('"', '""') + '"'
                cur.execute(f"SELECT * FROM {quoted}")
                model["data"][tname] = [dict(r) for r in cur.fetchall()]
            conn.close()
        except Exception as e:
            print(f"Warning: Failed reading SQLite DB {sqlite_db_path}: {e}", file=sys.stderr)

    rel_file = def_dir / "relationships.tmdl"
    if rel_file.exists():
        rtext = rel_file.read_text(encoding="utf-8-sig")
        blocks = re.split(r"(?m)^relationship\s+", rtext)
        for blk in blocks[1:]:
            from_m = re.search(r"(?m)^\s*fromColumn:\s*(.+)$", blk)
            to_m = re.search(r"(?m)^\s*toColumn:\s*(.+)$", blk)
            inact_m = re.search(r"(?m)^\s*isActive:\s*false", blk, flags=re.IGNORECASE)
            if from_m and to_m:
                ft, fc = [unquote_tmdl_name(x) for x in from_m.group(1).strip().split(".", 1)]
                tt, tc = [unquote_tmdl_name(x) for x in to_m.group(1).strip().split(".", 1)]
                model["relationships"].append({
                    "from_table": ft,
                    "from_col": fc,
                    "to_table": tt,
                    "to_col": tc,
                    "is_active": not bool(inact_m),
                })

    tables_dir = def_dir / "tables"
    if tables_dir.exists():
        for tf in sorted(tables_dir.glob("*.tmdl")):
            parse_single_tmdl_table(tf, model)

    finalize_model_tables(model)
    return model


# ---------------------------------------------------------------------------
# 3. Generic DAX & PBIR Query Evaluator
# ---------------------------------------------------------------------------

def clean_pbi_literal(val):
    """Normalizes a PBIR Literal Value string (e.g., "'Q1'", "datetime'2026-10-01T00:00:00'", "1D")."""
    if not isinstance(val, str):
        return val
    s = val.strip()
    if s.startswith("datetime'") and s.endswith("'"):
        return s[len("datetime'"):-1][:10]
    if (s.startswith("'") and s.endswith("'")) or (s.startswith('"') and s.endswith('"')):
        return s[1:-1]
    if re.match(r"^-?\d+(\.\d+)?[DL]$", s):
        num_s = s[:-1]
        return int(num_s) if "." not in num_s else float(num_s)
    return s


def parse_pbir_filter_list(filters_list: list) -> tuple:
    """
    Parses a PBIR filterConfig.filters list into:
    - col_in_filters: list of (entity, prop, set_of_values)
    - row_predicates: list of (entity, callable(row) -> bool, description_str)
    - filter_badges: list of human-readable filter summary strings
    """
    col_in_filters = []
    row_predicates = []
    filter_badges = []

    if not isinstance(filters_list, list):
        return col_in_filters, row_predicates, filter_badges

    for f_entry in filters_list:
        f_obj = f_entry.get("filter")
        if not isinstance(f_obj, dict):
            continue
        from_map = {
            fr.get("Name"): fr.get("Entity")
            for fr in f_obj.get("From", [])
            if isinstance(fr, dict)
        }
        for w in f_obj.get("Where", []):
            cond = w.get("Condition", {})
            # 1. In condition
            if "In" in cond:
                in_c = cond["In"]
                exprs = in_c.get("Expressions", [])
                if exprs:
                    col_node = exprs[0].get("Column") or exprs[0].get("GroupRef") or {}
                    src_alias = col_node.get("Expression", {}).get("SourceRef", {}).get("Source")
                    entity = (
                        from_map.get(src_alias)
                        or col_node.get("Expression", {}).get("SourceRef", {}).get("Entity")
                    )
                    prop = col_node.get("Property")
                    vals = set()
                    for vg in in_c.get("Values", []):
                        for item in vg:
                            lit = item.get("Literal", {}).get("Value")
                            if lit is not None:
                                vals.add(str(clean_pbi_literal(lit)))
                    if entity and prop and vals:
                        col_in_filters.append((entity, prop, vals))
                        filter_badges.append(f"{prop} = {', '.join(sorted(vals))}")

            # 2. Not.Expression.Contains condition
            elif "Not" in cond:
                inner = cond["Not"].get("Expression", {})
                if "Contains" in inner:
                    cont = inner["Contains"]
                    col_node = cont.get("Left", {}).get("Column", {})
                    src_alias = col_node.get("Expression", {}).get("SourceRef", {}).get("Source")
                    entity = from_map.get(src_alias) or col_node.get("Expression", {}).get("SourceRef", {}).get("Entity")
                    prop = col_node.get("Property")
                    substr = str(clean_pbi_literal(cont.get("Right", {}).get("Literal", {}).get("Value", "")))
                    if entity and prop and substr:
                        row_predicates.append((
                            entity,
                            lambda r, p=prop, s=substr: s not in str(r.get(p) or ""),
                            f"{prop} not contains '{substr}'",
                        ))

            # 3. And comparison condition (e.g., date range)
            elif "And" in cond:
                left_cmp = cond["And"].get("Left", {}).get("Comparison", {})
                right_cmp = cond["And"].get("Right", {}).get("Comparison", {})
                for cmp_node in (left_cmp, right_cmp):
                    if not cmp_node:
                        continue
                    kind = cmp_node.get("ComparisonKind")
                    col_node = cmp_node.get("Left", {}).get("Column", {})
                    src_alias = col_node.get("Expression", {}).get("SourceRef", {}).get("Source")
                    entity = from_map.get(src_alias) or col_node.get("Expression", {}).get("SourceRef", {}).get("Entity")
                    prop = col_node.get("Property")
                    r_node = cmp_node.get("Right", {})
                    if "DateSpan" in r_node:
                        lit = r_node["DateSpan"].get("Expression", {}).get("Literal", {}).get("Value")
                    else:
                        lit = r_node.get("Literal", {}).get("Value")
                    bound = str(clean_pbi_literal(lit)) if lit is not None else None
                    if entity and prop and bound is not None:
                        if kind == 2:  # >=
                            row_predicates.append((entity, lambda r, p=prop, b=bound: str(r.get(p) or "")[:10] >= b, f"{prop} >= {bound}"))
                        elif kind == 1:  # >
                            row_predicates.append((entity, lambda r, p=prop, b=bound: str(r.get(p) or "")[:10] > b, f"{prop} > {bound}"))
                        elif kind == 3:  # <
                            row_predicates.append((entity, lambda r, p=prop, b=bound: str(r.get(p) or "")[:10] < b, f"{prop} < {bound}"))
                        elif kind == 4:  # <=
                            row_predicates.append((entity, lambda r, p=prop, b=bound: str(r.get(p) or "")[:10] <= b, f"{prop} <= {bound}"))

    return col_in_filters, row_predicates, filter_badges


class SemanticModelEvaluator:
    """Evaluates DAX measures and PBIR visual queries against parsed TMDL + SQLite/M tables."""

    def __init__(self, model: dict, theme: dict):
        self.model = model
        self.theme = theme
        self.data = model.get("data", {})
        self.tables_meta = model.get("tables_meta", {})
        self.measures = model.get("measures", {})
        self.relationships = model.get("relationships", [])

        # Determine reference "today" date for CY / YTD calculations
        cal_rows = self.data.get("dim_calendar", [])
        today_iso = datetime.date.today().isoformat()
        if cal_rows:
            dates = sorted(str(r.get("date"))[:10] for r in cal_rows if r.get("date"))
            if dates and (today_iso < dates[0] or today_iso > dates[-1]):
                today_iso = dates[-1]
        self.today_iso = today_iso
        self.today_year = int(today_iso[:4])

    def make_context(self, col_filters=None, predicates=None, bidir_pairs=None, active_rel_override=None):
        return {
            "col_filters": {t: {c: set(vs) for c, vs in cols.items()} for t, cols in (col_filters or {}).items()},
            "predicates": {t: list(ps) for t, ps in (predicates or {}).items()},
            "bidir_pairs": set(bidir_pairs or set()),
            "active_rel_override": active_rel_override,  # (from_t, from_c, to_t, to_c)
        }

    def clone_context(self, ctx: dict) -> dict:
        return self.make_context(
            ctx.get("col_filters"),
            ctx.get("predicates"),
            ctx.get("bidir_pairs"),
            ctx.get("active_rel_override"),
        )

    def add_col_filter(self, ctx: dict, table: str, col: str, allowed_values):
        val_set = {str(v) for v in allowed_values}
        t_dict = ctx["col_filters"].setdefault(table, {})
        if col in t_dict:
            t_dict[col] = t_dict[col].intersection(val_set)
        else:
            t_dict[col] = val_set

    def add_predicate(self, ctx: dict, table: str, fn):
        ctx["predicates"].setdefault(table, []).append(fn)

    def get_direct_filtered_rows(self, table: str, ctx: dict) -> list:
        rows = self.data.get(table, [])
        c_filters = ctx["col_filters"].get(table, {})
        preds = ctx["predicates"].get(table, [])
        if not c_filters and not preds:
            return rows
        out = []
        for r in rows:
            ok = True
            for c, allowed in c_filters.items():
                if str(r.get(c)) not in allowed:
                    ok = False
                    break
            if ok and preds:
                for pfn in preds:
                    if not pfn(r):
                        ok = False
                        break
            if ok:
                out.append(r)
        return out

    def is_table_constrained(self, table: str, ctx: dict) -> bool:
        return bool(ctx["col_filters"].get(table)) or bool(ctx["predicates"].get(table))

    def get_filtered_rows(self, target_table: str, ctx: dict) -> list:
        """Resolves rows of target_table after propagating filters across active star-schema relationships."""
        eff_ctx = self.clone_context(ctx)

        # Build active relationship edges: (source_filter_table, source_col, target_filtered_table, target_col)
        edges = []
        override = eff_ctx.get("active_rel_override")
        for rel in self.relationships:
            ft, fc, tt, tc = rel["from_table"], rel["from_col"], rel["to_table"], rel["to_col"]
            is_act = rel["is_active"]
            if override:
                if (ft, fc, tt, tc) == override:
                    is_act = True
                elif ft == override[0] and tt == override[2]:
                    is_act = False
            if not is_act:
                continue
            # Standard 1 -> Many filter propagation (to_table filters from_table)
            edges.append((tt, tc, ft, fc))
            # Bidirectional propagation if enabled via CROSSFILTER(..., Both)
            if (ft, tt) in eff_ctx["bidir_pairs"] or (tt, ft) in eff_ctx["bidir_pairs"]:
                edges.append((ft, fc, tt, tc))

        # Iterative propagation (up to 3 hops across star schema)
        for _ in range(3):
            changed = False
            for src_t, src_c, dst_t, dst_c in edges:
                if self.is_table_constrained(src_t, eff_ctx):
                    src_rows = self.get_direct_filtered_rows(src_t, eff_ctx)
                    allowed_keys = {str(r.get(src_c)) for r in src_rows if r.get(src_c) is not None}
                    prev = eff_ctx["col_filters"].get(dst_t, {}).get(dst_c)
                    if prev is None or not prev.issubset(allowed_keys):
                        self.add_col_filter(eff_ctx, dst_t, dst_c, allowed_keys)
                        changed = True
            if not changed:
                break

        return self.get_direct_filtered_rows(target_table, eff_ctx)

    def selected_value(self, table: str, col: str, ctx: dict):
        rows = self.get_filtered_rows(table, ctx)
        vals = {r.get(col) for r in rows if r.get(col) is not None}
        if len(vals) == 1:
            return next(iter(vals))
        return None

    def eval_measure(self, measure_name: str, ctx: dict):
        """Evaluates a named DAX measure or inline DAX expression under the given filter context."""
        if not measure_name:
            return None
        mobj = self.measures.get(measure_name.lower())
        if mobj:
            expr = mobj["expression"].strip()
        else:
            expr = measure_name.strip()
        return self.eval_dax_expr(expr, ctx)

    def _split_top_level_args(self, arg_str: str) -> list:
        args = []
        depth = 0
        in_str = False
        quote_ch = None
        curr = []
        for ch in arg_str:
            if in_str:
                curr.append(ch)
                if ch == quote_ch:
                    in_str = False
            else:
                if ch in ('"', "'"):
                    in_str = True
                    quote_ch = ch
                    curr.append(ch)
                elif ch in ("(", "{"):
                    depth += 1
                    curr.append(ch)
                elif ch in (")", "}"):
                    depth = max(0, depth - 1)
                    curr.append(ch)
                elif ch == "," and depth == 0:
                    args.append("".join(curr).strip())
                    curr = []
                else:
                    curr.append(ch)
        if curr:
            args.append("".join(curr).strip())
        return args

    def eval_dax_expr(self, expr: str, ctx: dict):
        """Evaluates common DAX patterns (SUM, AVERAGE, COUNTROWS, DISTINCTCOUNT, CALCULATE, DIVIDE, SWITCH, etc.)."""
        s = expr.strip()
        if not s:
            return None

        # 1. String literal
        if s.startswith('"') and s.endswith('"') and s.count('"') == 2:
            return s[1:-1]

        # 2. Numeric literal
        if re.match(r"^-?\d+(\.\d+)?$", s):
            return int(s) if "." not in s else float(s)

        # 3. Direct Measure Reference [MeasureName]
        if s.startswith("[") and s.endswith("]") and "[" not in s[1:-1]:
            return self.eval_measure(s[1:-1], ctx)

        # 4. VAR ... RETURN SWITCH(TRUE(), som = SELECTEDVALUE(...), 1)
        if s.upper().startswith("VAR "):
            m_var = re.search(
                r"VAR\s+\w+\s*=\s*SELECTEDVALUE\(\s*'?([^'\[\)]+)'?\[([^\]]+)\]\s*\)\s*RETURN\s+SWITCH\(\s*TRUE\(\)\s*,\s*\w+\s*=\s*SELECTEDVALUE\(\s*'?([^'\[\)]+)'?\[([^\]]+)\]\s*\)\s*,\s*(\d+)\s*\)",
                s,
                flags=re.IGNORECASE | re.DOTALL,
            )
            if m_var:
                t1, c1, t2, c2, ret_v = m_var.groups()
                v1 = self.selected_value(t1.strip(), c1.strip(), ctx)
                v2 = self.selected_value(t2.strip(), c2.strip(), ctx)
                if v1 is not None and v2 is not None and str(v1)[:10] == str(v2)[:10]:
                    return int(ret_v)
                return None

            # VAR won_val = ... VAR resolved_val = ... RETURN DIVIDE(won_val, resolved_val, 0)
            var_defs = {}
            parts = re.split(r"(?i)\bRETURN\b", s, maxsplit=1)
            if len(parts) == 2:
                var_block, ret_expr = parts[0], parts[1].strip()
                for vm in re.finditer(r"(?i)\bVAR\s+(\w+)\s*=\s*(.+?)(?=\bVAR\s+\w+\s*=|$)", var_block, flags=re.DOTALL):
                    vname, vexp = vm.group(1), vm.group(2).strip()
                    var_defs[vname] = self.eval_dax_expr(vexp, ctx)
                for vname, vval in var_defs.items():
                    ret_expr = re.sub(rf"\b{re.escape(vname)}\b", str(vval or 0), ret_expr)
                return self.eval_dax_expr(ret_expr, ctx)

        # 5. DAY(SELECTEDVALUE(Table[Col]))
        m_day = re.match(r"^DAY\(\s*SELECTEDVALUE\(\s*'?([^'\[\)]+)'?\[([^\]]+)\]\s*\)\s*\)$", s, flags=re.IGNORECASE)
        if m_day:
            t, c = m_day.group(1).strip(), m_day.group(2).strip()
            val = self.selected_value(t, c, ctx)
            if val:
                try:
                    return datetime.date.fromisoformat(str(val)[:10]).day
                except Exception:
                    pass
            return None

        # 6. FORMAT(MAX(Table[Col]), "mmm 'yy")
        m_fmt = re.match(r'^FORMAT\(\s*MAX\(\s*\'?([^\'\[\)]+)\'?\[([^\]]+)\]\s*\)\s*,\s*"([^"]+)"\s*\)$', s, flags=re.IGNORECASE)
        if m_fmt:
            t, c, fmt_pat = m_fmt.group(1).strip(), m_fmt.group(2).strip(), m_fmt.group(3)
            rows = self.get_filtered_rows(t, ctx)
            vals = [str(r.get(c)) for r in rows if r.get(c) is not None]
            if not vals:
                return ""
            max_v = max(vals)
            try:
                dt = datetime.date.fromisoformat(max_v[:10])
                if "mmm" in fmt_pat.lower() and "yy" in fmt_pat.lower():
                    return dt.strftime("%b '%y")
                return dt.isoformat()
            except Exception:
                return max_v

        # 7. SWITCH(TRUE(), cond1, val1, cond2, val2, ..., default)
        if re.match(r"^SWITCH\s*\(", s, flags=re.IGNORECASE):
            inner = s[s.find("(") + 1 : s.rfind(")")]
            args = self._split_top_level_args(inner)
            if args and args[0].upper().startswith("TRUE"):
                idx = 1
                while idx + 1 < len(args):
                    cond_s = args[idx]
                    res_s = args[idx + 1]
                    cm = re.match(
                        r'^SELECTEDVALUE\(\s*\'?([^\'\[\)]+)\'?\[([^\]]+)\]\s*\)\s*=\s*"([^"]+)"$',
                        cond_s.strip(),
                        flags=re.IGNORECASE,
                    )
                    if cm:
                        t, c, target_v = cm.group(1).strip(), cm.group(2).strip(), cm.group(3)
                        sv = self.selected_value(t, c, ctx)
                        if sv is not None and str(sv) == target_v:
                            return self.eval_dax_expr(res_s, ctx)
                    idx += 2
                if idx < len(args):
                    def_s = args[idx].strip()
                    if def_s.upper() == "BLANK()":
                        return None
                    return self.eval_dax_expr(def_s, ctx)
            return None

        # 8. DIVIDE(a, b, alt)
        if re.match(r"^DIVIDE\s*\(", s, flags=re.IGNORECASE):
            inner = s[s.find("(") + 1 : s.rfind(")")]
            args = self._split_top_level_args(inner)
            if len(args) >= 2:
                num = self.eval_dax_expr(args[0], ctx)
                den = self.eval_dax_expr(args[1], ctx)
                alt = self.eval_dax_expr(args[2], ctx) if len(args) >= 3 else 0.0
                if num is None or den is None or float(den) == 0.0:
                    return alt
                return float(num) / float(den)

        # 9. CALCULATE(expr, filter1, filter2, ...)
        if re.match(r"^CALCULATE\s*\(", s, flags=re.IGNORECASE):
            inner = s[s.find("(") + 1 : s.rfind(")")]
            args = self._split_top_level_args(inner)
            if not args:
                return None
            base_expr = args[0]
            calc_ctx = self.clone_context(ctx)

            for mod in args[1:]:
                mod_s = mod.strip()
                # a) ALL(Table[Col]) or ALL(Table)
                m_all = re.match(r"^ALL\(\s*'?([^'\[\)]+)'?(?:\[([^\]]+)\])?\s*\)$", mod_s, flags=re.IGNORECASE)
                if m_all:
                    t_all, c_all = m_all.group(1).strip(), m_all.group(2)
                    if c_all:
                        calc_ctx["col_filters"].get(t_all, {}).pop(c_all.strip(), None)
                    else:
                        calc_ctx["col_filters"].pop(t_all, None)
                        calc_ctx["predicates"].pop(t_all, None)
                    continue

                # b) SAMEPERIODLASTYEAR(Table[date])
                m_sply = re.match(r"^SAMEPERIODLASTYEAR\(\s*'?([^'\[\)]+)'?\[([^\]]+)\]\s*\)$", mod_s, flags=re.IGNORECASE)
                if m_sply:
                    t_cal, c_date = m_sply.group(1).strip(), m_sply.group(2).strip()
                    current_cal_rows = self.get_filtered_rows(t_cal, calc_ctx)
                    shifted_dates = set()
                    for r in current_cal_rows:
                        dv = r.get(c_date)
                        if dv:
                            try:
                                dt = datetime.date.fromisoformat(str(dv)[:10])
                                try:
                                    dt_prev = dt.replace(year=dt.year - 1)
                                except ValueError:
                                    dt_prev = dt.replace(year=dt.year - 1, day=28)
                                shifted_dates.add(dt_prev.isoformat())
                            except Exception:
                                pass
                    calc_ctx["col_filters"][t_cal] = {c_date: shifted_dates}
                    calc_ctx["predicates"].pop(t_cal, None)
                    continue

                # c) FILTER(dim_calendar, dim_calendar[year] = YEAR(TODAY()) && dim_calendar[date] <= TODAY())
                if re.match(r"^FILTER\(\s*dim_calendar", mod_s, flags=re.IGNORECASE | re.DOTALL) and "TODAY()" in mod_s.upper():
                    ty = self.today_year
                    t_iso = self.today_iso
                    self.add_predicate(
                        calc_ctx,
                        "dim_calendar",
                        lambda r, y=ty, d=t_iso: int(r.get("year") or 0) == y and str(r.get("date") or "")[:10] <= d,
                    )
                    continue

                # d) CROSSFILTER(FromT[FromC], ToT[ToC], Both)
                m_cf = re.match(
                    r"^CROSSFILTER\(\s*'?([^'\[\)]+)'?\[([^\]]+)\]\s*,\s*'?([^'\[\)]+)'?\[([^\]]+)\]\s*,\s*Both\s*\)$",
                    mod_s,
                    flags=re.IGNORECASE,
                )
                if m_cf:
                    calc_ctx["bidir_pairs"].add((m_cf.group(1).strip(), m_cf.group(3).strip()))
                    continue

                # e) USERELATIONSHIP(FromT[FromC], ToT[ToC])
                m_ur = re.match(
                    r"^USERELATIONSHIP\(\s*'?([^'\[\)]+)'?\[([^\]]+)\]\s*,\s*'?([^'\[\)]+)'?\[([^\]]+)\]\s*\)$",
                    mod_s,
                    flags=re.IGNORECASE,
                )
                if m_ur:
                    calc_ctx["active_rel_override"] = (
                        m_ur.group(1).strip(),
                        m_ur.group(2).strip(),
                        m_ur.group(3).strip(),
                        m_ur.group(4).strip(),
                    )
                    continue

                # f) Unwrap FILTER(Table, condition) or KEEPFILTERS(FILTER(...))
                if mod_s.upper().startswith("KEEPFILTERS("):
                    # Upstream crossfilter pattern: fact_opportunities[opportunity_id] IN VALUES(dim_opportunity_actions[opportunity_id])
                    if "dim_opportunity_actions" in mod_s and "fact_opportunities" in mod_s:
                        calc_ctx["bidir_pairs"].add(("dim_opportunity_actions", "fact_opportunities"))
                    continue

                if mod_s.upper().startswith("FILTER("):
                    f_inner = mod_s[mod_s.find("(") + 1 : mod_s.rfind(")")]
                    f_args = self._split_top_level_args(f_inner)
                    if len(f_args) == 2:
                        mod_s = f_args[1].strip()

                # g) Column IN {"Val1", "Val2"}
                m_in = re.search(
                    r"(?:VALUES\(\s*)?'?([^'\[\)\s]+)'?\[([^\]]+)\]\s*\)?\s+IN\s*\{([^}]+)\}",
                    mod_s,
                    flags=re.IGNORECASE,
                )
                if m_in:
                    t_in, c_in, list_s = m_in.group(1).strip(), m_in.group(2).strip(), m_in.group(3)
                    vals = [v.strip().strip("'\"") for v in list_s.split(",")]
                    self.add_col_filter(calc_ctx, t_in, c_in, vals)
                    continue

                # h) Column <> "Val" or Column = "Val" or Column = 1
                m_cmp = re.match(
                    r"^'?([^'\[\)]+)'?\[([^\]]+)\]\s*(=|<>)\s*(.+)$",
                    mod_s,
                    flags=re.IGNORECASE,
                )
                if m_cmp:
                    t_c, c_c, op, rhs = m_cmp.group(1).strip(), m_cmp.group(2).strip(), m_cmp.group(3), m_cmp.group(4).strip()
                    rhs_val = rhs.strip("'\"")
                    if op == "=":
                        self.add_col_filter(calc_ctx, t_c, c_c, [rhs_val])
                    elif op == "<>":
                        self.add_predicate(calc_ctx, t_c, lambda r, col=c_c, v=rhs_val: str(r.get(col)) != v)
                    continue

            return self.eval_dax_expr(base_expr, calc_ctx)

        # 10. Simple Aggregations: SUM, AVERAGE, MIN, MAX, DISTINCTCOUNT, DISTINCTCOUNTNOBLANK, COUNTROWS
        m_agg = re.match(
            r"^(SUM|AVERAGE|MIN|MAX|DISTINCTCOUNT|DISTINCTCOUNTNOBLANK)\(\s*'?([^'\[\)]+)'?\[([^\]]+)\]\s*\)$",
            s,
            flags=re.IGNORECASE,
        )
        if m_agg:
            func, t, c = m_agg.group(1).upper(), m_agg.group(2).strip(), m_agg.group(3).strip()
            rows = self.get_filtered_rows(t, ctx)
            raw_vals = [r.get(c) for r in rows if r.get(c) is not None and r.get(c) != ""]
            if not raw_vals:
                return 0 if func in ("DISTINCTCOUNT", "DISTINCTCOUNTNOBLANK") else None
            if func in ("DISTINCTCOUNT", "DISTINCTCOUNTNOBLANK"):
                return len({str(v) for v in raw_vals})
            if func in ("MIN", "MAX"):
                try:
                    num_vals = [float(v) for v in raw_vals]
                    return min(num_vals) if func == "MIN" else max(num_vals)
                except Exception:
                    s_vals = [str(v) for v in raw_vals]
                    return min(s_vals) if func == "MIN" else max(s_vals)
            num_vals = []
            for v in raw_vals:
                try:
                    num_vals.append(float(v))
                except Exception:
                    pass
            if not num_vals:
                return None
            if func == "SUM":
                return sum(num_vals)
            if func == "AVERAGE":
                return sum(num_vals) / len(num_vals)

        m_cnt = re.match(r"^COUNTROWS\(\s*'?([^'\)]+)'?\s*\)$", s, flags=re.IGNORECASE)
        if m_cnt:
            t = m_cnt.group(1).strip()
            return len(self.get_filtered_rows(t, ctx))

        # 11. Binary arithmetic on measures/numbers: [A] + [B], [A] * 1.25, etc.
        m_arith = re.match(r"^\[([^\]]+)\]\s*([\+\-\*\/])\s*(.+)$", s)
        if m_arith:
            lhs = self.eval_measure(m_arith.group(1), ctx)
            op = m_arith.group(2)
            rhs = self.eval_dax_expr(m_arith.group(3), ctx)
            if lhs is None and rhs is None:
                return None
            l_f = float(lhs or 0.0)
            r_f = float(rhs or 0.0)
            if op == "+":
                return l_f + r_f
            if op == "-":
                return l_f - r_f
            if op == "*":
                return l_f * r_f
            if op == "/":
                return (l_f / r_f) if r_f != 0 else 0.0

        return None

    def get_measure_format(self, prop_name: str, _visited=None) -> str:
        if _visited is None:
            _visited = set()
        key = (prop_name or "").lower()
        if not key or key in _visited:
            return ""
        _visited.add(key)
        m = self.measures.get(key)
        if not m:
            return ""
        if m.get("formatString"):
            return m["formatString"]
        expr = m.get("expression") or ""
        for ref_m in re.findall(r"\[([^\]]+)\]", expr):
            if ref_m.lower() in self.measures:
                inherited = self.get_measure_format(ref_m, _visited)
                if inherited:
                    return inherited
        return ""

    def format_value(self, val, fmt_str="", display_units=None, precision=None, compact_auto=False) -> str:
        """Formats a scalar value using its TMDL formatString or visual display units/precision."""
        if val is None or val == "":
            return "—"
        if isinstance(val, str):
            # Check if ISO date string with date formatString
            if re.match(r"^\d{4}-\d{2}-\d{2}$", val[:10]) and ("mm/dd/yy" in fmt_str.lower() or "date" in fmt_str.lower()):
                try:
                    dt = datetime.date.fromisoformat(val[:10])
                    if "mm/dd/yy" in fmt_str.lower():
                        return dt.strftime("%m/%d/%y")
                    return dt.strftime("%b %d, %Y")
                except Exception:
                    pass
            return val

        try:
            num = float(val)
        except Exception:
            return str(val)

        is_currency = "$" in (fmt_str or "")
        is_pct = "%" in (fmt_str or "")
        prefix = "$" if is_currency else ""

        if is_pct:
            prec = precision if precision is not None else (1 if "0.0%" in fmt_str else 0)
            return f"{num * 100:.{prec}f}%"

        unit_val = float(display_units) if display_units else 0.0
        if unit_val == 1000000 or (compact_auto and abs(num) >= 1_000_000):
            prec = precision if precision is not None else 1
            return f"{prefix}{num / 1_000_000:,.{prec}f}M"
        if unit_val == 1000 or (compact_auto and abs(num) >= 10_000):
            prec = precision if precision is not None else 1
            return f"{prefix}{num / 1_000:,.{prec}f}K"

        if precision is not None:
            return f"{prefix}{num:,.{int(precision)}f}"

        if ".00" in (fmt_str or ""):
            return f"{prefix}{num:,.2f}"
        if ".0" in (fmt_str or "") and "###" not in (fmt_str or ""):
            return f"{prefix}{num:,.1f}"
        if fmt_str and "." not in fmt_str and ("0" in fmt_str or "#" in fmt_str):
            return f"{prefix}{int(round(num)):,}"

        if abs(num - round(num)) < 1e-6:
            return f"{prefix}{int(round(num)):,}"
        return f"{prefix}{num:,.1f}"


# ---------------------------------------------------------------------------
# 4. PBIR Visual Query & Formatting Evaluation
# ---------------------------------------------------------------------------

def extract_projection_info(proj: dict) -> dict:
    """Extracts (kind, entity, prop, display_name, query_ref) from a PBIR projection entry."""
    field = proj.get("field", {})
    qref = proj.get("queryRef") or ""
    nqref = proj.get("nativeQueryRef") or ""
    dname = proj.get("displayName") or nqref or qref

    if "Column" in field:
        col_node = field["Column"]
        entity = col_node.get("Expression", {}).get("SourceRef", {}).get("Entity", "")
        prop = col_node.get("Property", "")
        return {
            "kind": "Column",
            "entity": entity,
            "prop": prop,
            "displayName": dname or prop,
            "queryRef": qref,
        }
    if "GroupRef" in field:
        grp_node = field["GroupRef"]
        entity = grp_node.get("Expression", {}).get("SourceRef", {}).get("Entity", "")
        prop = grp_node.get("Property", "")
        grouped_cols = [
            gc.get("Column", {}).get("Property")
            for gc in grp_node.get("GroupedColumns", [])
            if "Column" in gc
        ]
        return {
            "kind": "Column",
            "entity": entity,
            "prop": prop,
            "groupedCols": grouped_cols,
            "displayName": dname or prop,
            "queryRef": qref,
        }
    if "Measure" in field:
        m_node = field["Measure"]
        entity = m_node.get("Expression", {}).get("SourceRef", {}).get("Entity", "")
        prop = m_node.get("Property", "")
        return {
            "kind": "Measure",
            "entity": entity,
            "prop": prop,
            "displayName": proj.get("displayName") or nqref or prop,
            "queryRef": qref,
        }
    if "Aggregation" in field:
        agg_node = field["Aggregation"]
        col_node = agg_node.get("Expression", {}).get("Column", {})
        entity = col_node.get("Expression", {}).get("SourceRef", {}).get("Entity", "")
        prop = col_node.get("Property", "")
        return {
            "kind": "Column",
            "entity": entity,
            "prop": prop,
            "displayName": dname or prop,
            "queryRef": qref,
        }
    return {"kind": "Unknown", "entity": "", "prop": "", "displayName": dname, "queryRef": qref}


def extract_visual_datapoint_colors(objects: dict, theme: dict) -> dict:
    """
    Extracts dataPoint color bindings from visual objects:
    - by_metadata: {metadata_str: hex_color}
    - by_col_val: {(entity, prop, val_str): hex_color}
    - by_val_only: {val_str: hex_color}
    """
    by_metadata = {}
    by_col_val = {}
    by_val_only = {}

    for dp in objects.get("dataPoint", []):
        props = dp.get("properties", {})
        fill_col = resolve_pbi_color_expr(props.get("fill", {}), theme)
        if not fill_col:
            continue
        sel = dp.get("selector", {})
        meta = sel.get("metadata")
        if meta:
            by_metadata[meta] = fill_col
            if "." in meta:
                by_metadata[meta.split(".", 1)[1].lower()] = fill_col
        for d_item in sel.get("data", []):
            cmp_node = d_item.get("scopeId", {}).get("Comparison", {})
            left_col = cmp_node.get("Left", {}).get("Column") or cmp_node.get("Left", {}).get("GroupRef") or {}
            entity = left_col.get("Expression", {}).get("SourceRef", {}).get("Entity", "")
            prop = left_col.get("Property", "")
            r_lit = cmp_node.get("Right", {}).get("Literal", {}).get("Value")
            if r_lit is not None:
                val_s = str(clean_pbi_literal(r_lit))
                if entity and prop:
                    by_col_val[(entity, prop, val_s)] = fill_col
                by_val_only[val_s] = fill_col

    return {
        "by_metadata": by_metadata,
        "by_col_val": by_col_val,
        "by_val_only": by_val_only,
    }


def extract_conditional_color_cases(prop_obj: dict, theme: dict) -> list:
    """Extracts conditional color cases from a property (e.g., cardCalloutArea.backgroundFillColor or values.backColor)."""
    if not isinstance(prop_obj, dict):
        return []
    expr = (
        prop_obj.get("solid", {})
        .get("color", {})
        .get("expr", {})
    )
    cond = expr.get("Conditional", {})
    cases = []
    for case in cond.get("Cases", []):
        cmp_node = case.get("Condition", {}).get("Comparison", {})
        kind = cmp_node.get("ComparisonKind", 0)
        left = cmp_node.get("Left", {})
        right_lit = clean_pbi_literal(cmp_node.get("Right", {}).get("Literal", {}).get("Value"))
        val_hex = resolve_pbi_color_expr({"expr": case.get("Value", {})}, theme)
        if not val_hex:
            continue
        if "Column" in left:
            entity = left["Column"].get("Expression", {}).get("SourceRef", {}).get("Entity", "")
            prop = left["Column"].get("Property", "")
            cases.append({"type": "Column", "entity": entity, "prop": prop, "op": kind, "right": right_lit, "color": val_hex})
        elif "Measure" in left:
            entity = left["Measure"].get("Expression", {}).get("SourceRef", {}).get("Entity", "")
            prop = left["Measure"].get("Property", "")
            cases.append({"type": "Measure", "entity": entity, "prop": prop, "op": kind, "right": right_lit, "color": val_hex})
    return cases


def extract_container_style(vc_objects: dict, objects: dict, theme: dict) -> dict:
    """Extracts title, subtitle, background, border, and padding settings from visualContainerObjects."""
    style = {
        "titleShow": False,
        "titleText": None,
        "titleFontSize": 14,
        "subTitleShow": False,
        "subTitleText": None,
        "subTitleFontSize": 11,
        "bgColor": "#FFFFFF",
        "bgShow": True,
        "borderShow": True,
        "borderColor": "#E6E6E6",
        "borderRadius": 8,
        "borderWidth": 1,
    }
    if not isinstance(vc_objects, dict):
        return style

    t_list = vc_objects.get("title", [])
    if t_list:
        tp = t_list[0].get("properties", {})
        if "show" in tp:
            style["titleShow"] = str(clean_pbi_literal(tp["show"].get("expr", {}).get("Literal", {}).get("Value"))).lower() == "true"
        if "text" in tp:
            style["titleText"] = str(clean_pbi_literal(tp["text"].get("expr", {}).get("Literal", {}).get("Value", "")))
            if style["titleText"] and "show" not in tp:
                style["titleShow"] = True
        if "fontSize" in tp:
            try:
                style["titleFontSize"] = float(clean_pbi_literal(tp["fontSize"].get("expr", {}).get("Literal", {}).get("Value", 14)))
            except Exception:
                pass

    st_list = vc_objects.get("subTitle", [])
    if st_list:
        stp = st_list[0].get("properties", {})
        if "show" in stp:
            style["subTitleShow"] = str(clean_pbi_literal(stp["show"].get("expr", {}).get("Literal", {}).get("Value"))).lower() == "true"
        if "text" in stp:
            style["subTitleText"] = str(clean_pbi_literal(stp["text"].get("expr", {}).get("Literal", {}).get("Value", "")))
        if "fontSize" in stp:
            try:
                style["subTitleFontSize"] = float(clean_pbi_literal(stp["fontSize"].get("expr", {}).get("Literal", {}).get("Value", 11)))
            except Exception:
                pass

    b_list = vc_objects.get("border", [])
    if b_list:
        bp = b_list[0].get("properties", {})
        if "show" in bp:
            style["borderShow"] = str(clean_pbi_literal(bp["show"].get("expr", {}).get("Literal", {}).get("Value"))).lower() == "true"
        bcol = resolve_pbi_color_expr(bp.get("color", {}), theme)
        if bcol:
            style["borderColor"] = bcol
        if "radius" in bp:
            try:
                style["borderRadius"] = float(clean_pbi_literal(bp["radius"].get("expr", {}).get("Literal", {}).get("Value", 8)))
            except Exception:
                pass

    bg_list = vc_objects.get("background", [])
    if bg_list:
        bgp = bg_list[0].get("properties", {})
        if "show" in bgp:
            style["bgShow"] = str(clean_pbi_literal(bgp["show"].get("expr", {}).get("Literal", {}).get("Value"))).lower() == "true"
        bgcol = resolve_pbi_color_expr(bgp.get("color", {}), theme)
        if bgcol:
            style["bgColor"] = bgcol

    return style


def get_sorted_distinct_column_values(evaluator: SemanticModelEvaluator, entity: str, prop: str, rows: list) -> list:
    """Returns distinct non-null values of entity[prop] from rows, sorted by sortByColumn if defined in TMDL."""
    cmeta = evaluator.tables_meta.get(entity, {}).get("columns", {}).get(prop, {})
    sort_col = cmeta.get("sortByColumn")
    seen = {}
    for r in rows:
        val = r.get(prop)
        if val is None or val == "" or val == "(Blank)":
            continue
        s_val = str(val)
        if s_val not in seen:
            sort_key = r.get(sort_col) if sort_col else s_val
            try:
                sort_key = (0, float(sort_key))
            except Exception:
                sort_key = (1, str(sort_key))
            seen[s_val] = (sort_key, val)
    sorted_items = sorted(seen.values(), key=lambda x: x[0])
    return [item[1] for item in sorted_items]


def evaluate_visual_query(
    evaluator: SemanticModelEvaluator,
    v_info: dict,
    base_ctx: dict,
    theme: dict,
) -> dict:
    """Evaluates a visual's queryState and formatting under base_ctx and returns a serializable render payload."""
    vtype = v_info["visualType"]
    objects = v_info.get("objects", {})
    vc_objects = v_info.get("visualContainerObjects", {})
    qstate = v_info.get("query", {}).get("queryState", {})
    sort_defs = v_info.get("query", {}).get("sortDefinition", {}).get("sort", [])

    # Apply visual-level filters onto a cloned context
    vis_ctx = evaluator.clone_context(base_ctx)
    v_col_filters, v_preds, v_badges = parse_pbir_filter_list(v_info.get("filterConfig", {}).get("filters", []))
    for ent, prp, vals in v_col_filters:
        evaluator.add_col_filter(vis_ctx, ent, prp, vals)
    for ent, pfn, _ in v_preds:
        evaluator.add_predicate(vis_ctx, ent, pfn)

    c_style = extract_container_style(vc_objects, objects, theme)
    dp_colors = extract_visual_datapoint_colors(objects, theme)

    # Extract label formatting hints from objects.labels
    lbl_props = (objects.get("labels") or [{}])[0].get("properties", {})
    lbl_show = str(clean_pbi_literal(lbl_props.get("show", {}).get("expr", {}).get("Literal", {}).get("Value", "true"))).lower() == "true"
    lbl_units = clean_pbi_literal(lbl_props.get("labelDisplayUnits", {}).get("expr", {}).get("Literal", {}).get("Value"))
    lbl_prec = clean_pbi_literal(lbl_props.get("labelPrecision", {}).get("expr", {}).get("Literal", {}).get("Value"))
    lbl_font_size = clean_pbi_literal(lbl_props.get("fontSize", {}).get("expr", {}).get("Literal", {}).get("Value"))

    # 1. Slicer / Advanced Slicer
    if vtype in ("slicer", "advancedSlicerVisual"):
        val_projs = qstate.get("Values", {}).get("projections", [])
        if val_projs:
            pinfo = extract_projection_info(val_projs[0])
            ent, prp = pinfo["entity"], pinfo["prop"]
            all_rows = evaluator.data.get(ent, [])
            opts = [str(v) for v in get_sorted_distinct_column_values(evaluator, ent, prp, all_rows)]
            return {
                "type": "slicer",
                "entity": ent,
                "prop": prp,
                "header": pinfo["displayName"] or f"{ent}.{prp}",
                "options": opts,
                "defaultSelected": v_info.get("generalFilterValues") or [],
            }

    # 2. Card Visual (Single/Multi-Measure Stack OR Category-Split Multi-Card)
    if vtype == "cardVisual":
        data_projs = [extract_projection_info(p) for p in qstate.get("Data", {}).get("projections", [])]
        row_projs = [extract_projection_info(p) for p in qstate.get("Rows", {}).get("projections", [])]

        layout_props = (objects.get("layout") or [{}])[0].get("properties", {})
        orient_val = clean_pbi_literal(layout_props.get("orientation", {}).get("expr", {}).get("Literal", {}).get("Value", 0))
        orientation = "vertical" if str(orient_val) == "1" else "horizontal"

        callout_props = (objects.get("cardCalloutArea") or [{}])[0].get("properties", {})
        lit_bg = resolve_pbi_color_expr(callout_props.get("backgroundFillColor", {}), theme)
        cond_cases = extract_conditional_color_cases(callout_props.get("backgroundFillColor", {}), theme)

        val_font_col = resolve_pbi_color_expr(
            (objects.get("value") or [{}])[0].get("properties", {}).get("fontColor", {}),
            theme,
        )
        lbl_font_col = resolve_pbi_color_expr(
            (objects.get("label") or [{}])[0].get("properties", {}).get("fontColor", {}),
            theme,
        )

        tiles = []
        if row_projs and data_projs:
            r_ent, r_prp = row_projs[0]["entity"], row_projs[0]["prop"]
            m_info = data_projs[0]
            t_rows = evaluator.get_filtered_rows(r_ent, vis_ctx)
            cats = get_sorted_distinct_column_values(evaluator, r_ent, r_prp, t_rows)
            for idx, cat in enumerate(cats):
                cat_ctx = evaluator.clone_context(vis_ctx)
                evaluator.add_col_filter(cat_ctx, r_ent, r_prp, [cat])
                val = evaluator.eval_measure(m_info["prop"], cat_ctx)
                if val is None or val == "":
                    continue
                fmt_str = evaluator.get_measure_format(m_info["prop"])
                fmt_val = evaluator.format_value(val, fmt_str, lbl_units, lbl_prec)
                tile_bg = lit_bg
                for cs in cond_cases:
                    if cs["type"] == "Column" and cs["prop"] == r_prp and str(cs["right"]) == str(cat):
                        tile_bg = cs["color"]
                        break
                if not tile_bg:
                    dcols = theme.get("dataColors", [])
                    tile_bg = dcols[idx % len(dcols)] if dcols else "#118DFF"
                tiles.append({
                    "label": str(cat),
                    "rawValue": val,
                    "formattedValue": fmt_val,
                    "bgColor": tile_bg,
                    "textColor": val_font_col or "#FFFFFF",
                    "labelColor": lbl_font_col or "rgba(255,255,255,0.92)",
                    "filterEntity": r_ent,
                    "filterProp": r_prp,
                    "filterValue": str(cat),
                })
        else:
            for idx, m_info in enumerate(data_projs):
                val = evaluator.eval_measure(m_info["prop"], vis_ctx)
                fmt_str = evaluator.get_measure_format(m_info["prop"])
                fmt_val = evaluator.format_value(val, fmt_str, lbl_units, lbl_prec)
                tile_bg = lit_bg or "#FFFFFF"
                is_dark_bg = tile_bg.upper() not in ("#FFFFFF", "#FAF9F8", "#F8FAFC", "#F0EEF8")
                tiles.append({
                    "label": m_info["displayName"],
                    "rawValue": val,
                    "formattedValue": fmt_val,
                    "bgColor": tile_bg,
                    "textColor": val_font_col or ("#FFFFFF" if is_dark_bg else theme.get("foreground", "#111111")),
                    "labelColor": lbl_font_col or ("rgba(255,255,255,0.9)" if is_dark_bg else theme.get("foregroundNeutralSecondary", "#5D5C60")),
                    "accentColor": theme.get("tableAccent") or theme["dataColors"][idx % len(theme["dataColors"])],
                })

        return {
            "type": "cardVisual",
            "orientation": orientation,
            "tiles": tiles,
            "containerStyle": c_style,
        }

    # 3. Gauge Visual
    if vtype == "gauge":
        y_projs = [extract_projection_info(p) for p in qstate.get("Y", {}).get("projections", [])]
        tgt_projs = [extract_projection_info(p) for p in qstate.get("TargetValue", {}).get("projections", [])]
        max_projs = [extract_projection_info(p) for p in qstate.get("MaxValue", {}).get("projections", [])]
        min_projs = [extract_projection_info(p) for p in qstate.get("MinValue", {}).get("projections", [])]

        val_m = y_projs[0] if y_projs else None
        tgt_m = tgt_projs[0] if tgt_projs else None
        max_m = max_projs[0] if max_projs else None
        min_m = min_projs[0] if min_projs else None

        val_num = float(evaluator.eval_measure(val_m["prop"], vis_ctx) or 0.0) if val_m else 0.0
        tgt_num = float(evaluator.eval_measure(tgt_m["prop"], vis_ctx) or 0.0) if tgt_m else None
        max_num = float(evaluator.eval_measure(max_m["prop"], vis_ctx) or 0.0) if max_m else max(val_num * 1.25, (tgt_num or 0) * 1.15, 100.0)
        min_num = float(evaluator.eval_measure(min_m["prop"], vis_ctx) or 0.0) if min_m else 0.0

        tgt_props = (objects.get("target") or [{}])[0].get("properties", {})
        tgt_prec = clean_pbi_literal(tgt_props.get("labelPrecision", {}).get("expr", {}).get("Literal", {}).get("Value")) or lbl_prec

        val_fmt_str = evaluator.get_measure_format(val_m["prop"]) if val_m else ""
        tgt_fmt_str = evaluator.get_measure_format(tgt_m["prop"]) if tgt_m else val_fmt_str
        max_fmt_str = evaluator.get_measure_format(max_m["prop"]) if max_m else val_fmt_str

        return {
            "type": "gauge",
            "title": c_style["titleText"] or (
                f"{val_m['displayName']}"
                + (f", {tgt_m['displayName']}" if tgt_m else "")
                + (f" and {max_m['displayName']}" if max_m else "")
                if val_m else "Gauge"
            ),
            "value": val_num,
            "formattedValue": evaluator.format_value(val_num, val_fmt_str, lbl_units, lbl_prec, compact_auto=True),
            "valueLabel": val_m["displayName"] if val_m else "Value",
            "target": tgt_num,
            "formattedTarget": evaluator.format_value(tgt_num, tgt_fmt_str, lbl_units, tgt_prec, compact_auto=True) if tgt_num is not None else None,
            "targetLabel": tgt_m["displayName"] if tgt_m else "Target",
            "max": max_num,
            "formattedMax": evaluator.format_value(max_num, max_fmt_str, lbl_units, lbl_prec, compact_auto=True),
            "maxLabel": max_m["displayName"] if max_m else "Max",
            "min": min_num,
            "formattedMin": evaluator.format_value(min_num, val_fmt_str, lbl_units, lbl_prec, compact_auto=True),
            "arcColor": theme["dataColors"][0] if theme.get("dataColors") else "#27A481",
            "targetColor": theme.get("foreground", "#111111"),
            "trackColor": "#E6E6E6",
            "containerStyle": c_style,
        }

    # 4. Categorical Charts: donutChart, pieChart, clusteredBarChart, clusteredColumnChart, lineClusteredColumnComboChart
    if vtype in (
        "donutChart", "pieChart", "clusteredBarChart", "stackedBarChart", "stackedRankingChart",
        "clusteredColumnChart", "columnChart", "lineClusteredColumnComboChart", "lineStackedColumnComboChart",
    ):
        cat_projs = [extract_projection_info(p) for p in qstate.get("Category", {}).get("projections", [])]
        y_projs = [extract_projection_info(p) for p in qstate.get("Y", {}).get("projections", [])]
        tip_projs = [extract_projection_info(p) for p in qstate.get("Tooltips", {}).get("projections", [])]

        if not cat_projs or not y_projs:
            return {"type": vtype, "categories": [], "series": [], "containerStyle": c_style}

        c_info = cat_projs[0]
        c_ent, c_prp = c_info["entity"], c_info["prop"]
        t_rows = evaluator.get_filtered_rows(c_ent, vis_ctx)
        cats = get_sorted_distinct_column_values(evaluator, c_ent, c_prp, t_rows)

        # Build series metadata & colors
        series_meta = []
        for s_idx, y_info in enumerate(y_projs):
            s_color = (
                dp_colors["by_metadata"].get(y_info["queryRef"])
                or dp_colors["by_metadata"].get(f"{y_info['entity']}.{y_info['prop']}")
                or dp_colors["by_metadata"].get(y_info["prop"].lower())
                or theme["dataColors"][s_idx % len(theme["dataColors"])]
            )
            series_meta.append({
                "name": y_info["displayName"],
                "prop": y_info["prop"],
                "queryRef": y_info["queryRef"],
                "color": s_color,
                "formatString": evaluator.get_measure_format(y_info["prop"]),
            })

        items = []
        for c_idx, cat_val in enumerate(cats):
            cat_ctx = evaluator.clone_context(vis_ctx)
            evaluator.add_col_filter(cat_ctx, c_ent, c_prp, [cat_val])
            s_vals = []
            s_fmt_vals = []
            for s_m in series_meta:
                v_raw = evaluator.eval_measure(s_m["prop"], cat_ctx)
                v_num = float(v_raw) if v_raw is not None else 0.0
                s_vals.append(v_num)
                s_fmt_vals.append(
                    evaluator.format_value(v_raw, s_m["formatString"], lbl_units, lbl_prec, compact_auto=True)
                    if v_raw is not None else "—"
                )

            # Skip categories where all series are None/0
            if all(v == 0.0 for v in s_vals):
                continue

            # Resolve per-category color override if single series
            cat_str = str(cat_val)
            cat_color = dp_colors["by_col_val"].get((c_ent, c_prp, cat_str)) or dp_colors["by_val_only"].get(cat_str)
            if not cat_color and c_info.get("groupedCols"):
                # Check if single underlying grouped column value has a dataPoint color
                grp_col = c_info["groupedCols"][0]
                cat_rows = [r for r in t_rows if str(r.get(c_prp)) == cat_str]
                sub_vals = {str(r.get(grp_col)) for r in cat_rows if r.get(grp_col) is not None}
                if len(sub_vals) == 1:
                    only_sub = next(iter(sub_vals))
                    cat_color = dp_colors["by_col_val"].get((c_ent, grp_col, only_sub)) or dp_colors["by_val_only"].get(only_sub)
            if not cat_color:
                if vtype in ("donutChart", "pieChart"):
                    cat_color = theme["dataColors"][c_idx % len(theme["dataColors"])]
                else:
                    cat_color = series_meta[0]["color"]

            tips = {}
            for tp in tip_projs:
                tv = evaluator.eval_measure(tp["prop"], cat_ctx)
                if tv is not None:
                    tips[tp["displayName"]] = str(tv)

            items.append({
                "category": cat_str,
                "values": s_vals,
                "formattedValues": s_fmt_vals,
                "color": cat_color,
                "tooltips": tips,
            })

        # Apply sortDefinition if specified on a measure
        if sort_defs:
            s_def = sort_defs[0]
            s_field = s_def.get("field", {})
            s_dir = s_def.get("direction", "Descending").lower()
            if "Measure" in s_field:
                items.sort(key=lambda x: x["values"][0] if x["values"] else 0.0, reverse=(s_dir == "descending"))

        default_title = (
            f"{', '.join(s['name'] for s in series_meta)} by {c_info['displayName']}"
        )
        legend_props = (objects.get("legend") or [{}])[0].get("properties", {})
        legend_show = str(clean_pbi_literal(legend_props.get("show", {}).get("expr", {}).get("Literal", {}).get("Value", "true"))).lower() == "true"
        legend_pos = str(clean_pbi_literal(legend_props.get("position", {}).get("expr", {}).get("Literal", {}).get("Value", "Top")))

        return {
            "type": vtype,
            "title": c_style["titleText"] or default_title,
            "subTitle": c_style["subTitleText"] or (v_badges[0] if v_badges and c_style["subTitleShow"] else None),
            "categoryEntity": c_ent,
            "categoryProp": c_prp,
            "categoryLabel": c_info["displayName"],
            "series": series_meta,
            "items": items,
            "labelsShow": lbl_show,
            "labelFontSize": lbl_font_size,
            "legendShow": legend_show,
            "legendPosition": legend_pos,
            "containerStyle": c_style,
        }

    # 5. PivotTable (Matrix Visual)
    if vtype == "pivotTable":
        row_projs = [extract_projection_info(p) for p in qstate.get("Rows", {}).get("projections", [])]
        col_projs = [extract_projection_info(p) for p in qstate.get("Columns", {}).get("projections", [])]
        val_projs = [extract_projection_info(p) for p in qstate.get("Values", {}).get("projections", [])]

        if not row_projs or not col_projs or not val_projs:
            return {"type": "pivotTable", "rows": [], "columns": [], "cells": {}, "containerStyle": c_style}

        r_info, c_info, v_info_p = row_projs[0], col_projs[0], val_projs[0]
        r_ent, r_prp = r_info["entity"], r_info["prop"]
        c_ent, c_prp = c_info["entity"], c_info["prop"]

        t_rows = evaluator.get_filtered_rows(r_ent, vis_ctx)
        row_keys = get_sorted_distinct_column_values(evaluator, r_ent, r_prp, t_rows)
        col_keys = get_sorted_distinct_column_values(evaluator, c_ent, c_prp, t_rows)

        # Conditional cell formatting on objects.values
        cond_cases = []
        for v_obj in objects.get("values", []):
            cond_cases.extend(extract_conditional_color_cases(v_obj.get("properties", {}).get("backColor", {}), theme))

        r_fmt_str = (
            evaluator.tables_meta.get(r_ent, {}).get("columns", {}).get(r_prp, {}).get("formatString") or ""
        )
        v_fmt_str = evaluator.get_measure_format(v_info_p["prop"])

        matrix_rows = []
        for rk in row_keys:
            rk_str = str(rk)
            rk_disp = evaluator.format_value(rk_str, r_fmt_str)
            row_cells = []
            for ck in col_keys:
                ck_str = str(ck)
                cell_ctx = evaluator.clone_context(vis_ctx)
                evaluator.add_col_filter(cell_ctx, r_ent, r_prp, [rk_str])
                evaluator.add_col_filter(cell_ctx, c_ent, c_prp, [ck_str])
                val = evaluator.eval_measure(v_info_p["prop"], cell_ctx)
                disp_v = evaluator.format_value(val, v_fmt_str) if val is not None else ""
                cell_bg = None
                if val is not None and cond_cases:
                    for cs in cond_cases:
                        if cs["type"] == "Measure":
                            m_val = evaluator.eval_measure(cs["prop"], cell_ctx)
                            if m_val is not None and str(m_val) == str(cs["right"]):
                                cell_bg = cs["color"]
                                break
                row_cells.append({"value": disp_v, "bgColor": cell_bg})
            matrix_rows.append({"rowHeader": rk_disp, "rawRowKey": rk_str, "cells": row_cells})

        return {
            "type": "pivotTable",
            "title": c_style["titleText"] or (v_badges[0] if v_badges else f"{v_info_p['displayName']} by {r_info['displayName']}"),
            "filterBadges": v_badges,
            "rowHeaderTitle": r_info["displayName"],
            "columnHeaders": [str(ck) for ck in col_keys],
            "rows": matrix_rows,
            "containerStyle": c_style,
        }

    # 6. Table Visual (tableEx / table)
    if vtype in ("tableEx", "table"):
        val_projs = [extract_projection_info(p) for p in qstate.get("Values", {}).get("projections", [])]
        if not val_projs:
            return {"type": "tableEx", "headers": [], "rows": [], "containerStyle": c_style}

        # Column widths
        col_widths = {}
        for cw in objects.get("columnWidth", []):
            meta = cw.get("selector", {}).get("metadata")
            w_val = clean_pbi_literal(cw.get("properties", {}).get("value", {}).get("expr", {}).get("Literal", {}).get("Value"))
            if meta and w_val:
                col_widths[meta] = float(w_val)

        # Find primary grouping table from projected columns
        col_projections = [p for p in val_projs if p["kind"] == "Column"]
        primary_ent = col_projections[0]["entity"] if col_projections else val_projs[0]["entity"]
        t_rows = evaluator.get_filtered_rows(primary_ent, vis_ctx)

        headers = []
        for p in val_projs:
            headers.append({
                "name": p["displayName"],
                "kind": p["kind"],
                "width": col_widths.get(p["queryRef"]),
            })

        # Deduplicate grouping keys across projected columns
        seen_keys = set()
        table_rows = []
        totals_accum = [0.0] * len(val_projs)
        has_measures = any(p["kind"] == "Measure" for p in val_projs)

        for r in t_rows:
            key_tuple = tuple(str(r.get(p["prop"]) or "") for p in col_projections)
            if col_projections and key_tuple in seen_keys:
                continue
            seen_keys.add(key_tuple)

            row_ctx = evaluator.clone_context(vis_ctx)
            for p in col_projections:
                if r.get(p["prop"]) is not None:
                    evaluator.add_col_filter(row_ctx, p["entity"], p["prop"], [r.get(p["prop"])])

            row_cells = []
            keep_row = True
            measure_non_null = False
            for idx, p in enumerate(val_projs):
                if p["kind"] == "Column":
                    cv = r.get(p["prop"])
                    row_cells.append(str(cv) if cv is not None else "")
                else:
                    mv = evaluator.eval_measure(p["prop"], row_ctx)
                    if mv is not None and mv != "":
                        measure_non_null = True
                        try:
                            totals_accum[idx] += float(mv)
                        except Exception:
                            pass
                    fmt_s = evaluator.get_measure_format(p["prop"])
                    row_cells.append(evaluator.format_value(mv, fmt_s) if mv is not None else "—")

            if has_measures and not measure_non_null and len(val_projs) > len(col_projections):
                # If all projected measures evaluate to BLANK for this row, Power BI hides the row
                keep_row = False
            if keep_row:
                table_rows.append(row_cells)

        totals_row = None
        if has_measures and table_rows:
            totals_row = []
            for idx, p in enumerate(val_projs):
                if idx == 0 and p["kind"] == "Column":
                    totals_row.append("Total")
                elif p["kind"] == "Measure":
                    mv = evaluator.eval_measure(p["prop"], vis_ctx)
                    fmt_s = evaluator.get_measure_format(p["prop"])
                    totals_row.append(evaluator.format_value(mv if mv is not None else totals_accum[idx], fmt_s))
                else:
                    totals_row.append("")

        val_font_size = clean_pbi_literal(
            (objects.get("values") or [{}])[0].get("properties", {}).get("fontSize", {}).get("expr", {}).get("Literal", {}).get("Value", 11)
        )

        return {
            "type": "tableEx",
            "title": c_style["titleText"] or (v_badges[0] if v_badges else ""),
            "filterBadges": v_badges,
            "headers": headers,
            "rows": table_rows,
            "totals": totals_row,
            "fontSize": val_font_size,
            "containerStyle": c_style,
        }

    return {"type": vtype, "containerStyle": c_style}


# ---------------------------------------------------------------------------
# 5. PBIR Report & Page Parser with Multi-State Precomputation
# ---------------------------------------------------------------------------

def extract_in_filter_values(filter_obj: dict):
    """Extracts literal string values from a PBIR Where.In filter condition."""
    if not isinstance(filter_obj, dict):
        return None
    selected = []
    for w in filter_obj.get("Where", []):
        in_cond = w.get("Condition", {}).get("In", {})
        for val_group in in_cond.get("Values", []):
            for item in val_group:
                lit = item.get("Literal", {}).get("Value")
                if lit is not None:
                    selected.append(str(clean_pbi_literal(lit)))
    return selected if selected else None


def synthesize_mobile_positions(visuals_list: list):
    """
    Computes synthesized vertical stack positions on a 323px phone canvas
    for visuals lacking an explicit mobile.json, and annotates visuals with
    isMobileSynthesized and effectiveMobile state.
    """
    type_priority = {
        "slicer": 0,
        "advancedSlicerVisual": 0,
        "cardVisual": 1,
        "gauge": 2,
        "donutChart": 3,
        "pieChart": 3,
        "clusteredBarChart": 4,
        "stackedBarChart": 4,
        "stackedRankingChart": 4,
        "clusteredColumnChart": 5,
        "columnChart": 5,
        "lineClusteredColumnComboChart": 5,
        "lineStackedColumnComboChart": 5,
        "horizontalComboChart": 5,
        "pivotTable": 6,
        "tableEx": 7,
        "table": 7,
        "textbox": 8,
    }

    type_heights = {
        "slicer": 76,
        "advancedSlicerVisual": 76,
        "cardVisual": 125,
        "gauge": 195,
        "donutChart": 230,
        "pieChart": 230,
        "clusteredBarChart": 240,
        "stackedBarChart": 240,
        "stackedRankingChart": 240,
        "clusteredColumnChart": 260,
        "columnChart": 260,
        "lineClusteredColumnComboChart": 260,
        "lineStackedColumnComboChart": 260,
        "horizontalComboChart": 260,
        "pivotTable": 280,
        "tableEx": 260,
        "table": 260,
        "textbox": 90,
    }

    # Find highest Y extent among already-authored mobile visuals (if any)
    curr_y = 8
    gap = 10
    z_idx = 1000
    for v in visuals_list:
        if v.get("hasMobile") and v.get("mobile"):
            mpos = v["mobile"].get("position", {})
            b = (mpos.get("y", 0) + mpos.get("height", 0))
            if b > curr_y:
                curr_y = b
            v["isMobileSynthesized"] = False
            v["effectiveMobile"] = v["mobile"]

    if curr_y > 8:
        curr_y += gap

    # Sort remaining non-group visuals by semantic priority, then desktop Y, then desktop X
    renderable = [
        v for v in visuals_list
        if v.get("visualType") != "visualGroup" and not (v.get("hasMobile") and v.get("mobile"))
    ]

    def sort_key(v):
        vtype = v.get("visualType", "")
        pos = v.get("position", {})
        return (type_priority.get(vtype, 10), pos.get("y", 0), pos.get("x", 0))

    sorted_renderable = sorted(renderable, key=sort_key)

    for v in sorted_renderable:
        vtype = v.get("visualType", "")
        h = type_heights.get(vtype, 160)
        v["isMobileSynthesized"] = True
        synthetic = {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainerMobileState/2.9.0/schema.json",
            "position": {
                "x": 0,
                "y": curr_y,
                "z": z_idx,
                "height": h,
                "width": 323,
                "tabOrder": z_idx,
            },
            "visualContainerObjects": {},
            "objects": {},
        }
        v["syntheticMobile"] = synthetic
        v["effectiveMobile"] = synthetic
        curr_y += h + gap
        z_idx += 1000


def parse_report(report_dir: Path, search_root: Path = Path(".")):
    """Parses pages, themes, semantic model, visual containers, and precomputes interactive filter states."""
    pages_order_file = report_dir / "definition" / "pages" / "pages.json"
    if not pages_order_file.exists():
        raise FileNotFoundError(f"pages.json not found in {pages_order_file}")

    pages_meta = json.loads(pages_order_file.read_text(encoding="utf-8-sig"))
    page_order = pages_meta.get("pageOrder", [])
    active_page_id = pages_meta.get("activePageName", page_order[0] if page_order else "")

    theme = extract_theme_config(report_dir)
    model_dir = resolve_semantic_model_dir(report_dir)
    model = parse_tmdl_model(model_dir, search_root)
    evaluator = SemanticModelEvaluator(model, theme)

    report_pages = []

    for pid in page_order:
        p_path = report_dir / "definition" / "pages" / pid / "page.json"
        if not p_path.exists():
            continue
        p_info = json.loads(p_path.read_text(encoding="utf-8-sig"))

        # Resolve page background and outspace colors
        p_objs = p_info.get("objects", {})
        bg_props = (p_objs.get("background") or [{}])[0].get("properties", {})
        out_props = (p_objs.get("outspace") or [{}])[0].get("properties", {})
        page_bg = resolve_pbi_color_expr(bg_props.get("color", {}), theme) or theme.get("background", "#FFFFFF")
        outspace_bg = resolve_pbi_color_expr(out_props.get("color", {}), theme) or theme.get("background", "#FFFFFF")

        # Parse page-level filterConfig
        p_col_filters, p_preds, p_badges = parse_pbir_filter_list(
            p_info.get("filterConfig", {}).get("filters", [])
        )
        page_base_ctx = evaluator.make_context()
        for ent, prp, vals in p_col_filters:
            evaluator.add_col_filter(page_base_ctx, ent, prp, vals)
        for ent, pfn, _ in p_preds:
            evaluator.add_predicate(page_base_ctx, ent, pfn)

        v_files = sorted((report_dir / "definition" / "pages" / pid / "visuals").glob("*/visual.json"))
        raw_visuals = {}
        for vf in v_files:
            try:
                v_data = json.loads(vf.read_text(encoding="utf-8-sig"))
                vid = vf.parent.name
                raw_visuals[vid] = (vf, v_data)
            except Exception as e:
                print(f"Warning: Failed to load {vf}: {e}", file=sys.stderr)

        def get_abs_coords(vid, visited=None):
            if visited is None:
                visited = set()
            if vid in visited or vid not in raw_visuals:
                return 0.0, 0.0
            visited.add(vid)
            _, vd = raw_visuals[vid]
            pos = vd.get("position", {})
            x = float(pos.get("x", 0.0))
            y = float(pos.get("y", 0.0))
            parent_id = vd.get("parentGroupName")
            if parent_id and parent_id in raw_visuals:
                px, py = get_abs_coords(parent_id, visited)
                x += px
                y += py
            return x, y

        visuals_list = []
        for vid, (vf, v_data) in raw_visuals.items():
            pos = dict(v_data.get("position", {}))
            raw_pos = dict(pos)
            abs_x, abs_y = get_abs_coords(vid)
            pos["x"] = abs_x
            pos["y"] = abs_y

            vis = v_data.get("visual", {})
            vgroup = v_data.get("visualGroup")
            parent_group = v_data.get("parentGroupName")

            if vgroup is not None and not vis:
                vtype = "visualGroup"
            else:
                vtype = vis.get("visualType", "unknown")

            objects = vis.get("objects", {})
            vc_objects = vis.get("visualContainerObjects", {}) or v_data.get("visualContainerObjects", {})

            gen_filter_vals = None
            gen_list = objects.get("general", [])
            if gen_list and isinstance(gen_list, list):
                f_inner = gen_list[0].get("properties", {}).get("filter", {}).get("filter")
                gen_filter_vals = extract_in_filter_values(f_inner)

            mf = vf.parent / "mobile.json"
            mobile_data = None
            if mf.exists():
                try:
                    mobile_data = json.loads(mf.read_text(encoding="utf-8-sig"))
                except Exception as e:
                    print(f"Warning: Failed to load {mf}: {e}", file=sys.stderr)

            try:
                rel_path = str(vf.relative_to(search_root.resolve()))
            except Exception:
                rel_path = str(vf)

            visuals_list.append({
                "id": vid,
                "position": pos,
                "rawPosition": raw_pos,
                "parentGroupName": parent_group,
                "visualGroup": vgroup,
                "visualType": vtype,
                "objects": objects,
                "visualContainerObjects": vc_objects,
                "query": vis.get("query", {}),
                "filterConfig": v_data.get("filterConfig", {}),
                "generalFilterValues": gen_filter_vals,
                "filePath": rel_path,
                "mobile": mobile_data,
                "hasMobile": mobile_data is not None,
                "renderedStates": {},
            })

        # Discover interactive slicer and cross-filter dimensions on this page
        interactive_dims = []  # list of {key, label, entity, prop, options, defaultOption, sourceVisualId, isSlicer}
        seen_dim_keys = set()

        # 1) Explicit slicer visuals on the page
        for v in visuals_list:
            if v["visualType"] in ("slicer", "advancedSlicerVisual"):
                s_eval = evaluate_visual_query(evaluator, v, page_base_ctx, theme)
                ent, prp = s_eval.get("entity"), s_eval.get("prop")
                opts = s_eval.get("options", [])
                if ent and prp and opts:
                    dkey = f"{ent}.{prp}"
                    if dkey not in seen_dim_keys:
                        seen_dim_keys.add(dkey)
                        def_sel = s_eval.get("defaultSelected", [])
                        interactive_dims.append({
                            "key": dkey,
                            "label": s_eval.get("header") or prp,
                            "entity": ent,
                            "prop": prp,
                            "options": opts,
                            "defaultOption": def_sel[0] if def_sel else opts[0],
                            "allowAll": not bool(def_sel),
                            "sourceVisualId": v["id"],
                            "isSlicer": True,
                        })

        # 2) Categorical chart dimensions for click-to-crossfilter
        for v in visuals_list:
            if v["visualType"] in (
                "clusteredBarChart", "stackedBarChart", "clusteredColumnChart",
                "columnChart", "donutChart", "pieChart", "lineClusteredColumnComboChart"
            ):
                c_eval = evaluate_visual_query(evaluator, v, page_base_ctx, theme)
                ent, prp = c_eval.get("categoryEntity"), c_eval.get("categoryProp")
                opts = [item["category"] for item in c_eval.get("items", [])]
                if ent and prp and opts:
                    dkey = f"{ent}.{prp}"
                    if dkey not in seen_dim_keys:
                        seen_dim_keys.add(dkey)
                        interactive_dims.append({
                            "key": dkey,
                            "label": c_eval.get("categoryLabel") or prp,
                            "entity": ent,
                            "prop": prp,
                            "options": opts,
                            "defaultOption": "__ALL__",
                            "allowAll": True,
                            "sourceVisualId": v["id"],
                            "isSlicer": False,
                        })

        # Build visual interaction NoFilter lookup: source_vid -> set of target_vids (or visualGroup children)
        interactions = p_info.get("visualInteractions", [])
        no_filter_targets_by_source = {}
        children_by_group = {}
        for v in visuals_list:
            pg = v.get("parentGroupName")
            if pg:
                children_by_group.setdefault(pg, set()).add(v["id"])

        for inter in interactions:
            if inter.get("type") == "NoFilter":
                src_id = inter.get("source")
                tgt_id = inter.get("target")
                if src_id and tgt_id:
                    s_set = no_filter_targets_by_source.setdefault(src_id, set())
                    s_set.add(tgt_id)
                    for child_vid in children_by_group.get(tgt_id, set()):
                        s_set.add(child_vid)

        # Build list of state keys to precompute for this page
        state_specs = [("__ALL__", page_base_ctx, None)]
        for dim in interactive_dims:
            for opt in dim["options"]:
                state_key = f"{dim['entity']}.{dim['prop']}={opt}"
                s_ctx = evaluator.clone_context(page_base_ctx)
                evaluator.add_col_filter(s_ctx, dim["entity"], dim["prop"], [opt])
                state_specs.append((state_key, s_ctx, dim["sourceVisualId"]))

        # Determine initial active state key for this page
        initial_state_key = "__ALL__"
        for dim in interactive_dims:
            if dim["isSlicer"] and dim["defaultOption"] and dim["defaultOption"] != "__ALL__":
                initial_state_key = f"{dim['entity']}.{dim['prop']}={dim['defaultOption']}"
                break

        # Evaluate each visual across all state_specs
        for v in visuals_list:
            if v["visualType"] in ("visualGroup", "textbox"):
                continue
            unfiltered_res = evaluate_visual_query(evaluator, v, page_base_ctx, theme)
            v["renderedStates"]["__ALL__"] = unfiltered_res
            for state_key, s_ctx, src_vid in state_specs[1:]:
                # If this visual is isolated from src_vid via NoFilter, keep its unfiltered state
                if src_vid and v["id"] in no_filter_targets_by_source.get(src_vid, set()):
                    v["renderedStates"][state_key] = unfiltered_res
                else:
                    v["renderedStates"][state_key] = evaluate_visual_query(evaluator, v, s_ctx, theme)

        # Compute synthesized mobile positions (323px phone canvas) for all visuals
        has_any_mobile = any(v.get("hasMobile") and v.get("mobile") for v in visuals_list)
        synthesize_mobile_positions(visuals_list)

        report_pages.append({
            "id": pid,
            "displayName": p_info.get("displayName", pid),
            "width": p_info.get("width", 1920),
            "height": p_info.get("height", 1080),
            "isActive": (pid == active_page_id),
            "pageBackground": page_bg,
            "outspaceBackground": outspace_bg,
            "filterBadges": p_badges,
            "visualInteractions": interactions,
            "interactiveDims": interactive_dims,
            "initialStateKey": initial_state_key,
            "hasMobileLayout": True,
            "mobileLayoutType": "authored" if has_any_mobile else "synthesized",
            "mobileAuthoredCount": sum(1 for v in visuals_list if v.get("hasMobile") and v.get("mobile")),
            "visuals": visuals_list,
        })

    return report_pages, theme


# ---------------------------------------------------------------------------
# 6. Standalone Interactive HTML Generator
# ---------------------------------------------------------------------------

def generate_html(report_pages: list, theme: dict, report_title="Power BI Report Mockup") -> str:
    """Generates a standalone interactive HTML mockup viewer driven entirely by parsed PBIR & TMDL data."""
    pages_json_str = json.dumps(report_pages).replace("</", "<\\/")
    theme_json_str = json.dumps(theme).replace("</", "<\\/")

    template = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>__REPORT_TITLE__ - PBIR Mockup Viewer</title>
<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect x='8' y='4' width='48' height='56' rx='4' fill='%23ffffff' stroke='%23cbd5e1' stroke-width='2'/%3E%3Crect x='13' y='9' width='38' height='34' rx='1.5' fill='%231e293b'/%3E%3Ccircle cx='23' cy='18' r='4.5' fill='%23f2c811'/%3E%3Cpolygon points='13,43 26,26 37,43' fill='%2327a481'/%3E%3Cpolygon points='27,43 39,29 51,43' fill='%235c97d2'/%3E%3Cline x1='22' y1='51' x2='42' y2='51' stroke='%2394a3b8' stroke-width='2.5' stroke-linecap='round'/%3E%3C/svg%3E">
<style>
  :root {
    --bg-app: #18191a;
    --bg-header: #242526;
    --bg-canvas-wrapper: #121212;
    --bg-canvas: #ffffff;
    --border-color: #393a3b;
    --primary: #f2c811;
    --text-main: #e4e6eb;
    --text-muted: #b0b3b8;
    --card-bg: #ffffff;
    --card-border: #e6e6e6;
    --accent-blue: #0078d4;
  }

  * { box-sizing: border-box; margin: 0; padding: 0; }

  body {
    font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif;
    background-color: var(--bg-app);
    color: var(--text-main);
    overflow: hidden;
    height: 100vh;
    display: flex;
    flex-direction: column;
  }

  header {
    background-color: var(--bg-header);
    border-bottom: 1px solid var(--border-color);
    padding: 8px 18px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    z-index: 100;
    gap: 12px;
  }

  .header-left {
    display: flex;
    align-items: center;
    gap: 14px;
    overflow-x: auto;
  }

  .logo-badge {
    background: var(--primary);
    color: #111;
    font-weight: 800;
    font-size: 11px;
    padding: 4px 8px;
    border-radius: 4px;
    letter-spacing: 0.5px;
    white-space: nowrap;
  }

  .header-title {
    font-size: 14px;
    font-weight: 600;
    color: var(--text-main);
    white-space: nowrap;
  }

  .nav-tabs {
    display: flex;
    gap: 4px;
    background: #1e1e1e;
    padding: 3px;
    border-radius: 6px;
    border: 1px solid var(--border-color);
  }

  .tab-btn {
    background: transparent;
    border: none;
    color: var(--text-muted);
    padding: 5px 12px;
    font-size: 12px;
    font-weight: 600;
    border-radius: 4px;
    cursor: pointer;
    white-space: nowrap;
    transition: all 0.18s ease;
  }

  .tab-btn:hover {
    color: #fff;
    background: rgba(255, 255, 255, 0.06);
  }

  .tab-btn.active {
    background: var(--accent-blue);
    color: #fff;
  }

  .theme-pill {
    display: flex;
    align-items: center;
    gap: 6px;
    background: #1e1f22;
    border: 1px solid var(--border-color);
    padding: 3px 9px;
    border-radius: 5px;
    font-size: 11px;
    color: var(--text-muted);
    white-space: nowrap;
  }

  .theme-swatches {
    display: flex;
    gap: 3px;
    align-items: center;
  }

  .theme-swatch-dot {
    width: 10px;
    height: 10px;
    border-radius: 2px;
    border: 1px solid rgba(255,255,255,0.25);
  }

  .header-controls {
    display: flex;
    align-items: center;
    gap: 10px;
    white-space: nowrap;
  }

  .view-mode-group {
    display: flex;
    background: #1e1e1e;
    padding: 2px;
    border-radius: 5px;
    border: 1px solid var(--border-color);
  }

  .btn-mode {
    background: transparent;
    border: none;
    color: var(--text-muted);
    font-size: 11px;
    font-weight: 600;
    padding: 4px 10px;
    border-radius: 4px;
    cursor: pointer;
    transition: all 0.15s;
  }

  .btn-mode:hover { color: #fff; }
  .btn-mode.active {
    background: #3a3b3c;
    color: var(--primary);
  }

  .zoom-select {
    background: #2b2b2b;
    color: #fff;
    border: 1px solid var(--border-color);
    padding: 4px 8px;
    border-radius: 4px;
    font-size: 11px;
    cursor: pointer;
  }

  /* Dynamic Top Interactive Filter / Cross-Filter Bar */
  .master-slicer-bar {
    background: #202124;
    border-bottom: 1px solid var(--border-color);
    padding: 6px 18px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 14px;
    z-index: 90;
    overflow-x: auto;
  }

  .slicer-groups-container {
    display: flex;
    align-items: center;
    gap: 14px;
    flex-wrap: wrap;
  }

  .slicer-dim-group {
    display: flex;
    align-items: center;
    gap: 6px;
  }

  .slicer-label-wrap {
    display: flex;
    align-items: center;
    gap: 6px;
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    color: var(--text-muted);
    white-space: nowrap;
  }

  .slicer-badge {
    background: var(--primary);
    color: #111;
    font-weight: 800;
    font-size: 9.5px;
    padding: 2px 5px;
    border-radius: 3px;
  }

  .master-pills-row {
    display: flex;
    align-items: center;
    gap: 5px;
    flex-wrap: wrap;
  }

  .master-pill {
    background: #2c2d30;
    color: #e4e6eb;
    border: 1px solid #4a4b50;
    padding: 3px 10px;
    border-radius: 13px;
    font-size: 11px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.15s ease;
    white-space: nowrap;
  }

  .master-pill:hover {
    background: #3a3b40;
    border-color: #6a6b72;
  }

  .master-pill.active {
    background: var(--accent-blue);
    color: #ffffff;
    border-color: var(--accent-blue);
  }

  /* Workspace Layout */
  .workspace {
    flex: 1;
    display: flex;
    overflow: hidden;
    position: relative;
    width: 100%;
    height: 100%;
  }

  .desktop-section {
    flex: 2;
    width: 66.666%;
    border-right: 1px solid var(--border-color);
    display: flex;
    flex-direction: column;
    overflow: hidden;
    background: var(--bg-canvas-wrapper);
    transition: flex 0.2s ease, width 0.2s ease;
  }

  .section-header-badge {
    padding: 7px 14px;
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.7px;
    color: var(--text-muted);
    background: rgba(255, 255, 255, 0.03);
    border-bottom: 1px solid rgba(255, 255, 255, 0.05);
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  .desktop-scroll-area {
    flex: 1;
    overflow: auto;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 20px;
  }

  .pbi-canvas {
    width: 1920px;
    height: 1080px;
    background-color: var(--bg-canvas);
    position: relative;
    box-shadow: 0 10px 40px rgba(0,0,0,0.6);
    border-radius: 4px;
    transform-origin: center center;
    transition: transform 0.2s cubic-bezier(0.16, 1, 0.3, 1);
    flex-shrink: 0;
  }

  .mobile-section {
    flex: 1;
    width: 33.333%;
    min-width: 340px;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    background: #141416;
    transition: flex 0.2s ease, width 0.2s ease;
  }

  .mobile-scroll-area {
    flex: 1;
    overflow-y: auto;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 20px;
  }

  .smartphone-chassis {
    width: 350px;
    height: 640px;
    background: #1f1f23;
    border: 7px solid #2b2b32;
    border-radius: 40px;
    box-shadow: 0 14px 45px rgba(0, 0, 0, 0.8), inset 0 0 4px rgba(255,255,255,0.08);
    position: relative;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    flex-shrink: 0;
  }

  .phone-speaker-notch {
    height: 22px;
    background: #1f1f23;
    display: flex;
    justify-content: center;
    align-items: center;
    z-index: 50;
  }

  .phone-speaker-pill {
    width: 48px;
    height: 4px;
    background: #0f0f12;
    border-radius: 2px;
  }

  .phone-status-bar {
    padding: 2px 14px 4px;
    font-size: 10px;
    font-weight: 700;
    color: #1e293b;
    display: flex;
    justify-content: space-between;
    background: #ffffff;
    border-bottom: 1px solid #f1f5f9;
  }

  .phone-canvas-scroll {
    flex: 1;
    overflow-y: auto;
    overflow-x: hidden;
    background: #ffffff;
    position: relative;
  }

  .phone-canvas {
    width: 323px;
    height: 540px;
    position: relative;
    background: #ffffff;
    margin: 0 auto;
  }

  .phone-home-indicator-bar {
    height: 16px;
    background: #ffffff;
    display: flex;
    align-items: center;
    justify-content: center;
    border-top: 1px solid #f8fafc;
  }

  .phone-home-pill {
    width: 110px;
    height: 4px;
    background: #94a3b8;
    border-radius: 2px;
  }

  /* Visual Elements */
  .pbi-visual {
    position: absolute;
    background: var(--card-bg);
    border: 1px solid var(--card-border);
    border-radius: 8px;
    color: #111111;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    cursor: pointer;
    transition: box-shadow 0.15s ease, border-color 0.15s ease;
  }

  .pbi-visual:hover {
    border-color: var(--accent-blue) !important;
    box-shadow: 0 0 0 2px rgba(0, 120, 212, 0.25);
  }

  .pbi-visual.selected-visual {
    border-color: var(--accent-blue) !important;
    box-shadow: 0 0 0 3px rgba(0, 120, 212, 0.45);
  }

  .pbi-visual-group {
    position: absolute;
    border: 1px dashed rgba(0, 120, 212, 0.35);
    border-radius: 6px;
    background: rgba(0, 120, 212, 0.015);
    pointer-events: none;
  }

  .group-badge {
    position: absolute;
    top: -10px;
    right: 10px;
    background: #eef6fc;
    color: #005a9e;
    border: 1px solid #b3d6fc;
    font-size: 10px;
    font-weight: 600;
    padding: 1px 6px;
    border-radius: 4px;
    pointer-events: auto;
    cursor: pointer;
  }

  .visual-body {
    flex: 1;
    padding: 12px 16px;
    display: flex;
    flex-direction: column;
    justify-content: flex-start;
    overflow: hidden;
    width: 100%;
    height: 100%;
  }

  .visual-header-row {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 8px;
    margin-bottom: 6px;
    flex-shrink: 0;
  }

  .visual-title {
    font-size: 16px;
    font-weight: 700;
    color: #111111;
    line-height: 1.25;
  }

  .visual-subtitle {
    font-size: 12px;
    color: #5d5c60;
    margin-top: 2px;
  }

  .visual-filter-pill {
    background: #f0eef8;
    color: #334155;
    border: 1px solid #d8d4ec;
    font-size: 11px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 4px;
    white-space: nowrap;
  }

  .textbox-body {
    justify-content: flex-start;
    overflow-y: auto;
    line-height: 1.45;
    padding: 12px 16px;
  }

  .textbox-body p { margin-bottom: 8px; }

  /* Card Visuals */
  .cards-grid {
    display: grid;
    gap: 10px;
    width: 100%;
    height: 100%;
    align-items: stretch;
  }

  .kpi-card-tile {
    border-radius: 8px;
    padding: 14px 18px;
    display: flex;
    flex-direction: column;
    justify-content: center;
    transition: all 0.15s ease;
    position: relative;
    overflow: hidden;
  }

  .kpi-card-value {
    font-size: 34px;
    font-weight: 700;
    line-height: 1.15;
    letter-spacing: -0.5px;
  }

  .kpi-card-label {
    font-size: 13px;
    margin-top: 5px;
    font-weight: 600;
  }

  /* Slicers */
  .slicer-wrapper {
    display: flex;
    flex-direction: column;
    width: 100%;
    height: 100%;
    justify-content: center;
  }

  .slicer-header {
    font-size: 11px;
    font-weight: 600;
    color: #605e5c;
    margin-bottom: 4px;
  }

  .slicer-pills {
    display: flex;
    gap: 5px;
    width: 100%;
    height: 100%;
    align-items: center;
  }

  .slicer-pill {
    flex: 1;
    text-align: center;
    padding: 6px 10px;
    background: #f3f2f1;
    border: 1px solid #8a8886;
    border-radius: 4px;
    font-size: 11px;
    font-weight: 600;
    color: #323130;
    user-select: none;
    transition: all 0.15s ease;
  }

  .slicer-pill:hover {
    border-color: #323130;
    background: #edebe9;
  }

  .slicer-pill.active-pill {
    background: #252423;
    color: #ffffff;
    border-color: #252423;
  }

  /* Matrix & Table Grids */
  .matrix-scroll-wrap {
    flex: 1;
    overflow: auto;
    border: 1px solid #e6e6e6;
    border-radius: 6px;
  }

  .pbi-matrix-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 12px;
    color: #111111;
  }

  .pbi-matrix-table th {
    background: #f8fafc;
    color: #111111;
    font-weight: 700;
    padding: 6px 8px;
    border-bottom: 1.5px solid #cbd5e1;
    position: sticky;
    top: 0;
    z-index: 2;
    text-align: center;
  }

  .pbi-matrix-table th.row-hdr {
    text-align: left;
  }

  .pbi-matrix-table td {
    padding: 5px 8px;
    border-bottom: 1px solid #f1f5f9;
    text-align: center;
  }

  .pbi-matrix-table td.row-hdr-cell {
    text-align: left;
    font-weight: 600;
    color: #334155;
    background: #fcfcfd;
    border-right: 1px solid #f1f5f9;
    white-space: nowrap;
  }

  .pbi-matrix-table tfoot td {
    background: #f8fafc;
    font-weight: 700;
    border-top: 1.5px solid #cbd5e1;
    position: sticky;
    bottom: 0;
  }

  /* Sidebar Inspector */
  .sidebar {
    width: 330px;
    background: #202124;
    border-left: 1px solid var(--border-color);
    display: flex;
    flex-direction: column;
    z-index: 100;
    overflow-y: auto;
  }

  .sidebar-header {
    padding: 12px 16px;
    border-bottom: 1px solid var(--border-color);
    background: #25262a;
  }

  .sidebar-title {
    font-size: 13px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.6px;
    color: var(--primary);
  }

  .sidebar-content {
    padding: 14px 16px;
    display: flex;
    flex-direction: column;
    gap: 12px;
    font-size: 12px;
  }

  .prop-group {
    display: flex;
    flex-direction: column;
    gap: 4px;
  }

  .prop-label {
    font-size: 10px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    color: var(--text-muted);
    font-weight: 700;
  }

  .prop-val {
    font-family: "Consolas", monospace;
    font-size: 11px;
    color: #e4e6eb;
    background: #18191c;
    padding: 6px 8px;
    border-radius: 4px;
    border: 1px solid #313238;
    word-break: break-word;
  }

  .code-block {
    background: #121315;
    padding: 8px;
    border-radius: 4px;
    font-family: "Consolas", monospace;
    font-size: 10px;
    color: #9cdcfe;
    overflow-x: auto;
    max-height: 240px;
  }

  .mobile-action-btn {
    background: #1e293b;
    border: 1px solid rgba(255, 255, 255, 0.15);
    color: #edf2f7;
    font-size: 11px;
    font-weight: 600;
    padding: 3px 8px;
    border-radius: 5px;
    cursor: pointer;
    transition: all 0.15s ease;
  }
  .mobile-action-btn:hover {
    background: var(--accent-blue);
    border-color: var(--accent-blue);
    color: #ffffff;
  }

  /* Export Mobile Modal */
  .export-modal-backdrop {
    display: none;
    position: fixed;
    top: 0; left: 0; right: 0; bottom: 0;
    background: rgba(0, 0, 0, 0.75);
    backdrop-filter: blur(4px);
    z-index: 1000;
    align-items: center;
    justify-content: center;
  }
  .export-modal-backdrop.open { display: flex; }
  .export-modal-box {
    background: #1e1e24;
    border: 1px solid #334155;
    border-radius: 12px;
    width: 640px;
    max-width: 90vw;
    max-height: 85vh;
    display: flex;
    flex-direction: column;
    padding: 18px;
    box-shadow: 0 20px 48px rgba(0,0,0,0.6);
  }
  .export-modal-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 8px;
  }
  .export-modal-title {
    font-size: 15px;
    font-weight: 700;
    color: #f8fafc;
  }
  .export-close-btn {
    background: transparent;
    border: none;
    color: #94a3b8;
    font-size: 20px;
    cursor: pointer;
    line-height: 1;
  }
  .export-close-btn:hover { color: #ffffff; }
  .export-modal-sub {
    font-size: 12px;
    color: #94a3b8;
    margin-bottom: 12px;
  }
  .export-textarea {
    flex: 1;
    min-height: 320px;
    background: #0f172a;
    border: 1px solid #334155;
    border-radius: 8px;
    color: #38bdf8;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 11px;
    padding: 12px;
    resize: none;
    outline: none;
  }
  .export-modal-footer {
    display: flex;
    justify-content: flex-end;
    align-items: center;
    gap: 10px;
    margin-top: 14px;
  }
  .export-btn-action {
    background: var(--accent-blue);
    border: none;
    color: #ffffff;
    font-size: 12px;
    font-weight: 600;
    padding: 7px 14px;
    border-radius: 6px;
    cursor: pointer;
    transition: opacity 0.15s ease;
  }
  .export-btn-action:hover { opacity: 0.9; }
  .export-btn-action.download { background: var(--accent-green); }
  .export-btn-action.secondary { background: #334155; }
</style>
</head>
<body>

<header>
  <div class="header-left">
    <div class="logo-badge">PBIR MOCKUP</div>
    <div class="header-title">__REPORT_TITLE__</div>
    <div class="nav-tabs" id="navTabs"></div>
    <div class="theme-pill" id="themePill"></div>
  </div>
  <div class="header-controls">
    <div class="view-mode-group">
      <button class="btn-mode active" id="btnModeSplit" onclick="setViewMode('split')">Split (2/3 Desktop + 1/3 Mobile)</button>
      <button class="btn-mode" id="btnModeDesktop" onclick="setViewMode('desktop')">Desktop (16:9)</button>
      <button class="btn-mode" id="btnModeMobile" onclick="setViewMode('mobile')">Mobile Only</button>
    </div>
    <span style="font-size: 11px; color: var(--text-muted); margin-left: 6px;">Zoom:</span>
    <select class="zoom-select" id="zoomSelect" onchange="applyZoom(this.value)">
      <option value="fit" selected>Fit Window</option>
      <option value="0.5">50%</option>
      <option value="0.65">65%</option>
      <option value="0.75">75%</option>
      <option value="1">100%</option>
    </select>
  </div>
</header>

<!-- Dynamic Page Filter & Cross-Filter Bar -->
<div class="master-slicer-bar" id="masterSlicerBar">
  <div class="slicer-groups-container" id="slicerGroupsContainer"></div>
  <div id="pageFilterBadgesWrap" style="font-size: 11px; color: var(--text-muted); white-space: nowrap;"></div>
</div>

<!-- Main Workspace -->
<div class="workspace" id="mainWorkspace">
  <!-- Left 2/3: Desktop Viewport -->
  <div class="desktop-section" id="desktopSection">
    <div class="section-header-badge">
      <span id="desktopHeaderTitle">Desktop Canvas (16:9 Aspect Ratio · 1920 × 1080)</span>
      <span id="desktopStatusBadge" style="opacity: 0.8;">Full Layout</span>
    </div>
    <div class="desktop-scroll-area" id="desktopScrollArea">
      <div class="pbi-canvas" id="canvas"></div>
    </div>
  </div>

  <!-- Right 1/3: Mobile Viewport -->
  <div class="mobile-section" id="mobileSection">
    <div class="section-header-badge" style="background: rgba(17,141,255,0.06); display:flex; justify-content:space-between; align-items:center;">
      <span style="color: var(--accent-blue); font-weight:700;">Mobile Layout (Phone Canvas · 323px)</span>
      <div style="display:flex; align-items:center; gap:8px;">
        <span id="mobileStatusBadge" style="opacity: 0.85;">mobile.json Layout</span>
        <button class="mobile-action-btn" id="btnExportPageMobile" onclick="exportCurrentPageMobileJson()" title="Export all visualContainerMobileState JSON files for this page">Export Layout</button>
      </div>
    </div>
    <div class="mobile-scroll-area">
      <div class="smartphone-chassis">
        <div class="phone-speaker-notch"><div class="phone-speaker-pill"></div></div>
        <div class="phone-status-bar"><span>9:41</span><span>●●● 5G 🔋</span></div>
        <div class="phone-canvas-scroll">
          <div class="phone-canvas" id="mobileCanvas"></div>
        </div>
        <div class="phone-home-indicator-bar"><div class="phone-home-pill"></div></div>
      </div>
    </div>
  </div>

  <!-- Sidebar Visual Inspector -->
  <div class="sidebar" id="sidebar">
    <div class="sidebar-header">
      <div class="sidebar-title" id="sideTitle">Visual Inspector</div>
    </div>
    <div class="sidebar-content" id="sideContent">
      <p style="color: var(--text-muted);">Click on any visual in the Desktop or Mobile view to inspect its PBIR coordinates, projected fields, evaluated values, and formatting JSON.</p>
    </div>
  </div>
</div>

<!-- Modal for Mobile JSON Export -->
<div class="export-modal-backdrop" id="exportMobileModal" onclick="closeMobileExportModal(event)">
  <div class="export-modal-box" onclick="event.stopPropagation()">
    <div class="export-modal-header">
      <span class="export-modal-title" id="exportModalTitle">Export Mobile Layout</span>
      <button class="export-close-btn" onclick="closeMobileExportModal()">×</button>
    </div>
    <div class="export-modal-sub" id="exportModalSub">
      PBIR visual container mobile states for active page:
    </div>
    <textarea class="export-textarea" id="exportMobileTextarea" readonly spellcheck="false"></textarea>
    <div class="export-modal-footer">
      <span id="exportCopyNotice" style="font-size: 11px; color: var(--accent-green); display: none; font-weight: 600;">✓ Copied to clipboard!</span>
      <button class="export-btn-action" onclick="copyMobileExportText()">Copy JSON</button>
      <button class="export-btn-action download" onclick="downloadMobileExportJson()">Download JSON</button>
      <button class="export-btn-action secondary" onclick="closeMobileExportModal()">Close</button>
    </div>
  </div>
</div>

<script>
  const reportPages = __PAGES_JSON__;
  const reportTheme = __THEME_JSON__;
  let activePageIndex = 0;
  let currentViewMode = 'split';
  let pageFilterStates = {}; // pageIndex -> stateKey ('__ALL__' or 'Entity.Prop=Val')

  function escHtml(val) {
    return String(val ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function bindFilterClicks(root) {
    root.querySelectorAll('[data-filter-key]').forEach(node => {
      node.addEventListener('click', (e) => {
        e.stopPropagation();
        setPageFilterState(node.getAttribute('data-filter-key'));
      });
    });
  }

  function init() {
    const activeIdx = reportPages.findIndex(p => p.isActive);
    if (activeIdx >= 0) activePageIndex = activeIdx;
    reportPages.forEach((p, idx) => {
      pageFilterStates[idx] = p.initialStateKey || '__ALL__';
    });
    renderThemeBadge();
    renderTabs();
    // Default to split mode since mobile layout is available for all pages
    setViewMode('split');
    loadPage(activePageIndex);
    window.addEventListener('resize', autoFit);
  }

  function renderThemeBadge() {
    const pill = document.getElementById('themePill');
    if (!pill) return;
    const tName = reportTheme.customThemeName || reportTheme.name || 'Default';
    const swatches = (reportTheme.dataColors || []).slice(0, 6).map(
      c => `<span class="theme-swatch-dot" style="background:${escHtml(c)};" title="${escHtml(c)}"></span>`
    ).join('');
    pill.innerHTML = `<span>Theme: <strong style="color:#e4e6eb;">${escHtml(tName)}</strong></span><div class="theme-swatches">${swatches}</div>`;
  }

  function renderTabs() {
    const nav = document.getElementById('navTabs');
    nav.innerHTML = '';
    reportPages.forEach((p, idx) => {
      const btn = document.createElement('button');
      btn.className = `tab-btn ${idx === activePageIndex ? 'active' : ''}`;
      btn.innerText = p.displayName;
      btn.onclick = () => {
        activePageIndex = idx;
        renderTabs();
        loadPage(idx);
      };
      nav.appendChild(btn);
    });
  }

  function setViewMode(mode) {
    currentViewMode = mode;
    document.getElementById('btnModeSplit').classList.toggle('active', mode === 'split');
    document.getElementById('btnModeDesktop').classList.toggle('active', mode === 'desktop');
    document.getElementById('btnModeMobile').classList.toggle('active', mode === 'mobile');

    const deskSec = document.getElementById('desktopSection');
    const mobSec = document.getElementById('mobileSection');

    if (mode === 'split') {
      deskSec.style.display = 'flex';
      deskSec.style.flex = '2';
      deskSec.style.width = '66.666%';
      mobSec.style.display = 'flex';
      mobSec.style.flex = '1';
      mobSec.style.width = '33.333%';
    } else if (mode === 'desktop') {
      deskSec.style.display = 'flex';
      deskSec.style.flex = '1';
      deskSec.style.width = '100%';
      mobSec.style.display = 'none';
    } else if (mode === 'mobile') {
      deskSec.style.display = 'none';
      mobSec.style.display = 'flex';
      mobSec.style.flex = '1';
      mobSec.style.width = '100%';
    }
    autoFit();
  }

  function setPageFilterState(stateKey) {
    const current = pageFilterStates[activePageIndex] || '__ALL__';
    const page = reportPages[activePageIndex];
    // Toggle back to __ALL__ if clicking an active cross-filter pill
    if (current === stateKey && stateKey !== '__ALL__') {
      const isSlicerDim = (page.interactiveDims || []).some(
        d => d.isSlicer && !d.allowAll && stateKey.startsWith(d.key + '=')
      );
      if (!isSlicerDim) {
        pageFilterStates[activePageIndex] = '__ALL__';
      }
    } else {
      pageFilterStates[activePageIndex] = stateKey;
    }
    renderTopFilterBar();
    renderCurrentPageVisuals();
  }

  function renderTopFilterBar() {
    const page = reportPages[activePageIndex];
    const container = document.getElementById('slicerGroupsContainer');
    const badgesWrap = document.getElementById('pageFilterBadgesWrap');
    container.innerHTML = '';

    const activeState = pageFilterStates[activePageIndex] || '__ALL__';
    const dims = page.interactiveDims || [];

    if (dims.length === 0) {
      container.innerHTML = `<div class="slicer-label-wrap"><span class="slicer-badge">PAGE INTERACTIONS</span><span>Click any visual to inspect PBIR properties</span></div>`;
    } else {
      // Reset / All button if non-slicer cross-filters are present
      const hasCrossFilters = dims.some(d => d.allowAll);
      if (hasCrossFilters) {
        const allBtn = document.createElement('button');
        allBtn.className = `master-pill ${activeState === '__ALL__' ? 'active' : ''}`;
        allBtn.innerText = 'All (Unfiltered)';
        allBtn.onclick = () => setPageFilterState('__ALL__');
        container.appendChild(allBtn);
      }

      dims.forEach(dim => {
        const grp = document.createElement('div');
        grp.className = 'slicer-dim-group';

        const lbl = document.createElement('div');
        lbl.className = 'slicer-label-wrap';
        lbl.innerHTML = `<span class="slicer-badge">${dim.isSlicer ? 'SLICER' : 'CROSS-FILTER'}</span><span>${escHtml(dim.label)}:</span>`;
        grp.appendChild(lbl);

        const row = document.createElement('div');
        row.className = 'master-pills-row';

        dim.options.forEach(opt => {
          const skey = `${dim.entity}.${dim.prop}=${opt}`;
          const btn = document.createElement('button');
          btn.className = `master-pill ${activeState === skey ? 'active' : ''}`;
          btn.innerText = opt;
          btn.onclick = () => setPageFilterState(skey);
          row.appendChild(btn);
        });

        grp.appendChild(row);
        container.appendChild(grp);
      });
    }

    const pBadges = page.filterBadges || [];
    const activeBadgeText = activeState === '__ALL__' ? 'Showing All Data' : `Active Filter: ${activeState}`;
    badgesWrap.innerHTML = `<span style="color: var(--primary); font-weight: 600;">${escHtml(activeBadgeText)}</span>`
      + (pBadges.length ? ` <span style="margin-left:8px; opacity:0.8;">| Page Filter: ${pBadges.map(escHtml).join(', ')}</span>` : '');
  }

  function loadPage(pageIdx) {
    activePageIndex = pageIdx;
    renderTopFilterBar();
    renderCurrentPageVisuals();
    autoFit();
  }

  function renderCurrentPageVisuals() {
    const page = reportPages[activePageIndex];
    const stateKey = pageFilterStates[activePageIndex] || '__ALL__';

    const deskCanvas = document.getElementById('canvas');
    deskCanvas.innerHTML = '';
    deskCanvas.style.width = (page.width || 1920) + 'px';
    deskCanvas.style.height = (page.height || 1080) + 'px';
    deskCanvas.style.backgroundColor = page.pageBackground || '#FFFFFF';

    document.getElementById('desktopHeaderTitle').innerText =
      `Desktop Canvas (${page.displayName} · ${page.width || 1920} × ${page.height || 1080} · BG ${page.pageBackground || '#FFFFFF'})`;

    page.visuals.forEach(v => {
      const el = createVisualElement(v, page, stateKey, false);
      if (el) deskCanvas.appendChild(el);
    });

    const mobCanvas = document.getElementById('mobileCanvas');
    mobCanvas.innerHTML = '';
    const mobileVisuals = page.visuals.filter(v => v.visualType !== 'visualGroup');
    let maxBottom = 540;
    mobileVisuals.forEach(v => {
      const el = createVisualElement(v, page, stateKey, true);
      if (el) {
        mobCanvas.appendChild(el);
        const mpos = ((v.effectiveMobile || v.mobile || v.syntheticMobile)?.position || {});
        const bottom = (mpos.y || 0) + (mpos.height || 0);
        if (bottom > maxBottom) maxBottom = bottom;
      }
    });
    mobCanvas.style.height = (maxBottom + 20) + 'px';

    document.getElementById('desktopStatusBadge').innerText = `${page.visuals.length} Visuals`;

    const isAuth = page.mobileLayoutType === 'authored';
    const authCount = page.mobileAuthoredCount || 0;
    const badgeHtml = isAuth
      ? `<span style="color:#38bdf8; font-weight:700;">● ${authCount} Authored mobile.json</span>`
      : `<span style="color:#f2c811; font-weight:700;">✦ ${mobileVisuals.length} Synthesized (323px)</span>`;
    document.getElementById('mobileStatusBadge').innerHTML = badgeHtml;
  }

  function createVisualElement(v, page, stateKey, isMobile = false) {
    const pos = isMobile ? ((v.effectiveMobile || v.mobile || v.syntheticMobile)?.position || {}) : (v.position || {});

    if (v.visualType === 'visualGroup') {
      if (isMobile) return null;
      const grp = document.createElement('div');
      grp.className = 'pbi-visual-group';
      grp.style.left = (pos.x || 0) + 'px';
      grp.style.top = (pos.y || 0) + 'px';
      grp.style.width = (pos.width || 100) + 'px';
      grp.style.height = (pos.height || 100) + 'px';
      grp.style.zIndex = 1;

      const badge = document.createElement('div');
      badge.className = 'group-badge';
      badge.innerText = v.visualGroup?.displayName || 'Visual Group';
      badge.onclick = (e) => {
        e.stopPropagation();
        inspectVisual(v, page, stateKey, false);
      };
      grp.appendChild(badge);
      return grp;
    }

    const rData = (v.renderedStates && (v.renderedStates[stateKey] || v.renderedStates['__ALL__'])) || {};
    const cStyle = rData.containerStyle || {};

    const el = document.createElement('div');
    el.className = 'pbi-visual';
    el.style.left = (pos.x || 0) + 'px';
    el.style.top = (pos.y || 0) + 'px';
    el.style.width = (isMobile ? Math.min(pos.width || 323, 323) : (pos.width || 100)) + 'px';
    el.style.height = (pos.height || 100) + 'px';
    el.style.zIndex = (pos.z || 1) + 10;
    if (cStyle.bgColor) el.style.backgroundColor = cStyle.bgColor;
    if (cStyle.borderColor) el.style.borderColor = cStyle.borderColor;
    if (cStyle.borderRadius !== undefined) el.style.borderRadius = cStyle.borderRadius + 'px';

    el.onclick = (e) => {
      e.stopPropagation();
      document.querySelectorAll('.pbi-visual').forEach(node => node.classList.remove('selected-visual'));
      el.classList.add('selected-visual');
      inspectVisual(v, page, stateKey, isMobile);
    };

    const body = document.createElement('div');
    body.className = 'visual-body';
    if (isMobile) {
      body.style.padding = '8px 10px';
    }

    // 1. Textbox
    if (v.visualType === 'textbox') {
      body.className += ' textbox-body';
      if (isMobile) body.style.padding = '8px 10px';
      const paragraphs = v.objects?.general?.[0]?.properties?.paragraphs || [];
      paragraphs.forEach(p => {
        const textRuns = p.textRuns || [];
        const pTag = document.createElement('p');
        textRuns.forEach(tr => {
          const span = document.createElement('span');
          span.innerText = tr.value;
          if (tr.textStyle?.fontWeight === 'bold') span.style.fontWeight = 'bold';
          if (tr.textStyle?.textDecoration === 'underline') span.style.textDecoration = 'underline';
          if (tr.textStyle?.fontSize) span.style.fontSize = isMobile ? '10pt' : tr.textStyle.fontSize;
          pTag.appendChild(span);
        });
        body.appendChild(pTag);
      });
      el.appendChild(body);
      return el;
    }

    // 2. Slicer / Advanced Slicer
    if (v.visualType === 'slicer' || v.visualType === 'advancedSlicerVisual') {
      const wrapper = document.createElement('div');
      wrapper.className = 'slicer-wrapper';
      if (isMobile) wrapper.style.padding = '2px 4px';

      const hdr = document.createElement('div');
      hdr.className = 'slicer-header';
      hdr.innerText = rData.header || 'Slicer';
      if (isMobile) hdr.style.fontSize = '10px';
      wrapper.appendChild(hdr);

      const pills = document.createElement('div');
      pills.className = 'slicer-pills';
      if (isMobile) {
        pills.style.flexWrap = 'wrap';
        pills.style.gap = '4px';
      }

      (rData.options || []).forEach(opt => {
        const skey = `${rData.entity}.${rData.prop}=${opt}`;
        const pill = document.createElement('div');
        pill.className = `slicer-pill ${stateKey === skey ? 'active-pill' : ''}`;
        pill.innerText = opt;
        if (isMobile) {
          pill.style.padding = '4px 8px';
          pill.style.fontSize = '10px';
          pill.style.flex = 'initial';
        }
        pill.onclick = (e) => {
          e.stopPropagation();
          setPageFilterState(skey);
        };
        pills.appendChild(pill);
      });

      wrapper.appendChild(pills);
      body.appendChild(wrapper);
      el.appendChild(body);
      return el;
    }

    // 3. Card Visual
    if (v.visualType === 'cardVisual') {
      let showLabel = true;
      const mObj = isMobile ? (v.mobile?.objects || v.effectiveMobile?.objects) : v.objects;
      if (isMobile && mObj?.label) {
        const lblShow = mObj.label[0]?.properties?.show?.expr?.Literal?.Value;
        if (lblShow === 'false') showLabel = false;
      }

      const tiles = rData.tiles || [];
      const isVertical = rData.orientation === 'vertical';
      const grid = document.createElement('div');
      grid.className = 'cards-grid';
      if (isMobile) {
        if (tiles.length <= 1) {
          grid.style.gridTemplateColumns = '1fr';
        } else if (tiles.length === 2) {
          grid.style.gridTemplateColumns = 'repeat(2, 1fr)';
        } else {
          grid.style.gridTemplateColumns = 'repeat(2, 1fr)';
          grid.style.gridTemplateRows = 'repeat(2, 1fr)';
        }
        grid.style.gap = '6px';
      } else {
        grid.style.gridTemplateColumns = isVertical ? '1fr' : `repeat(${Math.max(tiles.length, 1)}, 1fr)`;
        if (isVertical) {
          grid.style.gridTemplateRows = `repeat(${Math.max(tiles.length, 1)}, 1fr)`;
        }
        grid.style.gap = '12px';
      }

      tiles.forEach(t => {
        const item = document.createElement('div');
        item.className = 'kpi-card-tile';
        item.style.backgroundColor = t.bgColor || '#FFFFFF';
        if (isMobile) item.style.padding = '8px 10px';
        const isLightBg = (t.bgColor || '#FFFFFF').toUpperCase() === '#FFFFFF';
        if (isLightBg) {
          item.style.border = '1px solid #e6e6e6';
          item.style.borderLeft = `4px solid ${t.accentColor || '#27A481'}`;
          item.style.boxShadow = '0 1px 3px rgba(0,0,0,0.05)';
        } else {
          item.style.boxShadow = '0 2px 6px rgba(0,0,0,0.12)';
          item.style.alignItems = 'center';
          item.style.textAlign = 'center';
        }

        if (t.filterEntity && t.filterProp && t.filterValue) {
          const tKey = `${t.filterEntity}.${t.filterProp}=${t.filterValue}`;
          item.onclick = (e) => {
            e.stopPropagation();
            setPageFilterState(tKey);
            inspectVisual(v, page, pageFilterStates[activePageIndex], isMobile);
          };
        }

        const valDiv = document.createElement('div');
        valDiv.className = 'kpi-card-value';
        const strVal = String(t.formattedValue || '');
        valDiv.style.fontSize = isMobile ? '20px' : (strVal.length > 24 ? '14px' : (strVal.length > 10 ? '32px' : '38px'));
        valDiv.style.color = t.textColor || '#111111';
        valDiv.innerText = strVal;
        item.appendChild(valDiv);

        if (showLabel) {
          const lblDiv = document.createElement('div');
          lblDiv.className = 'kpi-card-label';
          lblDiv.style.color = t.labelColor || '#5D5C60';
          lblDiv.style.fontSize = isMobile ? '10px' : '14px';
          lblDiv.innerText = t.label || '';
          item.appendChild(lblDiv);
        }

        grid.appendChild(item);
      });

      body.appendChild(grid);
      el.appendChild(body);
      return el;
    }

    // 4. Gauge Visual
    if (v.visualType === 'gauge') {
      const val = rData.value || 0;
      const minV = rData.min || 0;
      const maxV = Math.max(rData.max || 100, val, rData.target || 0, 1);
      const tgt = rData.target;

      const ratio = Math.max(0, Math.min(1, (val - minV) / (maxV - minV)));
      const tgtRatio = tgt !== null && tgt !== undefined ? Math.max(0, Math.min(1, (tgt - minV) / (maxV - minV))) : null;

      const cx = 200, cy = 165, r = 120;
      const arcLen = Math.PI * r;
      const filledLen = ratio * arcLen;

      let targetMarkerSvg = '';
      if (tgtRatio !== null) {
        const angleRad = Math.PI * (1 - tgtRatio);
        const rInner = r - 24;
        const rOuter = r + 24;
        const x1 = (cx + rInner * Math.cos(angleRad)).toFixed(1);
        const y1 = (cy - rInner * Math.sin(angleRad)).toFixed(1);
        const x2 = (cx + rOuter * Math.cos(angleRad)).toFixed(1);
        const y2 = (cy - rOuter * Math.sin(angleRad)).toFixed(1);
        const tx = (cx + (rOuter + 22) * Math.cos(angleRad)).toFixed(1);
        const ty = (cy - (rOuter + 14) * Math.sin(angleRad)).toFixed(1);
        targetMarkerSvg = `
          <line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${escHtml(rData.targetColor || '#111111')}" stroke-width="3.5" stroke-linecap="round"/>
          <text x="${tx}" y="${ty}" font-size="15" font-weight="700" fill="${escHtml(rData.targetColor || '#111111')}" text-anchor="middle">${escHtml(rData.formattedTarget)}</text>
        `;
      }

      body.innerHTML = `
        <div class="visual-header-row">
          <div>
            <div class="visual-title" style="font-size:${isMobile ? '13px' : '16px'};">${escHtml(rData.title || 'Gauge')}</div>
          </div>
          <span class="visual-filter-pill">gauge</span>
        </div>
        <div style="flex:1; display:flex; flex-direction:column; align-items:center; justify-content:center; width:100%;">
          <svg viewBox="0 0 400 220" style="width:100%; max-height:${isMobile ? '72%' : '82%'};">
            <path d="M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${cx + r} ${cy}"
                  fill="none" stroke="${escHtml(rData.trackColor || '#E6E6E6')}" stroke-width="32" stroke-linecap="butt"/>
            <path d="M ${cx - r} ${cy} A ${r} ${r} 0 0 1 ${cx + r} ${cy}"
                  fill="none" stroke="${escHtml(rData.arcColor || '#27A481')}" stroke-width="32" stroke-linecap="butt"
                  stroke-dasharray="${filledLen.toFixed(1)} ${arcLen.toFixed(1)}"/>
            ${targetMarkerSvg}
            <text x="${cx}" y="${cy - 12}" font-size="${isMobile ? '38' : '34'}" font-weight="800" fill="#111111" text-anchor="middle">${escHtml(rData.formattedValue)}</text>
            <text x="${cx - r}" y="${cy + 24}" font-size="14" font-weight="700" fill="#5D5C60" text-anchor="middle">${escHtml(rData.formattedMin)}</text>
            <text x="${cx + r}" y="${cy + 24}" font-size="14" font-weight="700" fill="#5D5C60" text-anchor="middle">${escHtml(rData.formattedMax)}</text>
          </svg>
          <div style="display:flex; gap:${isMobile ? '8px' : '18px'}; font-size:${isMobile ? '10px' : '12px'}; color:#5D5C60; margin-top:2px; font-weight:600; flex-wrap:wrap; justify-content:center;">
            <span><span style="display:inline-block;width:8px;height:8px;background:${escHtml(rData.arcColor || '#27A481')};border-radius:2px;margin-right:4px;"></span>${escHtml(rData.valueLabel)}: <strong>${escHtml(rData.formattedValue)}</strong></span>
            ${rData.formattedTarget ? `<span><span style="display:inline-block;width:8px;height:3px;background:${escHtml(rData.targetColor || '#111')};vertical-align:middle;margin-right:4px;"></span>${escHtml(rData.targetLabel)}: <strong>${escHtml(rData.formattedTarget)}</strong></span>` : ''}
            <span><span style="display:inline-block;width:8px;height:8px;background:${escHtml(rData.trackColor || '#E6E6E6')};border-radius:2px;margin-right:4px;"></span>${escHtml(rData.maxLabel)}: <strong>${escHtml(rData.formattedMax)}</strong></span>
          </div>
        </div>
      `;
      el.appendChild(body);
      return el;
    }

    // 5. Donut / Pie Chart
    if (v.visualType === 'donutChart' || v.visualType === 'pieChart') {
      const items = rData.items || [];
      const total = items.reduce((s, it) => s + (it.values?.[0] || 0), 0);

      const hdrHtml = `
        <div class="visual-header-row">
          <div>
            <div class="visual-title" style="font-size:${isMobile ? '13px' : '16px'};">${escHtml(rData.title || 'Donut Chart')}</div>
            ${rData.subTitle ? `<div class="visual-subtitle" style="font-size:${isMobile ? '10px' : '12px'};">${escHtml(rData.subTitle)}</div>` : ''}
          </div>
        </div>
      `;

      const svgSize = isMobile ? 100 : 150;
      let accumPct = 0;
      const circlesHtml = items.map(it => {
        const val = it.values?.[0] || 0;
        const pct = total > 0 ? (val / total) * 100 : 0;
        const cKey = `${rData.categoryEntity}.${rData.categoryProp}=${it.category}`;
        const isDimmed = stateKey.startsWith(`${rData.categoryEntity}.${rData.categoryProp}=`) && stateKey !== cKey;
        const dash = `${pct} ${100 - pct}`;
        const offset = 100 - accumPct + 25;
        accumPct += pct;
        return `<circle cx="21" cy="21" r="15.9155" fill="transparent" stroke="${escHtml(it.color)}"
                  stroke-width="${v.visualType === 'pieChart' ? '31.8' : '6.5'}"
                  stroke-dasharray="${dash}" stroke-dashoffset="${offset}"
                  style="opacity:${isDimmed ? 0.35 : 1}; cursor:pointer;"
                  data-filter-key="${escHtml(cKey)}"/>`;
      }).join('');

      const legendHtml = items.map(it => {
        const val = it.values?.[0] || 0;
        const pctStr = total > 0 ? Math.round((val / total) * 100) + '%' : '0%';
        const cKey = `${rData.categoryEntity}.${rData.categoryProp}=${it.category}`;
        return `
          <div style="display:flex; align-items:center; gap:6px; font-size:${isMobile ? '10px' : '12px'}; color:#252423; cursor:pointer; padding:2px 0;"
               data-filter-key="${escHtml(cKey)}">
            <span style="width:8px; height:8px; border-radius:50%; background:${escHtml(it.color)}; flex-shrink:0;"></span>
            <span><strong>${escHtml(it.category)}</strong>: ${escHtml(it.formattedValues?.[0] || val)} (${pctStr})</span>
          </div>
        `;
      }).join('');

      body.innerHTML = `
        ${hdrHtml}
        <div style="flex:1; display:flex; flex-direction:${isMobile ? 'column' : 'row'}; align-items:center; justify-content:center; gap:${isMobile ? '6px' : '22px'};">
          <svg width="${svgSize}" height="${svgSize}" viewBox="0 0 42 42">${circlesHtml}</svg>
          <div style="display:flex; flex-direction:${isMobile ? 'row' : 'column'}; flex-wrap:wrap; justify-content:center; gap:${isMobile ? '4px 10px' : '4px'};">${legendHtml}</div>
        </div>
      `;
      bindFilterClicks(body);
      el.appendChild(body);
      return el;
    }

    // 6. Clustered Bar Chart (Horizontal Bars)
    if (v.visualType === 'clusteredBarChart' || v.visualType === 'stackedBarChart' || v.visualType === 'stackedRankingChart') {
      const items = rData.items || [];
      const maxVal = Math.max(...items.map(it => it.values?.[0] || 0), 1);
      const colW = isMobile ? '85px 1fr 55px' : '150px 1fr 90px';
      const barH = isMobile ? '22px' : '36px';
      const catFSize = isMobile ? '11px' : '15px';
      const valFSize = isMobile ? '12px' : '17px';

      const rowsHtml = items.map((it, idx) => {
        const val = it.values?.[0] || 0;
        const pctW = Math.max(2, Math.round((val / maxVal) * 100));
        const cKey = `${rData.categoryEntity}.${rData.categoryProp}=${it.category}`;
        const isDimmed = stateKey.startsWith(`${rData.categoryEntity}.${rData.categoryProp}=`) && stateKey !== cKey;
        return `
          <div style="display:grid; grid-template-columns: ${colW}; align-items:center; gap:${isMobile ? '6px' : '12px'}; opacity:${isDimmed ? 0.38 : 1}; cursor:pointer; padding:${isMobile ? '3px 2px' : '6px 4px'}; border-radius:6px;"
               data-filter-key="${escHtml(cKey)}"
               title="${escHtml(it.category)}: ${escHtml(it.formattedValues?.[0] || val)} (Click to cross-filter)">
            <div style="font-size:${catFSize}; font-weight:600; color:#334155; text-align:right; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${escHtml(it.category)}</div>
            <div style="background:#f1f5f9; height:${barH}; border-radius:4px; overflow:hidden; display:flex; align-items:center;">
              <div style="width:${pctW}%; height:100%; background:${escHtml(it.color)}; border-radius:4px; transition:width 0.25s ease;"></div>
            </div>
            <div style="font-size:${valFSize}; font-weight:700; color:#111111;">${escHtml(it.formattedValues?.[0] || val)}</div>
          </div>
        `;
      }).join('');

      body.innerHTML = `
        <div class="visual-header-row">
          <div>
            <div class="visual-title" style="font-size:${isMobile ? '13px' : '18px'};">${escHtml(rData.title || 'Clustered Bar Chart')}</div>
            ${rData.subTitle ? `<div class="visual-subtitle" style="font-size:${isMobile ? '10px' : '12px'};">${escHtml(rData.subTitle)}</div>` : ''}
          </div>
          <span class="visual-filter-pill">clusteredBarChart</span>
        </div>
        <div style="flex:1; display:flex; flex-direction:column; justify-content:space-evenly; width:100%; padding:${isMobile ? '4px 0' : '8px 0'};">
          ${rowsHtml || '<div style="color:#94a3b8;text-align:center;">No data for active filter</div>'}
        </div>
      `;
      bindFilterClicks(body);
      el.appendChild(body);
      return el;
    }

    // 7. Clustered Column Chart & Combo Chart (Vertical Grouped Columns)
    if (
      v.visualType === 'clusteredColumnChart' ||
      v.visualType === 'columnChart' ||
      v.visualType === 'lineClusteredColumnComboChart' ||
      v.visualType === 'lineStackedColumnComboChart'
    ) {
      const items = rData.items || [];
      const series = rData.series || [];
      let maxVal = 1;
      items.forEach(it => {
        (it.values || []).forEach(vNum => {
          if (vNum > maxVal) maxVal = vNum;
        });
      });

      const legendHtml = series.map(s => `
        <span style="display:inline-flex; align-items:center; gap:6px; font-size:${isMobile ? '11px' : '14px'}; font-weight:600; color:#252423;">
          <span style="width:10px; height:10px; border-radius:3px; background:${escHtml(s.color)}; display:inline-block;"></span>
          ${escHtml(s.name)}
        </span>
      `).join('');

      const colsHtml = items.map(it => {
        const cKey = `${rData.categoryEntity}.${rData.categoryProp}=${it.category}`;
        const isDimmed = stateKey.startsWith(`${rData.categoryEntity}.${rData.categoryProp}=`) && stateKey !== cKey;
        const tipEntries = Object.entries(it.tooltips || {}).map(([k, tv]) => `${k}: ${tv}`).join(' | ');

        const barsGroupHtml = series.map((s, sIdx) => {
          const val = it.values?.[sIdx] || 0;
          const fmtV = it.formattedValues?.[sIdx] || '';
          const hPct = Math.max(val > 0 ? 3 : 0, Math.round((val / maxVal) * 100));
          const barCol = series.length === 1 ? (it.color || s.color) : s.color;
          return `
            <div style="flex:1; height:100%; display:flex; flex-direction:column; justify-content:flex-end; align-items:center; min-width:14px;">
              ${rData.labelsShow !== false && val > 0 ? `<div style="font-size:10px; font-weight:700; color:#334155; margin-bottom:2px; white-space:nowrap;">${escHtml(fmtV)}</div>` : ''}
              <div style="width:82%; height:${hPct}%; background:${escHtml(barCol)}; border-radius:3px 3px 0 0; transition:height 0.25s ease;"
                   title="${escHtml(it.category)} · ${escHtml(s.name)}: ${escHtml(fmtV)}${tipEntries ? ' (' + escHtml(tipEntries) + ')' : ''}"></div>
            </div>
          `;
        }).join('');

        return `
          <div style="flex:1; height:100%; display:flex; flex-direction:column; align-items:center; opacity:${isDimmed ? 0.35 : 1}; cursor:pointer;"
               data-filter-key="${escHtml(cKey)}">
            <div style="flex:1; width:100%; display:flex; align-items:flex-end; justify-content:center; gap:2px; border-bottom:1.5px solid #cbd5e1; padding:0 2px;">
              ${barsGroupHtml}
            </div>
            <div style="font-size:${isMobile ? '10px' : '13px'}; font-weight:600; color:#334155; margin-top:4px; text-align:center; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; max-width:100%;">
              ${escHtml(it.category.length > 5 && items.length > 8 ? it.category.substring(0, 3) : it.category)}
            </div>
          </div>
        `;
      }).join('');

      body.innerHTML = `
        <div class="visual-header-row">
          <div>
            <div class="visual-title" style="font-size:${isMobile ? '13px' : '17px'};">${escHtml(rData.title || 'Clustered Column Chart')}</div>
          </div>
          <div style="display:flex; align-items:center; gap:${isMobile ? '8px' : '16px'}; flex-wrap:wrap;">
            ${legendHtml}
            <span class="visual-filter-pill">${escHtml(v.visualType)}</span>
          </div>
        </div>
        <div style="flex:1; width:100%; display:flex; align-items:stretch; gap:${isMobile ? '4px' : '8px'}; padding-top:${isMobile ? '6px' : '14px'};">
          ${colsHtml || '<div style="color:#94a3b8;margin:auto;">No data for active filter</div>'}
        </div>
      `;
      bindFilterClicks(body);
      el.appendChild(body);
      return el;
    }

    // 8. PivotTable (Matrix Visual)
    if (v.visualType === 'pivotTable') {
      const colHdrs = rData.columnHeaders || [];
      const rows = rData.rows || [];
      const badgeText = (rData.filterBadges || []).join(', ');
      const cellFSize = isMobile ? '10px' : '12px';
      const cellPad = isMobile ? '3px 4px' : '6px 8px';

      const ths = `<th class="row-hdr" style="font-size:${cellFSize}; padding:${cellPad};">${escHtml(rData.rowHeaderTitle || 'Row')}</th>` +
        colHdrs.map(ch => `<th style="font-size:${cellFSize}; padding:${cellPad};">${escHtml(ch.length > 3 ? ch.substring(0, 3) : ch)}</th>`).join('');

      const trs = rows.map(r => {
        const tds = `<td class="row-hdr-cell" style="font-size:${cellFSize}; padding:${cellPad};">${escHtml(r.rowHeader)}</td>` +
          (r.cells || []).map(c => {
            const bgStyle = c.bgColor ? `background:${escHtml(c.bgColor)}; font-weight:700; color:#0f172a; border-radius:3px;` : '';
            return `<td style="${bgStyle} font-size:${cellFSize}; padding:${cellPad};">${c.value !== null && c.value !== undefined ? escHtml(c.value) : ''}</td>`;
          }).join('');
        return `<tr>${tds}</tr>`;
      }).join('');

      body.innerHTML = `
        <div class="visual-header-row">
          <div style="display:flex; align-items:center; gap:8px;">
            <span class="visual-title" style="font-size:${isMobile ? '12px' : '14px'};">${escHtml(rData.title || 'Matrix')}</span>
            ${badgeText ? `<span class="visual-filter-pill">${escHtml(badgeText)}</span>` : ''}
          </div>
          <span style="font-size:10px; color:#64748b;">1st of month highlighted (#bed5ed)</span>
        </div>
        <div class="matrix-scroll-wrap">
          <table class="pbi-matrix-table">
            <thead><tr>${ths}</tr></thead>
            <tbody>${trs}</tbody>
          </table>
        </div>
      `;
      el.appendChild(body);
      return el;
    }

    // 9. Table Visual (tableEx / table)
    if (v.visualType === 'tableEx' || v.visualType === 'table') {
      const hdrs = rData.headers || [];
      const rows = rData.rows || [];
      const totals = rData.totals;
      const badgeText = (rData.filterBadges || []).join(', ');
      const fSize = isMobile ? '10px' : ((rData.fontSize || 12) + 'px');
      const padStyle = isMobile ? 'padding:3px 5px;' : '';

      const ths = hdrs.map(h => `<th style="text-align:left; font-size:${fSize}; ${padStyle}">${escHtml(h.name)}</th>`).join('');
      const trs = rows.map(r => {
        const tds = r.map((cellVal, cIdx) => {
          const isFirst = cIdx === 0;
          return `<td style="text-align:left; font-size:${fSize}; ${padStyle} ${isFirst ? 'font-weight:700; color:#111111; white-space:nowrap;' : 'color:#334155;'}">${escHtml(cellVal)}</td>`;
        }).join('');
        return `<tr>${tds}</tr>`;
      }).join('');

      const tfoot = totals ? `
        <tfoot>
          <tr>${totals.map(tv => `<td style="text-align:left; font-size:${fSize}; ${padStyle}">${escHtml(tv)}</td>`).join('')}</tr>
        </tfoot>
      ` : '';

      body.innerHTML = `
        ${rData.title || badgeText ? `
          <div class="visual-header-row">
            <div class="visual-title" style="font-size:${isMobile ? '12px' : '14px'};">${escHtml(rData.title || 'Table')}</div>
            ${badgeText ? `<span class="visual-filter-pill">${escHtml(badgeText)}</span>` : ''}
          </div>
        ` : ''}
        <div class="matrix-scroll-wrap">
          <table class="pbi-matrix-table">
            <thead><tr>${ths}</tr></thead>
            <tbody>${trs}</tbody>
            ${tfoot}
          </table>
        </div>
      `;
      el.appendChild(body);
      return el;
    }

    // Default Generic Fallback
    const generic = document.createElement('div');
    generic.style.padding = '10px';
    generic.style.fontSize = '12px';
    generic.style.color = '#64748b';
    generic.innerText = `${v.visualType} (${v.id.substring(0, 8)})`;
    body.appendChild(generic);
    el.appendChild(body);
    return el;
  }

  function inspectVisual(v, page, stateKey, isMobile = false) {
    const title = document.getElementById('sideTitle');
    const content = document.getElementById('sideContent');
    const mData = v.effectiveMobile || v.mobile || v.syntheticMobile;
    const pos = isMobile ? (mData?.position || {}) : (v.position || {});
    const rData = (v.renderedStates && (v.renderedStates[stateKey] || v.renderedStates['__ALL__'])) || {};
    const isSynthesized = isMobile && (!v.hasMobile || !v.mobile);

    title.innerText = isMobile ? (isSynthesized ? 'Synthesized Mobile Visual' : 'Authored Mobile Visual') : 'Desktop Visual Inspector';
    const filePathLabel = isMobile
      ? (v.hasMobile ? v.filePath.replace('visual.json', 'mobile.json') : v.filePath.replace('visual.json', 'mobile.json (Synthesized Preview)'))
      : v.filePath;
    content.innerHTML = `
      <div class="prop-group">
        <div class="prop-label">Visual ID & Type</div>
        <div class="prop-val"><strong>${escHtml(v.visualType)}</strong> · ${escHtml(v.id)}</div>
      </div>
      <div class="prop-group">
        <div class="prop-label">Position & Dimensions (${isMobile ? 'Mobile 323px' : 'Desktop'})</div>
        <div class="prop-val">X: ${Math.round(pos.x || 0)} px, Y: ${Math.round(pos.y || 0)} px<br>W: ${Math.round(pos.width || 0)} px, H: ${Math.round(pos.height || 0)} px, Z: ${pos.z || 0}</div>
      </div>
      <div class="prop-group">
        <div class="prop-label">Underlying PBIR File</div>
        <div class="prop-val" style="font-size: 10px;">${escHtml(filePathLabel)}</div>
      </div>
      ${isMobile ? `
        <div class="prop-group">
          <button class="mobile-action-btn" id="btnExportSingleVisualMobile" style="width:100%; padding:6px; font-size:12px;">Export this Visual's mobile.json</button>
        </div>
      ` : ''}
      <div class="prop-group">
        <div class="prop-label">Evaluated Data (${escHtml(stateKey)})</div>
        <pre class="code-block">${escHtml(JSON.stringify(rData, null, 2))}</pre>
      </div>
      <div class="prop-group">
        <div class="prop-label">${isMobile ? (isSynthesized ? 'Synthesized mobile.json State' : 'mobile.json Objects') : 'visual.json Objects'}</div>
        <pre class="code-block">${escHtml(JSON.stringify(isMobile ? mData : v.objects, null, 2))}</pre>
      </div>
    `;
    const exportSingleBtn = document.getElementById('btnExportSingleVisualMobile');
    if (exportSingleBtn) {
      exportSingleBtn.addEventListener('click', () => exportSingleVisualMobileJson(v.id));
    }
  }

  function exportCurrentPageMobileJson() {
    const page = reportPages[activePageIndex];
    const exportBundle = {
      pageId: page.id,
      pageDisplayName: page.displayName,
      mobileCanvasWidth: 323,
      mobileLayoutType: page.mobileLayoutType,
      visualContainers: {}
    };

    page.visuals.forEach(v => {
      if (v.visualType === 'visualGroup') return;
      const mData = v.effectiveMobile || v.mobile || v.syntheticMobile;
      if (mData) {
        exportBundle.visualContainers[v.id] = {
          visualType: v.visualType,
          isSynthesized: !v.hasMobile,
          filePath: v.filePath.replace('visual.json', 'mobile.json'),
          mobileState: mData
        };
      }
    });

    const modal = document.getElementById('exportMobileModal');
    const title = document.getElementById('exportModalTitle');
    const sub = document.getElementById('exportModalSub');
    const textarea = document.getElementById('exportMobileTextarea');

    title.innerText = `Export Mobile Layout · ${page.displayName}`;
    sub.innerText = `Contains ${Object.keys(exportBundle.visualContainers).length} visual container mobile configurations (${page.mobileLayoutType === 'authored' ? 'Authored in mobile.json' : 'Synthesized from Desktop Layout'}).`;
    textarea.value = JSON.stringify(exportBundle, null, 2);
    modal.classList.add('open');
  }

  function exportSingleVisualMobileJson(vid) {
    const page = reportPages[activePageIndex];
    const v = page.visuals.find(item => item.id === vid);
    if (!v) return;

    const mData = v.effectiveMobile || v.mobile || v.syntheticMobile;
    const modal = document.getElementById('exportMobileModal');
    const title = document.getElementById('exportModalTitle');
    const sub = document.getElementById('exportModalSub');
    const textarea = document.getElementById('exportMobileTextarea');

    title.innerText = `Export Visual mobile.json · ${v.visualType} (${v.id})`;
    sub.innerText = `Save to ${v.filePath.replace('visual.json', 'mobile.json')}:`;
    textarea.value = JSON.stringify(mData, null, 2);
    modal.classList.add('open');
  }

  function closeMobileExportModal(e) {
    if (e && e.target !== document.getElementById('exportMobileModal') && !e.target.classList.contains('export-close-btn') && !e.target.classList.contains('secondary')) {
      return;
    }
    document.getElementById('exportMobileModal').classList.remove('open');
    document.getElementById('exportCopyNotice').style.display = 'none';
  }

  function copyMobileExportText() {
    const textarea = document.getElementById('exportMobileTextarea');
    textarea.select();
    navigator.clipboard.writeText(textarea.value).then(() => {
      const notice = document.getElementById('exportCopyNotice');
      notice.style.display = 'inline';
      setTimeout(() => { notice.style.display = 'none'; }, 2500);
    });
  }

  function downloadMobileExportJson() {
    const page = reportPages[activePageIndex];
    const textarea = document.getElementById('exportMobileTextarea');
    const blob = new Blob([textarea.value], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${page.displayName.replace(/[^a-zA-Z0-9_-]/g, '_')}_mobile_layout.json`;
    a.click();
    URL.revokeObjectURL(url);
  }

  function applyZoom(val) {
    if (val === 'fit') {
      autoFit();
    } else {
      const scale = parseFloat(val);
      document.getElementById('canvas').style.transform = `scale(${scale})`;
    }
  }

  function autoFit() {
    const deskArea = document.getElementById('desktopScrollArea');
    const canvas = document.getElementById('canvas');
    if (!deskArea || !canvas) return;
    const page = reportPages[activePageIndex] || {};
    const pad = 40;
    const availW = deskArea.clientWidth - pad;
    const availH = deskArea.clientHeight - pad;
    const pageW = page.width || 1920;
    const pageH = page.height || 1080;
    const scale = Math.min(availW / pageW, availH / pageH, 1.0);
    canvas.style.transform = `scale(${Math.max(scale, 0.2)})`;
  }

  init();
</script>
</body>
</html>
"""
    return (
        template
        .replace("__REPORT_TITLE__", html_lib.escape(report_title))
        .replace("__PAGES_JSON__", pages_json_str)
        .replace("__THEME_JSON__", theme_json_str)
    )


def main():
    parser = argparse.ArgumentParser(
        description="Generate parameterized interactive PBIR HTML mockup from Power BI (.pbip / .Report) definitions."
    )
    parser.add_argument(
        "--report-dir", "-r",
        help="Path to *.pbip file, parent project folder, or *.Report directory",
        default=None,
    )
    parser.add_argument("--output", "-o", help="Path to output HTML file", default=None)
    parser.add_argument("--title", "-t", help="Custom header title for the mockup viewer", default=None)

    args = parser.parse_args()

    report_dir = resolve_report_dir(args.report_dir)
    print(f"Parsing PBIR definitions from: {report_dir}")

    report_pages, theme = parse_report(report_dir)

    total_vis = sum(len(p.get("visuals", [])) for p in report_pages)
    mobile_vis = sum(sum(1 for v in p.get("visuals", []) if v.get("hasMobile")) for p in report_pages)
    theme_label = theme.get("customThemeName") or theme.get("baseThemeName") or theme.get("name")
    print(
        f"Parsed {len(report_pages)} pages with {total_vis} total visuals "
        f"({mobile_vis} with mobile.json) using theme '{theme_label}'."
    )

    report_name = report_dir.name
    if report_name.endswith(".Report"):
        report_name = report_name[:-7]

    title = args.title or report_name.replace("_", " ").title()
    output_path = Path(args.output) if args.output else Path(f"{report_name}_mockup.html")

    html = generate_html(report_pages, theme, report_title=title)
    output_path.write_text(html, encoding="utf-8")

    print(f"[OK] Generated standalone mockup: {output_path.resolve()}")


if __name__ == "__main__":
    main()
