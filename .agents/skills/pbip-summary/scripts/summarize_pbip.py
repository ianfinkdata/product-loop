#!/usr/bin/env python3
"""Print a compact, token-conscious inventory of local Power BI PBIP projects."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

SKIP_DIRS = {
    ".git",
    ".github",
    ".agents",
    "summaries",
    "extracted_outputs",
    "staging",
    "__pycache__",
    "node_modules",
    ".venv",
    "venv",
    "scratch",
    "legacy",
    "tests",
}

TEXT_FINGERPRINT_EXTS = {".pbip", ".pbir", ".pbism", ".json", ".tmdl", ".md", ".txt"}
META_COMMENT_RE = re.compile(r"<!--\s*pbip-summary-meta:\s*(\{.*?\})\s*-->")
DATED_SUMMARY_RE = re.compile(r"^(.+)_(\d{8})_(\d{6})\.md$")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def resolve_roots(input_path: Path) -> tuple[Path, Path | None, Path | None]:
    path = input_path.resolve()
    if not path.exists():
        raise FileNotFoundError(f"Input path does not exist: {input_path}")

    project = path.parent if path.is_file() else path
    pbip_path = path if path.is_file() and path.suffix.lower() == ".pbip" else None
    if path.is_dir() and path.name.endswith(".Report"):
        report = path
        project = path.parent
    elif path.is_dir() and path.name.endswith(".SemanticModel"):
        report = None
        project = path.parent
    else:
        report = None
        if pbip_path:
            pbip = load_json(pbip_path)
            for artifact in pbip.get("artifacts", []):
                report_info = artifact.get("report", {})
                if report_info.get("path"):
                    report = (project / report_info["path"]).resolve()
                    break
        if report is None:
            candidates = sorted(project.glob("*.Report"))
            if len(candidates) == 1:
                report = candidates[0]
            elif len(candidates) > 1:
                preferred = project / f"{project.name}.Report"
                if preferred in candidates:
                    report = preferred

    model = None
    if report:
        pbir_path = report / "definition.pbir"
        if pbir_path.exists():
            pbir = load_json(pbir_path)
            model_path = (
                pbir.get("datasetReference", {})
                .get("byPath", {})
                .get("path")
            )
            if model_path:
                model = (report / model_path).resolve()
        if model is None:
            preferred = project / f"{report.name.removesuffix('.Report')}.SemanticModel"
            if preferred.exists():
                model = preferred
    elif path.is_dir() and path.name.endswith(".SemanticModel"):
        model = path
    else:
        candidates = sorted(project.glob("*.SemanticModel"))
        if len(candidates) == 1:
            model = candidates[0]

    return project, report, model


def page_inventory(report: Path, max_fields: int) -> tuple[list[dict[str, Any]], str | None]:
    definition = report / "definition"
    pages_file = definition / "pages" / "pages.json"
    metadata = load_json(pages_file) if pages_file.exists() else {}
    page_ids = metadata.get("pageOrder", [])
    page_root = definition / "pages"
    if not page_ids and page_root.is_dir():
        page_ids = sorted(p.name for p in page_root.iterdir() if p.is_dir())

    pages = []
    for page_id in page_ids:
        page_dir = page_root / page_id
        page_file = page_dir / "page.json"
        if not page_file.exists():
            continue
        page = load_json(page_file)
        types: Counter[str] = Counter()
        fields: list[str] = []
        for visual_file in sorted((page_dir / "visuals").glob("*/visual.json")):
            visual = load_json(visual_file).get("visual", {})
            types[visual.get("visualType", "unknown")] += 1

            def visit(value: Any) -> None:
                if isinstance(value, dict):
                    query_ref = value.get("queryRef")
                    if isinstance(query_ref, str) and query_ref not in fields:
                        fields.append(query_ref)
                    for child in value.values():
                        visit(child)
                elif isinstance(value, list):
                    for child in value:
                        visit(child)

            visit(visual.get("query", {}))

        pages.append(
            {
                "name": page.get("displayName", page_id),
                "id": page_id,
                "width": page.get("width"),
                "height": page.get("height"),
                "visual_count": sum(types.values()),
                "types": types,
                "fields": fields[:max_fields],
                "omitted_fields": max(0, len(fields) - max_fields),
            }
        )

    active_id = metadata.get("activePageName")
    active_name = next((p["name"] for p in pages if p["id"] == active_id), None)
    return pages, active_name


def _detect_source_notes(texts: list[str]) -> list[str]:
    combined = "\n".join(texts)
    notes: list[str] = []

    def add_note(note: str) -> None:
        if note not in notes:
            notes.append(note)

    if "Python.Execute" in combined:
        add_note("Power Query uses Python.Execute")
    if re.search(r"sqlite", combined, re.IGNORECASE):
        add_note("SQLite source")
    if "DbFilePath" in combined:
        add_note("database path is configured in a model expression")
    if "Table.FromRows" in combined:
        add_note("Embedded Power Query table (Table.FromRows)")
    if re.search(r"^\s*partition\s+.+?=\s*calculated\b", combined, re.MULTILINE):
        add_note("Calculated DAX table(s)")
    if "Sql.Database" in combined or "Odbc.DataSource" in combined:
        add_note("SQL database source")

    return notes


def model_inventory(
    model: Path, max_measures: int
) -> tuple[list[dict[str, Any]], list[str], list[str], list[str]]:
    definition = model / "definition"
    tables = []
    measure_names: list[str] = []
    tmdl_texts: list[str] = []

    tables_dir = definition / "tables"
    if tables_dir.is_dir():
        for table_file in sorted(tables_dir.glob("*.tmdl")):
            text = table_file.read_text(encoding="utf-8")
            tmdl_texts.append(text)
            table_match = re.search(r"^table\s+(.+)$", text, re.MULTILINE)
            if not table_match:
                continue
            table_name = table_match.group(1).strip().strip("'")
            measures = re.findall(r"^\s*measure\s+(.+?)\s*=", text, re.MULTILINE)
            columns = re.findall(r"^\s*column\s+(.+)$", text, re.MULTILINE)
            tables.append(
                {
                    "name": table_name,
                    "columns": len(columns),
                    "measures": len(measures),
                }
            )
            measure_names.extend(
                f"{table_name}.{name.strip().strip(chr(39))}" for name in measures
            )

    relationships = []
    relationships_file = definition / "relationships.tmdl"
    if relationships_file.exists():
        text = relationships_file.read_text(encoding="utf-8")
        blocks = re.split(r"(?=^relationship\s)", text, flags=re.MULTILINE)
        for block in blocks:
            source = re.search(r"^\s*fromColumn:\s*(\S+)", block, re.MULTILINE)
            target = re.search(r"^\s*toColumn:\s*(\S+)", block, re.MULTILINE)
            if source and target:
                inactive = bool(re.search(r"^\s*isActive:\s*false", block, re.MULTILINE))
                relationships.append(
                    f"{source.group(1)} -> {target.group(1)}"
                    + (" (inactive)" if inactive else "")
                )

    expressions_file = definition / "expressions.tmdl"
    expressions = expressions_file.read_text(encoding="utf-8") if expressions_file.exists() else ""
    source_notes = _detect_source_notes([expressions, *tmdl_texts])
    return tables, measure_names[:max_measures], relationships, source_notes


def report_theme(report: Path) -> list[str]:
    report_file = report / "definition" / "report.json"
    if not report_file.exists():
        return []
    report_json = load_json(report_file)
    collection = report_json.get("themeCollection", {})
    themes = []
    for key in ("baseTheme", "customTheme"):
        theme = collection.get(key, {})
        if theme.get("name"):
            themes.append(theme["name"])
    return themes


def repository_root(project: Path) -> Path:
    resolved = project.resolve()
    for candidate in (resolved, *resolved.parents):
        if (candidate / ".git").exists():
            return candidate
    return resolved


def summary_stem(project: Path, report: Path | None, model: Path | None) -> str:
    if report:
        return report.name.removesuffix(".Report")
    if model:
        return model.name.removesuffix(".SemanticModel")
    return project.name


def format_relative(path: Path | None, root: Path) -> str | None:
    if path is None:
        return None
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.name


def discover_projects(root: Path) -> list[Path]:
    """Discover PBIP projects and standalone .SemanticModel/.Report roots under root."""
    root = root.resolve()
    pbip_files: list[Path] = []
    standalone_dirs: list[Path] = []

    for dirpath, dirnames, filenames in os.walk(root):
        current = Path(dirpath)
        dirnames[:] = sorted(
            d
            for d in dirnames
            if d not in SKIP_DIRS and not d.startswith(".")
        )

        if current.name.endswith((".Report", ".SemanticModel")):
            standalone_dirs.append(current)
            dirnames[:] = []
            continue

        for filename in sorted(filenames):
            if filename.lower().endswith(".pbip"):
                pbip_files.append(current / filename)

        # Do not descend into .Report / .SemanticModel dirs once found in dirnames
        next_dirnames = []
        for d in dirnames:
            child = current / d
            if d.endswith((".Report", ".SemanticModel")):
                standalone_dirs.append(child)
            else:
                next_dirnames.append(d)
        dirnames[:] = next_dirnames

    entries: list[Path] = []
    seen_pairs: set[tuple[Path | None, Path | None]] = set()

    for pbip in sorted(pbip_files):
        _, report, model = resolve_roots(pbip)
        pair = (
            report.resolve() if report else None,
            model.resolve() if model else None,
        )
        seen_pairs.add(pair)
        entries.append(pbip.resolve())

    # Include standalone .Report and .SemanticModel folders not already covered by a .pbip
    ordered_standalone = sorted(
        standalone_dirs,
        key=lambda p: (0 if p.name.endswith(".SemanticModel") else 1, str(p)),
    )
    for folder in ordered_standalone:
        resolved = folder.resolve()
        already_covered = any(
            resolved in (rep, mod) for rep, mod in seen_pairs
        )
        if already_covered:
            continue
        _, report, model = resolve_roots(resolved)
        pair = (
            report.resolve() if report else None,
            model.resolve() if model else None,
        )
        if pair in seen_pairs:
            continue
        seen_pairs.add(pair)
        entries.append(resolved)

    return sorted(entries, key=lambda p: p.as_posix())


def canonical_project_files(
    project: Path,
    report: Path | None,
    model: Path | None,
    entry_path: Path | None = None,
) -> list[Path]:
    """Return sorted definition files for fingerprinting, excluding editor noise."""
    collected: set[Path] = set()

    def add_file(file_path: Path) -> None:
        if file_path.is_file() and ".pbi" not in file_path.parts:
            if not file_path.name.endswith(".tmp") and file_path.name != "cache.abf":
                collected.add(file_path.resolve())

    def add_tree(dir_path: Path) -> None:
        if not dir_path.is_dir():
            return
        for item in dir_path.rglob("*"):
            add_file(item)

    if entry_path and entry_path.is_file() and entry_path.suffix.lower() == ".pbip":
        add_file(entry_path)
    else:
        for pbip_file in project.glob("*.pbip"):
            add_file(pbip_file)

    if report and report.is_dir():
        add_file(report / "definition.pbir")
        add_tree(report / "definition")
        add_tree(report / "StaticResources" / "RegisteredResources")

    if model and model.is_dir():
        add_file(model / "definition.pbism")
        add_tree(model / "definition")

    return sorted(collected, key=lambda p: p.as_posix())


def compute_project_sha256(repo_root: Path, files: list[Path]) -> str:
    """Compute a deterministic, LF-normalized SHA-256 across canonical project files."""
    digest = hashlib.sha256()
    root_resolved = repo_root.resolve()

    def sort_key(path: Path) -> str:
        try:
            return path.resolve().relative_to(root_resolved).as_posix()
        except ValueError:
            return path.name

    for file_path in sorted(files, key=sort_key):
        rel_posix = sort_key(file_path)
        raw = file_path.read_bytes()
        if file_path.suffix.lower() in TEXT_FINGERPRINT_EXTS:
            raw = raw.replace(b"\r\n", b"\n")
        file_hash = hashlib.sha256(raw).hexdigest().encode("ascii")
        digest.update(rel_posix.encode("utf-8"))
        digest.update(b"\0")
        digest.update(file_hash)
        digest.update(b"\n")

    return digest.hexdigest()


def extract_embedded_meta(summary_path: Path) -> dict[str, Any]:
    if not summary_path.is_file():
        return {}
    text = summary_path.read_text(encoding="utf-8")
    match = META_COMMENT_RE.search(text)
    if not match:
        return {}
    try:
        parsed = json.loads(match.group(1))
        return parsed if isinstance(parsed, dict) else {}
    except json.JSONDecodeError:
        return {}


def parse_summary_timestamp(summary_path: Path) -> str | None:
    match = DATED_SUMMARY_RE.match(summary_path.name)
    if not match:
        return None
    date_part, time_part = match.group(2), match.group(3)
    try:
        dt = datetime.strptime(f"{date_part}_{time_part}", "%Y%m%d_%H%M%S")
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None


def git_project_changed_since_summary(
    repo_root: Path, summary_path: Path, project_files: list[Path]
) -> bool:
    """Check git working tree and commit timestamps when no stored SHA-256 exists."""
    if not (repo_root / ".git").exists() or not project_files:
        return True

    rel_files = []
    for f in project_files:
        rel = format_relative(f, repo_root)
        if rel:
            rel_files.append(rel)
    rel_summary = format_relative(summary_path, repo_root)
    if not rel_files or not rel_summary:
        return True

    try:
        status_proc = subprocess.run(
            ["git", "-C", str(repo_root), "status", "--porcelain", "--", *rel_files],
            capture_output=True,
            text=True,
            check=False,
        )
        if status_proc.returncode != 0 or status_proc.stdout.strip():
            return True

        summary_ts_proc = subprocess.run(
            ["git", "-C", str(repo_root), "log", "-1", "--format=%ct", "--", rel_summary],
            capture_output=True,
            text=True,
            check=False,
        )
        project_ts_proc = subprocess.run(
            ["git", "-C", str(repo_root), "log", "-1", "--format=%ct", "--", *rel_files],
            capture_output=True,
            text=True,
            check=False,
        )
        if summary_ts_proc.returncode != 0 or project_ts_proc.returncode != 0:
            return True
        summary_ts_str = summary_ts_proc.stdout.strip()
        project_ts_str = project_ts_proc.stdout.strip()
        if not summary_ts_str or not project_ts_str:
            return True
        return int(project_ts_str) > int(summary_ts_str)
    except (OSError, ValueError):
        return True


def classify_project_status(
    stem: str,
    source_sha256: str,
    saved_summary: Path | None,
    manifest_entry: dict[str, Any] | None,
    repo_root: Path,
    project_files: list[Path],
) -> str:
    if saved_summary is None or not saved_summary.exists():
        return "new"

    embedded = extract_embedded_meta(saved_summary)
    recorded_sha = embedded.get("source_sha256")
    if not recorded_sha and manifest_entry:
        if manifest_entry.get("latest_summary_file") == saved_summary.name:
            recorded_sha = manifest_entry.get("source_sha256")

    if isinstance(recorded_sha, str) and recorded_sha:
        return "unchanged" if recorded_sha == source_sha256 else "changed"

    if git_project_changed_since_summary(repo_root, saved_summary, project_files):
        return "changed"
    return "unchanged"


def inspect_project(
    entry_path: Path,
    repo_root: Path,
    max_fields: int,
    max_measures: int,
) -> dict[str, Any]:
    project, report, model = resolve_roots(entry_path)
    stem = summary_stem(project, report, model)
    files = canonical_project_files(project, report, model, entry_path=entry_path)
    source_sha256 = compute_project_sha256(repo_root, files)

    pages: list[dict[str, Any]] = []
    active_page: str | None = None
    themes: list[str] = []
    if report:
        pages, active_page = page_inventory(report, max_fields)
        themes = report_theme(report)

    tables: list[dict[str, Any]] = []
    measures_sample: list[str] = []
    relationships: list[str] = []
    source_notes: list[str] = []
    if model:
        tables, measures_sample, relationships, source_notes = model_inventory(
            model, max_measures
        )

    return {
        "stem": stem,
        "entry_path": format_relative(entry_path, repo_root) or entry_path.name,
        "project_path": format_relative(project, repo_root) or project.name,
        "report_path": format_relative(report, repo_root),
        "model_path": format_relative(model, repo_root),
        "source_sha256": source_sha256,
        "file_count": len(files),
        "project_files": files,
        "project_dir": project,
        "report_dir": report,
        "model_dir": model,
        "pages": pages,
        "active_page": active_page,
        "themes": themes,
        "tables": tables,
        "table_count": len(tables),
        "column_count": sum(t["columns"] for t in tables),
        "measure_count": sum(t["measures"] for t in tables),
        "measures_sample": measures_sample,
        "relationships": relationships,
        "relationship_count": len(relationships),
        "source_notes": source_notes,
    }


def render_summary(
    project: Path,
    report: Path | None,
    model: Path | None,
    max_fields: int,
    max_measures: int,
    generated_at: datetime,
    source_sha256: str | None = None,
) -> str:
    stem = summary_stem(project, report, model)
    lines = [
        f"# {stem} PBIP Summary",
        "",
        f"- Generated: {generated_at.isoformat(sep=' ', timespec='seconds')}",
        f"- Project folder: {project.name}",
        "",
    ]

    if report:
        pages, active_page = page_inventory(report, max_fields)
        lines.extend(
            [
                "## Report",
                f"- Pages: {len(pages)}"
                + (f"; active page: {active_page}" if active_page else ""),
            ]
        )
        for page in pages:
            size = (
                f"{page['width']}x{page['height']}"
                if page["width"] and page["height"]
                else "size unknown"
            )
            types = ", ".join(
                f"{name} x{count}" for name, count in page["types"].most_common()
            )
            lines.append(
                f"- **{page['name']}** ({size}; {page['visual_count']} visuals): "
                f"{types or 'no visuals'}."
            )
            if page["fields"]:
                fields = ", ".join(f"`{field}`" for field in page["fields"])
                if page["omitted_fields"]:
                    fields += f", ... (+{page['omitted_fields']} more)"
                lines.append(f"  - Fields: {fields}")
        themes = report_theme(report)
        if themes:
            lines.append(f"- Themes: {' + '.join(themes)}")
        lines.append("")
    else:
        lines.extend(["## Report", "- No local report definition found.", ""])

    if model:
        tables, measures, relationships, source_notes = model_inventory(
            model, max_measures
        )
        table_count = len(tables)
        measure_count = sum(table["measures"] for table in tables)
        lines.extend(
            [
                "## Semantic model",
                f"- {table_count} tables, {measure_count} measures, "
                f"{len(relationships)} relationships.",
                "- Tables: "
                + "; ".join(
                    f"`{table['name']}` ({table['columns']} "
                    f"{'column' if table['columns'] == 1 else 'columns'}"
                    + (
                        f", {table['measures']} measures"
                        if table["measures"]
                        else ""
                    )
                    + ")"
                    for table in tables
                ),
            ]
        )
        if measures:
            sample = ", ".join(f"`{measure}`" for measure in measures)
            if measure_count > len(measures):
                sample += f", ... (+{measure_count - len(measures)} more)"
            lines.append(f"- Measure names (sample): {sample}")
        if relationships:
            lines.append("- Relationships: " + "; ".join(relationships))
        if source_notes:
            lines.append("- Source indicators: " + "; ".join(source_notes))
        lines.append("")
    else:
        lines.extend(
            ["## Semantic model", "- No local model definition found.", ""]
        )

    if source_sha256:
        meta = json.dumps(
            {"stem": stem, "source_sha256": source_sha256},
            sort_keys=True,
        )
        lines.append(f"<!-- pbip-summary-meta: {meta} -->")

    return "\n".join(lines).rstrip() + "\n"


def newest_saved_summary(directory: Path, stem: str) -> Path | None:
    if not directory.is_dir():
        return None
    dated_pattern = re.compile(rf"^{re.escape(stem)}_(\d{{8}})_(\d{{6}})\.md$")
    dated_matches = [
        path for path in directory.glob("*.md") if dated_pattern.match(path.name)
    ]
    if dated_matches:
        return max(dated_matches, key=lambda path: path.name)
    prefix_matches = [
        path
        for path in directory.glob("*.md")
        if path.name.startswith(f"{stem}_")
    ]
    return max(prefix_matches, key=lambda path: path.name) if prefix_matches else None


def next_summary_path(
    directory: Path, stem: str, generated_at: datetime
) -> tuple[Path, datetime]:
    while True:
        filename = generated_at.strftime(f"{stem}_%Y%m%d_%H%M%S.md")
        path = directory / filename
        if not path.exists():
            return path, generated_at
        generated_at += timedelta(seconds=1)


def archive_previous_summaries(directory: Path, stem: str, current: Path) -> None:
    dated_pattern = re.compile(rf"^{re.escape(stem)}_\d{{8}}_\d{{6}}\.md$")
    previous = [
        path
        for path in directory.glob("*.md")
        if path != current and dated_pattern.match(path.name)
    ]
    if not previous:
        return

    archive_dir = directory / "archive"
    archive_dir.mkdir(parents=True, exist_ok=True)
    for path in previous:
        archive_path = archive_dir / path.name
        if archive_path.exists():
            raise FileExistsError(f"Cannot archive summary; destination exists: {archive_path}")
        path.rename(archive_path)


def load_manifest(manifest_path: Path) -> dict[str, dict[str, Any]]:
    if not manifest_path.is_file():
        return {}
    try:
        data = load_json(manifest_path)
    except (json.JSONDecodeError, OSError):
        return {}
    projects = data.get("projects", [])
    if not isinstance(projects, list):
        return {}
    by_stem: dict[str, dict[str, Any]] = {}
    for item in projects:
        if isinstance(item, dict) and isinstance(item.get("stem"), str):
            by_stem[item["stem"]] = item
    return by_stem


def render_catalog_markdown(
    records: list[dict[str, Any]], catalog_updated_at: str
) -> str:
    legacy_records = [
        record for record in records if "legacy" in Path(record["project_path"]).parts
    ]
    current_records = [record for record in records if record not in legacy_records]
    total_projects = len(records)
    total_models = sum(1 for r in records if r["model_path"])
    total_tables = sum(r["table_count"] for r in records)
    total_columns = sum(r["column_count"] for r in records)
    total_measures = sum(r["measure_count"] for r in records)
    total_relationships = sum(r["relationship_count"] for r in records)
    total_pages = sum(len(r["pages"]) for r in records)

    lines = [
        "# Repository Semantic Model & PBIP Inventory",
        "",
        "Self-updating catalog generated by `.agents/skills/pbip-summary/scripts/summarize_pbip.py`.",
        "",
        f"- **Latest Summary Timestamp:** {catalog_updated_at}",
        f"- **Cataloged Projects:** {total_projects} ({total_models} semantic models)",
        f"- **Totals:** {total_tables} tables, {total_columns} columns, {total_measures} measures, {total_relationships} relationships, {total_pages} report pages",
        "",
        "## Inventory Matrix",
        "",
    ]

    def append_inventory_matrix(projects: list[dict[str, Any]]) -> None:
        lines.extend(
            [
                "| Project / Model | Entry Path | Tables | Columns | Measures | Relationships | Report Pages | Latest Summary | Source SHA-256 |",
                "| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |",
            ]
        )
        for rec in projects:
            summary_file = rec.get("latest_summary_file")
            summary_link = (
                f"[{summary_file}]({summary_file})" if summary_file else "_none_"
            )
            short_sha = rec["source_sha256"][:12]
            lines.append(
                f"| `{rec['stem']}` | `{rec['entry_path']}` | {rec['table_count']} | "
                f"{rec['column_count']} | {rec['measure_count']} | {rec['relationship_count']} | "
                f"{len(rec['pages'])} | {summary_link} | `{short_sha}` |"
            )

    def append_project_details(projects: list[dict[str, Any]]) -> None:
        for rec in projects:
            append_project_detail(rec)

    def append_project_detail(rec: dict[str, Any]) -> None:
        lines.append(f"### `{rec['stem']}`")
        lines.append("")
        lines.append(f"- **Entry:** `{rec['entry_path']}`")
        lines.append(
            f"- **Semantic Model:** `{rec['model_path']}`"
            if rec["model_path"]
            else "- **Semantic Model:** _none_"
        )
        lines.append(
            f"- **Report:** `{rec['report_path']}`"
            if rec["report_path"]
            else "- **Report:** _none_"
        )
        if rec.get("latest_summary_file"):
            lines.append(
                f"- **Latest Narrative Summary:** [{rec['latest_summary_file']}]({rec['latest_summary_file']})"
            )
        lines.append(f"- **Content Fingerprint (`source_sha256`):** `{rec['source_sha256']}`")

        if rec["model_path"]:
            tables_desc = "; ".join(
                f"`{t['name']}` ({t['columns']} {'col' if t['columns'] == 1 else 'cols'}"
                + (f", {t['measures']} measures" if t["measures"] else "")
                + ")"
                for t in rec["tables"]
            )
            lines.append(f"- **Tables ({rec['table_count']}):** {tables_desc or '_none_'}")
            if rec["measures_sample"]:
                sample = ", ".join(f"`{m}`" for m in rec["measures_sample"])
                if rec["measure_count"] > len(rec["measures_sample"]):
                    sample += f", ... (+{rec['measure_count'] - len(rec['measures_sample'])} more)"
                lines.append(f"- **Measures ({rec['measure_count']}):** {sample}")
            if rec["relationships"]:
                lines.append(
                    f"- **Relationships ({rec['relationship_count']}):** "
                    + "; ".join(rec["relationships"])
                )
            if rec["source_notes"]:
                lines.append(
                    "- **Data Source Patterns:** " + "; ".join(rec["source_notes"])
                )

        if rec["report_path"]:
            page_summary = "; ".join(
                f"**{p['name']}** ({p['visual_count']} visuals)" for p in rec["pages"]
            )
            active = f"; active: **{rec['active_page']}**" if rec["active_page"] else ""
            lines.append(
                f"- **Report Pages ({len(rec['pages'])}{active}):** {page_summary or '_none_'}"
            )
            if rec["themes"]:
                lines.append(f"- **Themes:** {' + '.join(rec['themes'])}")

        lines.append("")

    append_inventory_matrix(current_records)
    lines.extend(["", "## Semantic Model & Report Details", ""])
    append_project_details(current_records)

    lines.extend(
        [
            "## Usage (Create Once, Use Many)",
            "",
            "- **Check inventory drift locally:** `python3 .agents/skills/pbip-summary/scripts/summarize_pbip.py --status`",
            "- **Refresh changed summaries & catalog:** `python3 .agents/skills/pbip-summary/scripts/summarize_pbip.py --sync`",
            "- **Read machine-readable catalog:** `summaries/inventory.json`",
            "- **Summarize a single project:** `python3 .agents/skills/pbip-summary/scripts/summarize_pbip.py path/to/project.pbip`",
            "",
        ]
    )

    if legacy_records:
        lines.extend(
            [
                "## Legacy",
                "",
                "These projects are retained in the catalog but excluded from repository-wide scans and refreshes.",
                "",
                "### Inventory Matrix",
                "",
            ]
        )
        append_inventory_matrix(legacy_records)
        lines.extend(["", "### Semantic Model & Report Details", ""])
        append_project_details(legacy_records)

    return "\n".join(lines).rstrip() + "\n"


def _write_if_changed(path: Path, content: str) -> bool:
    if path.is_file() and path.read_text(encoding="utf-8") == content:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return True


def _serialize_project_record(
    info: dict[str, Any],
    status: str,
    latest_summary_path: Path | None,
    repo_root: Path,
) -> dict[str, Any]:
    latest_summary_rel = (
        format_relative(latest_summary_path, repo_root)
        if latest_summary_path
        else None
    )
    latest_summary_file = latest_summary_path.name if latest_summary_path else None
    summary_ts = (
        parse_summary_timestamp(latest_summary_path) if latest_summary_path else None
    )
    return {
        "stem": info["stem"],
        "status": status,
        "entry_path": info["entry_path"],
        "project_path": info["project_path"],
        "report_path": info["report_path"],
        "model_path": info["model_path"],
        "source_sha256": info["source_sha256"],
        "file_count": info["file_count"],
        "latest_summary_file": latest_summary_file,
        "latest_summary_path": latest_summary_rel,
        "latest_summary_timestamp": summary_ts,
        "table_count": info["table_count"],
        "column_count": info["column_count"],
        "measure_count": info["measure_count"],
        "relationship_count": info["relationship_count"],
        "page_count": len(info["pages"]),
        "active_page": info["active_page"],
        "themes": info["themes"],
        "tables": info["tables"],
        "measures_sample": info["measures_sample"],
        "relationships": info["relationships"],
        "source_notes": info["source_notes"],
        "pages": [
            {
                "name": p["name"],
                "id": p["id"],
                "width": p["width"],
                "height": p["height"],
                "visual_count": p["visual_count"],
                "visual_types": dict(p["types"]),
                "fields": p["fields"],
                "omitted_fields": p["omitted_fields"],
            }
            for p in info["pages"]
        ],
    }


def run_inventory(
    search_root: Path,
    mode: str,
    max_fields: int,
    max_measures: int,
    refresh: bool,
    json_output: bool,
    json_report_path: Path | None,
) -> dict[str, Any]:
    repo_root = repository_root(search_root)
    summary_dir = repo_root / "summaries"
    manifest_path = summary_dir / "inventory.json"
    index_path = summary_dir / "INDEX.md"
    existing_manifest = load_manifest(manifest_path)

    discovered = discover_projects(search_root)
    records: list[dict[str, Any]] = []
    generated_summaries: list[str] = []
    updated_catalog_files: list[str] = []

    for entry_path in discovered:
        info = inspect_project(entry_path, repo_root, max_fields, max_measures)
        stem = info["stem"]
        saved_summary = newest_saved_summary(summary_dir, stem)
        status = classify_project_status(
            stem=stem,
            source_sha256=info["source_sha256"],
            saved_summary=saved_summary,
            manifest_entry=existing_manifest.get(stem),
            repo_root=repo_root,
            project_files=info["project_files"],
        )

        active_summary = saved_summary
        if mode == "sync" and (status in ("new", "changed") or refresh):
            generated_at = datetime.now().astimezone()
            output_path, generated_at = next_summary_path(
                summary_dir, stem, generated_at
            )
            summary_text = render_summary(
                info["project_dir"],
                info["report_dir"],
                info["model_dir"],
                max_fields,
                max_measures,
                generated_at,
                source_sha256=info["source_sha256"],
            )
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(summary_text, encoding="utf-8")
            archive_previous_summaries(summary_dir, stem, output_path)
            active_summary = output_path
            rel_generated = format_relative(output_path, repo_root)
            if rel_generated:
                generated_summaries.append(rel_generated)

        records.append(
            _serialize_project_record(info, status, active_summary, repo_root)
        )

    discovered_stems = {record["stem"] for record in records}
    for stem, cached_record in existing_manifest.items():
        if stem in discovered_stems or "stem" not in cached_record:
            continue
        project_parts = Path(cached_record.get("project_path", "")).parts
        summary_path = cached_record.get("latest_summary_path")
        if "legacy" not in project_parts or not summary_path:
            continue
        if not (repo_root / summary_path).is_file():
            continue
        preserved_record = dict(cached_record)
        preserved_record["status"] = "excluded"
        records.append(preserved_record)

    records.sort(key=lambda record: record["entry_path"])

    timestamps = [
        r["latest_summary_timestamp"]
        for r in records
        if r.get("latest_summary_timestamp")
    ]
    catalog_updated_at = max(timestamps) if timestamps else "none"

    if mode == "sync":
        manifest_payload = {
            "schema_version": 1,
            "catalog_updated_at": catalog_updated_at,
            "summary_counts": {
                "total": len(records),
                "models": sum(1 for r in records if r["model_path"]),
                "tables": sum(r["table_count"] for r in records),
                "columns": sum(r["column_count"] for r in records),
                "measures": sum(r["measure_count"] for r in records),
                "relationships": sum(r["relationship_count"] for r in records),
                "pages": sum(r["page_count"] for r in records),
            },
            "projects": [
                {k: v for k, v in rec.items() if k != "status"}
                for rec in records
            ],
        }
        manifest_text = json.dumps(manifest_payload, indent=2) + "\n"
        if _write_if_changed(manifest_path, manifest_text):
            rel_manifest = format_relative(manifest_path, repo_root)
            if rel_manifest:
                updated_catalog_files.append(rel_manifest)

        index_text = render_catalog_markdown(records, catalog_updated_at)
        if _write_if_changed(index_path, index_text):
            rel_index = format_relative(index_path, repo_root)
            if rel_index:
                updated_catalog_files.append(rel_index)

    status_counts = Counter(r["status"] for r in records)
    new_or_changed = [r for r in records if r["status"] in ("new", "changed")]
    needs_update = (
        bool(new_or_changed)
        or not manifest_path.is_file()
        or not index_path.is_file()
        or bool(generated_summaries)
        or bool(updated_catalog_files)
    )

    report = {
        "schema_version": 1,
        "mode": mode,
        "repo_root": repo_root.name,
        "catalog_updated_at": catalog_updated_at,
        "summary_counts": {
            "total": len(records),
            "new": status_counts.get("new", 0),
            "changed": status_counts.get("changed", 0),
            "unchanged": status_counts.get("unchanged", 0),
        },
        "needs_update": needs_update,
        "generated_summaries": generated_summaries,
        "updated_catalog_files": updated_catalog_files,
        "new_or_changed": new_or_changed,
        "projects": records,
    }

    if json_report_path is not None:
        json_report_path.parent.mkdir(parents=True, exist_ok=True)
        json_report_path.write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf-8"
        )

    if json_output:
        print(json.dumps(report, indent=2))
    else:
        print(
            f"Discovered {len(records)} PBIP/model project(s): "
            f"{status_counts.get('new', 0)} new, "
            f"{status_counts.get('changed', 0)} changed, "
            f"{status_counts.get('unchanged', 0)} unchanged, "
            f"{status_counts.get('excluded', 0)} excluded from scanning."
        )
        for rec in records:
            sha_short = rec["source_sha256"][:12]
            summary_note = rec["latest_summary_file"] or "none"
            print(
                f"- [{rec['status']}] {rec['stem']} ({rec['entry_path']}) | "
                f"{rec['table_count']} tables, {rec['measure_count']} measures, "
                f"{rec['relationship_count']} rels, {rec['page_count']} pages | "
                f"summary={summary_note} | sha={sha_short}"
            )
        if generated_summaries:
            print("Generated summaries: " + ", ".join(generated_summaries))
        if updated_catalog_files:
            print("Updated catalog files: " + ", ".join(updated_catalog_files))

    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "path",
        nargs="?",
        type=Path,
        help="PBIP file, project, report, semantic model, or repository root for --discover/--status/--sync",
    )
    parser.add_argument(
        "--max-fields",
        type=int,
        default=8,
        help="maximum projected fields shown per page",
    )
    parser.add_argument(
        "--max-measures",
        type=int,
        default=10,
        help="maximum measure names shown",
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="ignore an existing summary and write a new dated one",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="write a new summary to this path (single-project mode)",
    )
    parser.add_argument(
        "--discover",
        action="store_true",
        help="discover all PBIP projects and standalone semantic models under path (default: cwd)",
    )
    parser.add_argument(
        "--status",
        action="store_true",
        help="report new, changed, and unchanged PBIP/model projects without writing summaries",
    )
    parser.add_argument(
        "--sync",
        action="store_true",
        help="generate dated summaries for new/changed projects and refresh summaries/INDEX.md and summaries/inventory.json",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="print JSON output in --discover, --status, or --sync mode",
    )
    parser.add_argument(
        "--json-report",
        type=Path,
        help="write structured JSON execution report to PATH in --discover, --status, or --sync mode",
    )
    args = parser.parse_args()
    if args.max_fields < 0 or args.max_measures < 0:
        parser.error("list limits must be zero or greater")

    mode_flags = [args.discover, args.status, args.sync]
    if sum(bool(f) for f in mode_flags) > 1:
        parser.error("choose only one of --discover, --status, or --sync")

    if any(mode_flags):
        if args.output is not None:
            parser.error("--output cannot be combined with --discover, --status, or --sync")
        search_root = (args.path or Path.cwd()).resolve()
        mode = "sync" if args.sync else ("status" if args.status else "discover")
        run_inventory(
            search_root=search_root,
            mode=mode,
            max_fields=args.max_fields,
            max_measures=args.max_measures,
            refresh=args.refresh,
            json_output=args.json,
            json_report_path=args.json_report,
        )
        return

    if args.path is None:
        parser.error("path is required unless --discover, --status, or --sync is specified")

    project, report, model = resolve_roots(args.path)
    repo_root = repository_root(project)
    stem = summary_stem(project, report, model)
    summary_dir = repo_root / "summaries"

    if args.output is None and not args.refresh:
        saved = newest_saved_summary(summary_dir, stem)
        if saved:
            print(f"Reusing saved summary: {saved.relative_to(repo_root)}\n")
            print(saved.read_text(encoding="utf-8"), end="")
            return

    files = canonical_project_files(
        project,
        report,
        model,
        entry_path=args.path.resolve() if args.path.is_file() else None,
    )
    source_sha256 = compute_project_sha256(repo_root, files)

    generated_at = datetime.now().astimezone()
    if args.output:
        output_path = args.output.resolve()
    else:
        output_path, generated_at = next_summary_path(
            summary_dir, stem, generated_at
        )

    summary = render_summary(
        project,
        report,
        model,
        args.max_fields,
        args.max_measures,
        generated_at,
        source_sha256=source_sha256,
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(summary, encoding="utf-8")
    if args.output is None:
        archive_previous_summaries(summary_dir, stem, output_path)
    print(summary, end="")
    try:
        display_path = output_path.relative_to(repo_root)
    except ValueError:
        display_path = output_path
    print(f"\nSaved summary: {display_path}")


if __name__ == "__main__":
    main()
