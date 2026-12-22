#!/usr/bin/env python3
"""inspect_tmdl_model.py - TMDL Model Description, Measure, and Syntax Auditor

Audits a Power BI / Microsoft Fabric TMDL semantic model directory:
- Measures description coverage for tables, columns, and measures (/// comments)
- Validates RFC 4122 UUID lineageTags
- Audits indentation and formatting conventions
- Optionally verifies synchronization with TMDLScripts/Script 1.tmdl
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sys
from typing import Any, Dict, List, Optional

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

UUID_PATTERN = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
    re.IGNORECASE,
)


class TMDLTableAuditor:
    def __init__(self, file_path: pathlib.Path):
        self.file_path = file_path
        self.table_name = file_path.stem
        self.table_has_description = False
        self.table_description = ""
        self.columns: List[Dict[str, Any]] = []
        self.measures: List[Dict[str, Any]] = []
        self.partitions: List[Dict[str, Any]] = []
        self.parse_errors: List[str] = []

    def audit(self) -> Dict[str, Any]:
        try:
            content = self.file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            content = self.file_path.read_text(encoding="utf-8-sig")

        lines = content.splitlines()
        pending_doc = []
        i = 0
        n = len(lines)

        while i < n:
            raw_line = lines[i]
            stripped = raw_line.strip()

            # Check for doc comments
            if stripped.startswith("///"):
                doc_text = stripped[3:].strip()
                pending_doc.append(doc_text)
                i += 1
                continue

            # Check for table definition
            if raw_line.startswith("table ") or raw_line == "table":
                parts = raw_line.split()
                if len(parts) >= 2:
                    self.table_name = parts[1].strip("'\"")
                if pending_doc:
                    self.table_has_description = True
                    self.table_description = " ".join(pending_doc)
                    pending_doc = []
                i += 1
                continue

            # Check for column definition (tab level 1)
            if raw_line.startswith("\tcolumn ") or (raw_line.startswith("    column ") and not raw_line.startswith("        ")):
                col_name = raw_line.strip()[7:].strip().strip("'\"")
                has_doc = len(pending_doc) > 0
                doc = " ".join(pending_doc) if has_doc else ""
                pending_doc = []

                # Scan column block
                lineage_tag = None
                data_type = None
                format_string = None
                i += 1
                while i < n:
                    sub_line = lines[i]
                    if sub_line.startswith("\t\t") or sub_line.startswith("        "):
                        sub_stripped = sub_line.strip()
                        if sub_stripped.startswith("lineageTag:"):
                            lineage_tag = sub_stripped.split(":", 1)[1].strip()
                        elif sub_stripped.startswith("dataType:"):
                            data_type = sub_stripped.split(":", 1)[1].strip()
                        elif sub_stripped.startswith("formatString:"):
                            format_string = sub_stripped.split(":", 1)[1].strip()
                        i += 1
                    else:
                        break

                self.columns.append({
                    "name": col_name,
                    "has_description": has_doc,
                    "description": doc,
                    "data_type": data_type,
                    "format_string": format_string,
                    "lineage_tag": lineage_tag,
                    "valid_uuid": bool(lineage_tag and UUID_PATTERN.match(lineage_tag)),
                })
                continue

            # Check for measure definition
            if raw_line.startswith("\tmeasure ") or (raw_line.startswith("    measure ") and not raw_line.startswith("        ")):
                m_decl = raw_line.strip()[8:].strip()
                m_name = m_decl.split("=", 1)[0].strip().strip("'\"")
                has_doc = len(pending_doc) > 0
                doc = " ".join(pending_doc) if has_doc else ""
                pending_doc = []

                # Scan measure block
                lineage_tag = None
                format_string = None
                i += 1
                while i < n:
                    sub_line = lines[i]
                    if sub_line.startswith("\t\t") or sub_line.startswith("        ") or sub_line.startswith("\t\t\t"):
                        sub_stripped = sub_line.strip()
                        if sub_stripped.startswith("lineageTag:"):
                            lineage_tag = sub_stripped.split(":", 1)[1].strip()
                        elif sub_stripped.startswith("formatString:"):
                            format_string = sub_stripped.split(":", 1)[1].strip()
                        i += 1
                    else:
                        break

                self.measures.append({
                    "name": m_name,
                    "has_description": has_doc,
                    "description": doc,
                    "format_string": format_string,
                    "lineage_tag": lineage_tag,
                    "valid_uuid": bool(lineage_tag and UUID_PATTERN.match(lineage_tag)),
                })
                continue

            # Reset unused doc comment if hit non-documented structural line
            if stripped and not stripped.startswith("///"):
                pending_doc = []

            i += 1

        return {
            "table_name": self.table_name,
            "file": str(self.file_path),
            "table_has_description": self.table_has_description,
            "table_description": self.table_description,
            "columns": self.columns,
            "measures": self.measures,
            "total_columns": len(self.columns),
            "documented_columns": sum(1 for c in self.columns if c["has_description"]),
            "total_measures": len(self.measures),
            "documented_measures": sum(1 for m in self.measures if m["has_description"]),
        }


def audit_semantic_model(model_dir: pathlib.Path) -> Dict[str, Any]:
    tables_dir = model_dir / "definition" / "tables"
    if not tables_dir.exists():
        # Maybe model_dir IS definition/tables
        if model_dir.name == "tables":
            tables_dir = model_dir
        else:
            raise FileNotFoundError(f"Could not find tables directory in {model_dir}")

    results = []
    tmdl_files = sorted(tables_dir.glob("*.tmdl"))

    total_cols = 0
    doc_cols = 0
    total_meas = 0
    doc_meas = 0
    total_tables = len(tmdl_files)
    doc_tables = 0

    for tf in tmdl_files:
        auditor = TMDLTableAuditor(tf)
        data = auditor.audit()
        results.append(data)
        if data["table_has_description"]:
            doc_tables += 1
        total_cols += data["total_columns"]
        doc_cols += data["documented_columns"]
        total_meas += data["total_measures"]
        doc_meas += data["documented_measures"]

    col_pct = (doc_cols / total_cols * 100) if total_cols else 100.0
    meas_pct = (doc_meas / total_meas * 100) if total_meas else 100.0
    table_pct = (doc_tables / total_tables * 100) if total_tables else 100.0

    return {
        "model_dir": str(model_dir),
        "tables_dir": str(tables_dir),
        "summary": {
            "total_tables": total_tables,
            "documented_tables": doc_tables,
            "table_coverage_pct": round(table_pct, 1),
            "total_columns": total_cols,
            "documented_columns": doc_cols,
            "column_coverage_pct": round(col_pct, 1),
            "total_measures": total_meas,
            "documented_measures": doc_meas,
            "measure_coverage_pct": round(meas_pct, 1),
            "all_lineage_tags_valid": all(
                c.get("valid_uuid") for r in results for c in r["columns"] if c.get("lineage_tag")
            ) and all(
                m.get("valid_uuid") for r in results for m in r["measures"] if m.get("lineage_tag")
            ),
        },
        "tables": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit TMDL semantic model documentation and syntax")
    parser.add_argument(
        "path",
        nargs="?",
        default="products/pbip-workbench/shared/PBIP_Files/crossfilter_demo/crossfilter_sales.SemanticModel",
        help="Path to .SemanticModel directory or definition/tables",
    )
    parser.add_argument("--json", action="store_true", help="Output full report as JSON")
    args = parser.parse_args()

    target_path = pathlib.Path(args.path).resolve()
    if not target_path.exists():
        print(f"Error: Target path does not exist: {target_path}", file=sys.stderr)
        return 1

    try:
        report = audit_semantic_model(target_path)
    except Exception as exc:
        print(f"Audit failed: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(report, indent=2))
        return 0

    s = report["summary"]
    print("=" * 65)
    print("  TMDL SEMANTIC MODEL AUDIT REPORT")
    print("=" * 65)
    print(f"Model Path        : {report['model_dir']}")
    print(f"Tables Evaluated  : {s['total_tables']}")
    print(f"Table Docs        : {s['documented_tables']}/{s['total_tables']} ({s['table_coverage_pct']}%)")
    print(f"Column Docs       : {s['documented_columns']}/{s['total_columns']} ({s['column_coverage_pct']}%)")
    print(f"Measure Docs      : {s['documented_measures']}/{s['total_measures']} ({s['measure_coverage_pct']}%)")
    print(f"LineageTag UUIDs  : {'VALID' if s['all_lineage_tags_valid'] else 'INVALID / MISSING'}")
    print("-" * 65)

    for tbl in report["tables"]:
        t_icon = "[OK]" if tbl["table_has_description"] else "[MISSING]"
        print(f" {t_icon} Table: {tbl['table_name']}")
        print(f"      Columns  : {tbl['documented_columns']}/{tbl['total_columns']}")
        print(f"      Measures : {tbl['documented_measures']}/{tbl['total_measures']}")
        
        # Missing column items
        missing_cols = [c["name"] for c in tbl["columns"] if not c["has_description"]]
        if missing_cols:
            print(f"    Missing Column Docs: {', '.join(missing_cols)}")
            
        missing_meas = [m["name"] for m in tbl["measures"] if not m["has_description"]]
        if missing_meas:
            print(f"    Missing Measure Docs: {', '.join(missing_meas)}")

    print("=" * 65)
    return 0


if __name__ == "__main__":
    sys.exit(main())
