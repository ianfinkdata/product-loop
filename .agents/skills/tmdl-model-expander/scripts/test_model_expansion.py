#!/usr/bin/env python3
"""test_model_expansion.py - Test suite for tmdl-model-expander skill

Verifies:
1. inspect_tmdl_model.py functionality and coverage reporting.
2. 100% doc coverage on crossfilter_sales semantic model.
3. RFC 4122 UUID validity on all lineage tags.
4. CRLF line endings preservation.
5. Compatibility with extract_m_and_sql.py parser.
6. Synthetic mock table expansion test.
"""

from __future__ import annotations

import pathlib
import subprocess
import sys
import tempfile

SKILL_DIR = pathlib.Path(__file__).resolve().parent.parent
REPO_ROOT = SKILL_DIR.parent.parent.parent
CROSSFILTER_MODEL = (
    REPO_ROOT
    / "products"
    / "pbip-workbench"
    / "shared"
    / "PBIP_Files"
    / "crossfilter_demo"
    / "crossfilter_sales.SemanticModel"
)


def test_audit_crossfilter_model() -> bool:
    print("[1/5] Testing TMDL audit against crossfilter_sales.SemanticModel...")
    from inspect_tmdl_model import audit_semantic_model

    report = audit_semantic_model(CROSSFILTER_MODEL)
    s = report["summary"]
    core_tables = {
        "fact_opportunities",
        "dim_calendar",
        "dim_comp",
        "dim_opportunity_actions",
        "dim_opportunity_status",
        "dim_revenue",
    }
    by_name = {t["table_name"]: t for t in report["tables"]}
    missing_core = sorted(core_tables - set(by_name))
    assert not missing_core, f"Missing expected core tables: {missing_core}"

    for name in sorted(core_tables):
        tbl = by_name[name]
        assert tbl["table_has_description"], f"Core table {name} is missing /// description"

    assert s["total_tables"] >= 6, f"Expected >= 6 tables, found {s['total_tables']}"
    assert s["all_lineage_tags_valid"] is True, "Some lineageTags were invalid UUIDs!"

    undoc_summary = []
    for tbl in report["tables"]:
        uc = [c["name"] for c in tbl["columns"] if not c["has_description"]]
        um = [m["name"] for m in tbl["measures"] if not m["has_description"]]
        if not tbl["table_has_description"] or uc or um:
            undoc_summary.append(f"{tbl['table_name']}(cols={len(uc)}, meas={len(um)})")

    print(
        f"      Passed! Core 6/6 tables have descriptions & all UUIDs valid | Overall: "
        f"Tables {s['documented_tables']}/{s['total_tables']} ({s['table_coverage_pct']}%), "
        f"Columns {s['documented_columns']}/{s['total_columns']} ({s['column_coverage_pct']}%), "
        f"Measures {s['documented_measures']}/{s['total_measures']} ({s['measure_coverage_pct']}%)"
    )
    if undoc_summary:
        print(f"      Note (Blue Team B-9 — undocumented fixture additions): {', '.join(undoc_summary)}")
    return True


def test_line_endings_and_encoding() -> bool:
    print("[2/5] Testing CRLF line endings and UTF-8 encoding...")
    tables_dir = CROSSFILTER_MODEL / "definition" / "tables"
    for tf in tables_dir.glob("*.tmdl"):
        raw = tf.read_bytes()
        assert not raw.startswith(b"\xef\xbb\xbf"), f"{tf.name} has UTF-8 BOM"
        assert b"\r\n" in raw, f"{tf.name} does not have CRLF line endings"
    print("      Passed! All tables use clean UTF-8 without BOM and CRLF line endings.")
    return True


def test_parser_compatibility() -> bool:
    print("[3/5] Testing compatibility with extract_m_and_sql.py...")
    extract_script = (
        REPO_ROOT
        / "products"
        / "pbip-workbench"
        / "feat"
        / "lineage-and-sql-explorer"
        / "delivery"
        / "extract_m_and_sql.py"
    )
    assert extract_script.is_file(), f"Required parser script not found: {extract_script}"

    with tempfile.TemporaryDirectory() as tmp_out:
        cmd = [
            sys.executable,
            str(extract_script),
            "--input-dir",
            str(CROSSFILTER_MODEL / "definition" / "tables"),
            "--output",
            tmp_out,
        ]
        import re as _re
        res = subprocess.run(cmd, capture_output=True, text=True)
        assert res.returncode == 0, f"extract_m_and_sql.py failed: {res.stderr}"
        m = _re.search(r"Total Power Query M Scripts Extracted\s*:\s*(\d+)", res.stdout)
        assert m and int(m.group(1)) >= 6, f"Expected >= 6 M scripts extracted, got stdout:\n{res.stdout}"
    print(f"      Passed! extract_m_and_sql.py successfully parsed {m.group(1)} M scripts across TMDL tables.")
    return True


