#!/usr/bin/env python3
"""
pbir_template_engine.py - Extract, Variablize, Re-Hydrate, and Slot PBIR Report Templates.

Subcommands:
  extract   Copy a PBIR *.Report into a reusable template directory, replacing all
            table, column, and measure references with typed placeholders and emitting
            a clean bindings.json manifest + visual catalog.
  hydrate   Re-hydrate a parameterized template directory into a working *.Report
            using a bindings.json mapping for a new dataset.
  slot      Extract a single visual from a template (or *.Report), bind it to a target
            dataset via bindings.json, regenerate its PBIR visual ID, and insert it into
            a target report page at optional (x, y, width, height) coordinates.

Standard library only (Python 3.9+). Never mutates checked-in source *.Report fixtures.
"""

from __future__ import annotations

import argparse
import copy
import json
import pathlib
import re
import secrets
import shutil
from typing import Any, Dict, List, Optional, Set, Tuple

TOKEN_RE = re.compile(r"\{\{(TABLE|COL_TABLE|COL_PROP|MEA_TABLE|MEA_PROP):([^}]+)\}\}")
VISUAL_ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")
PRODUCT_ROOT = pathlib.Path(__file__).resolve().parents[3]
REPO_ROOT = pathlib.Path(__file__).resolve().parents[5]
PROTECTED_FIXTURES_DIR = (PRODUCT_ROOT / "shared" / "PBIP_Files").resolve()
PROTECTED_DATA_DIR = (PRODUCT_ROOT / "shared" / "data").resolve()
PROTECTED_DIRS = (PROTECTED_FIXTURES_DIR, PROTECTED_DATA_DIR)