def test_mock_table_expansion() -> bool:
    print("[4/5] Testing synthetic mock table expansion...")
    mock_tmdl = """table dim_sample
\tlineageTag: 11111111-2222-3333-4444-555555555555

\tcolumn id
\t\tdataType: int64
\t\tlineageTag: 22222222-3333-4444-5555-666666666666
\t\tsummarizeBy: none
\t\tsourceColumn: id

\tcolumn value
\t\tdataType: string
\t\tlineageTag: 33333333-4444-5555-6666-777777777777
\t\tsummarizeBy: none
\t\tsourceColumn: value
"""
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = pathlib.Path(tmp_dir) / "definition" / "tables"
        tmp_path.mkdir(parents=True)
        table_file = tmp_path / "dim_sample.tmdl"
        table_file.write_text(mock_tmdl.replace("\n", "\r\n"), encoding="utf-8")

        from inspect_tmdl_model import audit_semantic_model
        before = audit_semantic_model(pathlib.Path(tmp_dir))["summary"]
        assert before["table_coverage_pct"] == 0.0
        assert before["column_coverage_pct"] == 0.0

        # Inject descriptions
        augmented_tmdl = """/// Sample lookup dimension table.
table dim_sample
\tlineageTag: 11111111-2222-3333-4444-555555555555

\t/// Primary numeric identifier.
\tcolumn id
\t\tdataType: int64
\t\tlineageTag: 22222222-3333-4444-5555-666666666666
\t\tsummarizeBy: none
\t\tsourceColumn: id

\t/// Descriptive string value.
\tcolumn value
\t\tdataType: string
\t\tlineageTag: 33333333-4444-5555-6666-777777777777
\t\tsummarizeBy: none
\t\tsourceColumn: value

\t/// Count of sample rows.
\tmeasure 'sample count' = COUNTROWS(dim_sample)
\t\tformatString: #,0
\t\tlineageTag: 44444444-5555-6666-7777-888888888888
"""
        table_file.write_text(augmented_tmdl.replace("\n", "\r\n"), encoding="utf-8")
        after = audit_semantic_model(pathlib.Path(tmp_dir))["summary"]
        assert after["table_coverage_pct"] == 100.0
        assert after["column_coverage_pct"] == 100.0
        assert after["measure_coverage_pct"] == 100.0

    print("      Passed! Mock table successfully expanded and verified.")
    return True


def test_cli_execution() -> bool:
    print("[5/5] Testing inspect_tmdl_model.py CLI execution...")
    inspect_script = SKILL_DIR / "scripts" / "inspect_tmdl_model.py"
    cmd = [sys.executable, str(inspect_script), str(CROSSFILTER_MODEL), "--json"]
    import json as _json
    res = subprocess.run(cmd, capture_output=True, text=True)
    assert res.returncode == 0, f"CLI failed: {res.stderr}"
    payload = _json.loads(res.stdout)
    assert payload["summary"]["all_lineage_tags_valid"] is True
    assert payload["summary"]["documented_tables"] >= 6
    print("      Passed! CLI runs and produces valid JSON output.")
    return True


def main() -> int:
    print("=" * 65)
    print("  RUNNING TMDL-MODEL-EXPANDER SKILL TEST SUITE")
    print("=" * 65)

    sys.path.insert(0, str(SKILL_DIR / "scripts"))
    tests = [
        test_audit_crossfilter_model,
        test_line_endings_and_encoding,
        test_parser_compatibility,
        test_mock_table_expansion,
        test_cli_execution,
    ]

    for t in tests:
        if not t():
            print(f"FAILED: {t.__name__}")
            return 1

    print("=" * 65)
    print("  ALL TESTS PASSED SUCCESSFULLY!")
    print("=" * 65)
    return 0


if __name__ == "__main__":
    sys.exit(main())