def _is_within(path: pathlib.Path, parent: pathlib.Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def _guard_fixture_write(target_path: pathlib.Path, allow_fixture_overwrite: bool = False) -> None:
    """Prevent accidental mutation or deletion of checked-in shared/ reference fixtures."""
    resolved = target_path.resolve()
    if resolved in {REPO_ROOT.resolve(), PRODUCT_ROOT.resolve(), pathlib.Path(resolved.anchor)}:
        raise PermissionError(
            f"Refusing to write or delete protected root directory: {resolved}"
        )
    if allow_fixture_overwrite:
        return
    for protected in PROTECTED_DIRS:
        if _is_within(resolved, protected) or _is_within(protected, resolved):
            raise PermissionError(
                f"Refusing to write inside or delete parent of protected reference fixture directory {protected}: "
                f"{resolved} (pass --allow-fixture-overwrite to override)"
            )


# ---------------------------------------------------------------------------
# JSON & PBIR Helpers
# ---------------------------------------------------------------------------

def _load_json(path: pathlib.Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _save_json(path: pathlib.Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _extract_visual_title(vis_data: Dict[str, Any]) -> str:
    vco = vis_data.get("visual", {}).get("visualContainerObjects", {})
    titles = vco.get("title", [])
    if isinstance(titles, list):
        for entry in titles:
            lit = entry.get("properties", {}).get("text", {}).get("expr", {}).get("Literal", {}).get("Value")
            if isinstance(lit, str) and lit.strip():
                return lit.strip().strip("'\"")
    return ""


# ---------------------------------------------------------------------------
# Variablize (Extract) Engine
# ---------------------------------------------------------------------------

class Variablizer:
    """Replaces PBIR table/column/measure references with typed template tokens."""

    def __init__(self) -> None:
        self.tables: Dict[str, str] = {}
        self.columns: Dict[str, Dict[str, str]] = {}
        self.measures: Dict[str, Dict[str, str]] = {}

    def _reg_table(self, ent: str) -> str:
        self.tables.setdefault(ent, ent)
        return f"{{{{TABLE:{ent}}}}}"

    def _reg_column(self, ent: str, prop: str) -> Tuple[str, str]:
        self.tables.setdefault(ent, ent)
        key = f"{ent}.{prop}"
        self.columns.setdefault(key, {"table": ent, "column": prop})
        return f"{{{{COL_TABLE:{key}}}}}", f"{{{{COL_PROP:{key}}}}}"

    def _reg_measure(self, ent: str, prop: str) -> Tuple[str, str]:
        self.tables.setdefault(ent, ent)
        key = f"{ent}.{prop}"
        self.measures.setdefault(key, {"table": ent, "measure": prop})
        return f"{{{{MEA_TABLE:{key}}}}}", f"{{{{MEA_PROP:{key}}}}}"

    def transform_node(self, node: Any, used_tokens: Optional[Set[str]] = None) -> Any:
        if isinstance(node, list):
            return [self.transform_node(item, used_tokens) for item in node]
        if not isinstance(node, dict):
            return node

        out: Dict[str, Any] = {}
        for k, v in node.items():
            if k == "Column" and isinstance(v, dict):
                col_copy = copy.deepcopy(v)
                sr = col_copy.get("Expression", {}).get("SourceRef")
                prop = col_copy.get("Property")
                if isinstance(sr, dict) and isinstance(sr.get("Entity"), str) and isinstance(prop, str):
                    t_tok, c_tok = self._reg_column(sr["Entity"], prop)
                    sr["Entity"] = t_tok
                    col_copy["Property"] = c_tok
                    if used_tokens is not None:
                        used_tokens.add(f"COL:{sr['Entity']}:{prop}")
                    out[k] = col_copy
                    continue

            if k == "Measure" and isinstance(v, dict):
                mea_copy = copy.deepcopy(v)
                sr = mea_copy.get("Expression", {}).get("SourceRef")
                prop = mea_copy.get("Property")
                if isinstance(sr, dict) and isinstance(sr.get("Entity"), str) and isinstance(prop, str):
                    t_tok, m_tok = self._reg_measure(sr["Entity"], prop)
                    sr["Entity"] = t_tok
                    mea_copy["Property"] = m_tok
                    if used_tokens is not None:
                        used_tokens.add(f"MEA:{sr['Entity']}:{prop}")
                    out[k] = mea_copy
                    continue

            if k == "Entity" and isinstance(v, str) and not v.startswith("{{"):
                out[k] = self._reg_table(v)
                continue

            out[k] = self.transform_node(v, used_tokens)

        # Second pass on queryRef inside projection/sort dicts once Column/Measure are registered
        if "queryRef" in out and isinstance(out["queryRef"], str):
            out["queryRef"] = self._variablize_query_ref(out["queryRef"])
        return out

    def _variablize_query_ref(self, qref: str) -> str:
        """Replace known Entity.Property occurrences inside queryRef strings in a single pass."""
        replacements: Dict[str, str] = {}
        for key in self.columns:
            replacements[key] = f"{{{{COL_TABLE:{key}}}}}.{{{{COL_PROP:{key}}}}}"
        for key in self.measures:
            replacements[key] = f"{{{{MEA_TABLE:{key}}}}}.{{{{MEA_PROP:{key}}}}}"
        if not replacements:
            return qref
        pattern = re.compile("|".join(re.escape(k) for k in sorted(replacements, key=len, reverse=True)))
        return pattern.sub(lambda m: replacements[m.group(0)], qref)


def extract_template(
    report_dir: pathlib.Path,
    out_dir: pathlib.Path,
    overwrite: bool = False,
    allow_fixture_overwrite: bool = False,
) -> Dict[str, Any]:
    """Copy a *.Report directory into a parameterized template folder with bindings.json."""
    report_dir = report_dir.resolve()
    out_dir = out_dir.resolve()
    _guard_fixture_write(out_dir, allow_fixture_overwrite=allow_fixture_overwrite)
    if not (report_dir / "definition").is_dir():
        raise FileNotFoundError(f"Not a valid PBIR *.Report directory (missing definition/): {report_dir}")

    if out_dir.exists():
        if not overwrite:
            raise FileExistsError(f"Output directory already exists (use --overwrite): {out_dir}")
        shutil.rmtree(out_dir)

    template_report_dir = out_dir / "report_template"
    shutil.copytree(report_dir, template_report_dir)

    var = Variablizer()
    visual_catalog: List[Dict[str, Any]] = []

    def_dir = template_report_dir / "definition"
    # Process all visual.json files first so column/measure registries are populated
    # before any report/page level queryRefs are scanned.
    all_jsons = sorted(def_dir.rglob("*.json"))
    visual_jsons = [p for p in all_jsons if p.name == "visual.json"]
    other_jsons = [p for p in all_jsons if p.name != "visual.json"]

    # Map page_id -> page displayName
    page_names: Dict[str, str] = {}
    for pjson in def_dir.rglob("page.json"):
        try:
            pd = _load_json(pjson)
            page_names[pjson.parent.name] = str(pd.get("displayName") or pjson.parent.name)
        except Exception:
            pass

    for vjson in visual_jsons:
        raw = _load_json(vjson)
        used: Set[str] = set()
        transformed = var.transform_node(raw, used_tokens=used)
        _save_json(vjson, transformed)

        page_id = vjson.parent.parent.parent.name
        pos = raw.get("position", {})
        is_group = "visualGroup" in raw and "visual" not in raw
        vtype = "visualGroup" if is_group else str(raw.get("visual", {}).get("visualType") or "unknown")
        visual_catalog.append(
            {
                "page_id": page_id,
                "page_name": page_names.get(page_id, page_id),
                "visual_id": str(raw.get("name") or vjson.parent.name),
                "visual_type": vtype,
                "title": _extract_visual_title(raw),
                "position": {
                    "x": pos.get("x", 0),
                    "y": pos.get("y", 0),
                    "width": pos.get("width", 0),
                    "height": pos.get("height", 0),
                    "z": pos.get("z", 0),
                },
                "relative_path": vjson.relative_to(template_report_dir).as_posix(),
            }
        )

    for jpath in other_jsons:
        raw = _load_json(jpath)
        transformed = var.transform_node(raw)
        _save_json(jpath, transformed)

    bindings = {
        "schema_version": "1.0",
        "source_report": report_dir.name,
        "tables": dict(sorted(var.tables.items())),
        "columns": dict(sorted(var.columns.items())),
        "measures": dict(sorted(var.measures.items())),
        "visual_catalog": visual_catalog,
    }
    _save_json(out_dir / "bindings.json", bindings)
    return bindings


# ---------------------------------------------------------------------------
# Re-Hydrate Engine
# ---------------------------------------------------------------------------

def _resolve_token(kind: str, key: str, bindings: Dict[str, Any]) -> str:
    tables_map: Dict[str, str] = bindings.get("tables", {})
    cols_map: Dict[str, Dict[str, str]] = bindings.get("columns", {})
    meas_map: Dict[str, Dict[str, str]] = bindings.get("measures", {})

    if kind == "TABLE":
        if key not in tables_map or not str(tables_map[key]).strip():
            raise KeyError(f"Unmapped table token: {key}")
        return str(tables_map[key])

    if kind in ("COL_TABLE", "COL_PROP"):
        if key not in cols_map:
            raise KeyError(f"Unmapped column token: {key}")
        entry = cols_map[key]
        orig_table = key.split(".", 1)[0]
        if kind == "COL_TABLE":
            # If user didn't override entry["table"], cascade any rename from bindings["tables"]
            target_t = entry.get("table")
            if not target_t or target_t == orig_table:
                target_t = tables_map.get(orig_table, orig_table)
            return str(target_t)
        target_c = entry.get("column")
        if not target_c:
            raise KeyError(f"Empty target column for token: {key}")
        return str(target_c)

    if kind in ("MEA_TABLE", "MEA_PROP"):
        if key not in meas_map:
            raise KeyError(f"Unmapped measure token: {key}")
        entry = meas_map[key]
        orig_table = key.split(".", 1)[0]
        if kind == "MEA_TABLE":
            target_t = entry.get("table")
            if not target_t or target_t == orig_table:
                target_t = tables_map.get(orig_table, orig_table)
            return str(target_t)
        target_m = entry.get("measure")
        if not target_m:
            raise KeyError(f"Empty target measure for token: {key}")
        return str(target_m)

    raise KeyError(f"Unknown token kind: {kind}")


def _hydrate_node(node: Any, bindings: Dict[str, Any]) -> Any:
    if isinstance(node, list):
        return [_hydrate_node(item, bindings) for item in node]
    if isinstance(node, dict):
        return {k: _hydrate_node(v, bindings) for k, v in node.items()}
    if isinstance(node, str) and "{{" in node:
        resolved = TOKEN_RE.sub(lambda m: _resolve_token(m.group(1), m.group(2), bindings), node)
        if "{{" in resolved or "}}" in resolved:
            raise ValueError(f"Unresolved template token remained in string: {resolved}")
        return resolved
    return node


def hydrate_template(
    template_dir: pathlib.Path,
    out_report_dir: pathlib.Path,
    bindings_path: Optional[pathlib.Path] = None,
    overwrite: bool = False,
    allow_fixture_overwrite: bool = False,
) -> Dict[str, int]:
    """Re-hydrate a parameterized template directory into a working PBIR *.Report."""
    template_dir = template_dir.resolve()
    src_report = template_dir / "report_template"
    if not (src_report / "definition").is_dir():
        raise FileNotFoundError(f"Template missing report_template/definition/: {template_dir}")

    bpath = (bindings_path or (template_dir / "bindings.json")).resolve()
    if not bpath.is_file():
        raise FileNotFoundError(f"Bindings file not found: {bpath}")
    bindings = _load_json(bpath)

    out_report_dir = out_report_dir.resolve()
    _guard_fixture_write(out_report_dir, allow_fixture_overwrite=allow_fixture_overwrite)
    if out_report_dir.exists():
        if not overwrite:
            raise FileExistsError(f"Output report directory already exists (use --overwrite): {out_report_dir}")
        shutil.rmtree(out_report_dir)

    shutil.copytree(src_report, out_report_dir)
    json_count = 0
    for jpath in sorted((out_report_dir / "definition").rglob("*.json")):
        data = _load_json(jpath)
        hydrated = _hydrate_node(data, bindings)
        _save_json(jpath, hydrated)
        json_count += 1

    return {"json_files": json_count}


# ---------------------------------------------------------------------------
# Stage 3: Mix-and-Match Element Slotting
# ---------------------------------------------------------------------------

def slot_visual(
    source_template_dir: pathlib.Path,
    visual_id: str,
    target_report_dir: pathlib.Path,
    target_page: str,
    bindings_path: Optional[pathlib.Path] = None,
    x: Optional[float] = None,
    y: Optional[float] = None,
    width: Optional[float] = None,
    height: Optional[float] = None,
    allow_fixture_overwrite: bool = False,
) -> Dict[str, Any]:
    """Hydrate a single visual from a template and slot it into a target report page."""
    if not isinstance(visual_id, str) or not VISUAL_ID_RE.fullmatch(visual_id):
        raise ValueError(f"Invalid visual_id {visual_id!r}: must match ^[A-Za-z0-9_-]+$")

    source_template_dir = source_template_dir.resolve()
    target_report_dir = target_report_dir.resolve()
    _guard_fixture_write(target_report_dir, allow_fixture_overwrite=allow_fixture_overwrite)

    bpath = (bindings_path or (source_template_dir / "bindings.json")).resolve()
    bindings = _load_json(bpath)

    # Locate the source visual.json inside report_template/
    def_root = (source_template_dir / "report_template" / "definition").resolve()
    matches = [p for p in def_root.rglob(f"{visual_id}/visual.json") if _is_within(p, def_root)]
    if not matches:
        raise FileNotFoundError(f"Visual ID '{visual_id}' not found in {source_template_dir}")
    vis_data = _hydrate_node(_load_json(matches[0]), bindings)

    # Find target page directory by page_id or displayName
    pages_dir = target_report_dir / "definition" / "pages"
    if not pages_dir.is_dir():
        raise FileNotFoundError(f"Target report missing definition/pages/: {target_report_dir}")

    target_page_dir: Optional[pathlib.Path] = None
    for pdir in pages_dir.iterdir():
        pjson = pdir / "page.json"
        if not pjson.is_file():
            continue
        pdata = _load_json(pjson)
        if pdir.name == target_page or str(pdata.get("displayName", "")).lower() == target_page.lower():
            target_page_dir = pdir
            break
    if target_page_dir is None:
        raise FileNotFoundError(f"Target page '{target_page}' not found in {pages_dir}")

    new_id = secrets.token_hex(10)
    vis_data["name"] = new_id
    pos = vis_data.setdefault("position", {})
    if x is not None:
        pos["x"] = x
    if y is not None:
        pos["y"] = y
    if width is not None:
        pos["width"] = width
    if height is not None:
        pos["height"] = height

    dest = target_page_dir / "visuals" / new_id / "visual.json"
    _save_json(dest, vis_data)
    return {"new_visual_id": new_id, "dest_path": str(dest)}


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Variablize, re-hydrate, and mix-and-match slot PBIR report templates."
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ext = sub.add_parser("extract", help="Variablize a PBIR *.Report into a reusable template + bindings.json.")
    p_ext.add_argument("--report", required=True, type=pathlib.Path, help="Source *.Report directory.")
    p_ext.add_argument("--out", required=True, type=pathlib.Path, help="Output template directory.")
    p_ext.add_argument("--overwrite", action="store_true", help="Overwrite output directory if it exists.")
    p_ext.add_argument(
        "--allow-fixture-overwrite",
        action="store_true",
        help="Allow writing inside checked-in products/pbip-workbench/shared/ reference fixtures.",
    )

    p_hyd = sub.add_parser("hydrate", help="Re-hydrate a template directory into a working *.Report.")
    p_hyd.add_argument("--template", required=True, type=pathlib.Path, help="Template directory created by extract.")
    p_hyd.add_argument("--bindings", type=pathlib.Path, default=None, help="Custom bindings.json (defaults to <template>/bindings.json).")
    p_hyd.add_argument("--out", required=True, type=pathlib.Path, help="Output *.Report directory.")
    p_hyd.add_argument("--overwrite", action="store_true", help="Overwrite output directory if it exists.")
    p_hyd.add_argument(
        "--allow-fixture-overwrite",
        action="store_true",
        help="Allow writing inside checked-in products/pbip-workbench/shared/ reference fixtures.",
    )

    p_slot = sub.add_parser("slot", help="Slot a single visual from a template into a target report page.")
    p_slot.add_argument("--template", required=True, type=pathlib.Path, help="Source template directory.")
    p_slot.add_argument("--visual-id", required=True, type=str, help="Visual ID from bindings.json visual_catalog.")
    p_slot.add_argument("--target-report", required=True, type=pathlib.Path, help="Destination *.Report directory.")
    p_slot.add_argument("--target-page", required=True, type=str, help="Destination page ID or displayName.")
    p_slot.add_argument("--bindings", type=pathlib.Path, default=None, help="Bindings JSON for target dataset.")
    p_slot.add_argument("--x", type=float, default=None)
    p_slot.add_argument("--y", type=float, default=None)
    p_slot.add_argument("--width", type=float, default=None)
    p_slot.add_argument("--height", type=float, default=None)
    p_slot.add_argument(
        "--allow-fixture-overwrite",
        action="store_true",
        help="Allow writing inside checked-in products/pbip-workbench/shared/ reference fixtures.",
    )

    args = parser.parse_args()

    if args.cmd == "extract":
        b = extract_template(
            args.report,
            args.out,
            overwrite=args.overwrite,
            allow_fixture_overwrite=args.allow_fixture_overwrite,
        )
        print(
            f"Extracted template to {args.out.resolve()}\n"
            f"  Tables:   {len(b['tables'])}\n"
            f"  Columns:  {len(b['columns'])}\n"
            f"  Measures: {len(b['measures'])}\n"
            f"  Visuals:  {len(b['visual_catalog'])}"
        )
    elif args.cmd == "hydrate":
        res = hydrate_template(
            args.template,
            args.out,
            bindings_path=args.bindings,
            overwrite=args.overwrite,
            allow_fixture_overwrite=args.allow_fixture_overwrite,
        )
        print(f"Hydrated {res['json_files']} PBIR JSON file(s) into {args.out.resolve()}")
    elif args.cmd == "slot":
        res = slot_visual(
            args.template,
            args.visual_id,
            args.target_report,
            args.target_page,
            bindings_path=args.bindings,
            x=args.x,
            y=args.y,
            width=args.width,
            height=args.height,
            allow_fixture_overwrite=args.allow_fixture_overwrite,
        )
        print(f"Slotted visual as {res['new_visual_id']} -> {res['dest_path']}")


if __name__ == "__main__":
    main()
