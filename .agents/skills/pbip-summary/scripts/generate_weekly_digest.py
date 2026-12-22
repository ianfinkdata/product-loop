#!/usr/bin/env python3
"""Generate a deterministic weekly digest of committed PBIP model changes."""

from __future__ import annotations

import argparse
import difflib
import importlib.util
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional

SCRIPT_DIR = Path(__file__).resolve().parent
EXTRACTOR_PATH = (
    SCRIPT_DIR.parents[3]
    / "products"
    / "pbip-workbench"
    / "feat"
    / "lineage-and-sql-explorer"
    / "delivery"
    / "extract_m_and_sql.py"
)
_DESCRIPTION_LINE_RE = re.compile(r"^\s*(?:///|description\s*:)", re.IGNORECASE)


def _git(root: Path, *args: str, check: bool = True) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), *args],
        check=check,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return result.stdout


def _load_extractor() -> Optional[Any]:
    if not EXTRACTOR_PATH.is_file():
        return None
    spec = importlib.util.spec_from_file_location("pbip_m_sql_extractor", EXTRACTOR_PATH)
    if spec is None or spec.loader is None:
        return None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def is_in_scope(path: str) -> bool:
    """Keep PBIP entry files and semantic-model files; ignore all report artifacts."""
    normalized = path.replace("\\", "/")
    parts = normalized.split("/")
    lower_parts = [part.lower() for part in parts]
    if "legacy" in lower_parts or any(part.endswith(".report") for part in lower_parts):
        return False
    if Path(normalized).suffix.lower() == ".pbip":
        return True
    return any(part.lower().endswith(".semanticmodel") for part in parts)


def _commit_hashes(root: Path, since: datetime, until: datetime) -> list[str]:
    return [
        item
        for item in _git(
            root,
            "log",
            "--no-merges",
            f"--since={since.isoformat()}",
            f"--until={until.isoformat()}",
            "--format=%H",
        ).splitlines()
        if item
    ]


def _commit_metadata(root: Path, commit: str) -> tuple[str, str, str]:
    value = _git(root, "show", "-s", "--format=%s%x00%an%x00%cI", commit).rstrip("\n")
    subject, author, committed_at = (value.split("\x00", 2) + ["", "", ""])[:3]
    return subject, author, committed_at


def _changed_paths(root: Path, commit: str) -> list[str]:
    output = _git(root, "diff-tree", "--root", "--no-commit-id", "--name-only", "-r", commit)
    return sorted({line for line in output.splitlines() if line})


def _parents(root: Path, commit: str) -> list[str]:
    output = _git(root, "rev-list", "--parents", "-n", "1", commit).split()
    return output[1:]


def _file_at(root: Path, revision: Optional[str], path: str) -> Optional[str]:
    if revision is None:
        return None
    result = subprocess.run(
        ["git", "-C", str(root), "show", f"{revision}:{path}"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return result.stdout if result.returncode == 0 else None


def _git_diff(root: Path, parent: Optional[str], commit: str, path: str) -> str:
    if parent:
        return _git(root, "diff", "--no-ext-diff", "--unified=3", parent, commit, "--", path)
    return _git(root, "show", "--no-ext-diff", "--format=", "--unified=3", commit, "--", path)


def _description_updated(root: Path, parent: Optional[str], commit: str, path: str) -> bool:
    diff = _git_diff(root, parent, commit, path)
    for line in diff.splitlines():
        if line.startswith(("+++", "---")) or not line.startswith(("+", "-")):
            continue
        if _DESCRIPTION_LINE_RE.match(line[1:]):
            return True
    return False


def _unified_diff(before: Optional[str], after: Optional[str], old_name: str, new_name: str) -> str:
    return "\n".join(
        difflib.unified_diff(
            (before or "").splitlines(),
            (after or "").splitlines(),
            fromfile=old_name,
            tofile=new_name,
            lineterm="",
            n=3,
        )
    )


def _code_diffs(
    root: Path,
    parent: Optional[str],
    commit: str,
    paths: list[str],
    extractor: Optional[Any],
) -> list[tuple[str, str, str]]:
    diffs: list[tuple[str, str, str]] = []
    for path in paths:
        suffix = Path(path).suffix.lower()
        before = _file_at(root, parent, path)
        after = _file_at(root, commit, path)

        if suffix in {".sql", ".m", ".pq", ".powerquery"}:
            diff = _git_diff(root, parent, commit, path)
            if diff.strip():
                language = "sql" if suffix == ".sql" else "powerquery"
                diffs.append((language, path, diff.rstrip()))
            continue

        if suffix != ".tmdl" or extractor is None:
            continue

        before_m = extractor.extract_m_expression(before or "") or ""
        after_m = extractor.extract_m_expression(after or "") or ""
        if before_m == after_m:
            continue

        before_sql = extractor.extract_sql_from_m(before_m) or ""
        after_sql = extractor.extract_sql_from_m(after_m) or ""
        if before_sql != after_sql and (before_sql or after_sql):
            diff = _unified_diff(before_sql, after_sql, f"{path} (SQL before)", f"{path} (SQL after)")
            language = "sql"
        else:
            diff = _unified_diff(before_m, after_m, f"{path} (M before)", f"{path} (M after)")
            language = "powerquery"
        if diff.strip():
            diffs.append((language, path, diff))
    return diffs


def _github_commit_url(commit: str) -> Optional[str]:
    server = os.environ.get("GITHUB_SERVER_URL")
    repository = os.environ.get("GITHUB_REPOSITORY")
    if server and repository:
        return f"{server}/{repository}/commit/{commit}"
    return None


def build_digest(root: Path, since: datetime, until: datetime) -> dict[str, Any]:
    extractor = _load_extractor()
    entries: list[dict[str, Any]] = []

    for commit in _commit_hashes(root, since, until):
        paths = [path for path in _changed_paths(root, commit) if is_in_scope(path)]
        if not paths:
            continue

        parent_list = _parents(root, commit)
        parent = parent_list[0] if parent_list else None
        subject, author, committed_at = _commit_metadata(root, commit)
        tmdl_paths = [path for path in paths if Path(path).suffix.lower() == ".tmdl"]
        description_updated = any(
            _description_updated(root, parent, commit, path) for path in tmdl_paths
        )
        entries.append(
            {
                "hash": commit,
                "url": _github_commit_url(commit),
                "subject": subject,
                "author": author,
                "committed_at": committed_at,
                "paths": paths,
                "tmdl_description_updated": (
                    "Yes" if description_updated else "No" if tmdl_paths else "Not applicable"
                ),
                "code_diffs": _code_diffs(root, parent, commit, paths, extractor),
            }
        )

    return {
        "since": since.isoformat(),
        "until": until.isoformat(),
        "commits": entries,
    }


def render_digest(report: dict[str, Any]) -> str:
    since = datetime.fromisoformat(report["since"]).strftime("%Y-%m-%d %H:%M UTC")
    until = datetime.fromisoformat(report["until"]).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        f"# Weekly PBIP Change Digest — {until[:10]}",
        "",
        f"**Commit window:** {since} to {until}",
        "",
    ]
    commits = report["commits"]
    if not commits:
        lines.extend(["No in-scope PBIP or semantic-model commits were found in this window.", ""])
        return "\n".join(lines)

    for entry in commits:
        commit_ref = f"[{entry['hash'][:10]}]({entry['url']})" if entry["url"] else f"`{entry['hash'][:10]}`"
        change_sentence = entry["subject"].strip()
        if change_sentence and change_sentence[-1] not in ".!?":
            change_sentence += "."
        lines.extend(
            [
                f"## {commit_ref} — {entry['subject']}",
                "",
                f"- **Change:** {change_sentence or 'Commit subject is empty.'}",
                f"- **Committed:** {entry['committed_at']} by {entry['author']}",
                f"- **TMDL description updated:** {entry['tmdl_description_updated']}",
                "- **Files:** " + ", ".join(f"`{path}`" for path in entry["paths"]),
            ]
        )
        for language, path, diff in entry["code_diffs"]:
            lines.extend(["", f"### {language.upper()} diff — `{path}`", "", f"```{language}", diff, "```"])
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    parser.add_argument("--output-dir", type=Path, default=Path("summaries/weekly"))
    parser.add_argument("--since-days", type=int, default=7)
    parser.add_argument("--as-of", help="UTC ISO timestamp, primarily for repeatable tests")
    parser.add_argument("--dry-run", action="store_true", help="print the digest without writing it")
    parser.add_argument("--json-report", type=Path, help="write a machine-readable run report")
    args = parser.parse_args()
    if args.since_days <= 0:
        parser.error("--since-days must be greater than zero")

    root = args.repo_root.resolve()
    until = datetime.fromisoformat(args.as_of) if args.as_of else datetime.now(timezone.utc)
    if until.tzinfo is None:
        until = until.replace(tzinfo=timezone.utc)
    since = until - timedelta(days=args.since_days)
    digest = build_digest(root, since, until)
    content = render_digest(digest)
    digest_path: Optional[Path] = None

    if digest["commits"] and not args.dry_run:
        output_dir = args.output_dir if args.output_dir.is_absolute() else root / args.output_dir
        digest_path = output_dir / f"weekly_pbip_changes_{until:%Y%m%d}.md"
        digest_path.parent.mkdir(parents=True, exist_ok=True)
        digest_path.write_text(content, encoding="utf-8")

    report = {
        "status": "changes" if digest["commits"] else "no_changes",
        "commit_count": len(digest["commits"]),
        "digest_path": digest_path.relative_to(root).as_posix() if digest_path else None,
        **digest,
    }
    if args.json_report:
        report_path = args.json_report.resolve()
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    if args.dry_run or not digest["commits"]:
        print(content, end="")
    else:
        print(f"Generated {report['digest_path']} with {report['commit_count']} in-scope commit(s).")


if __name__ == "__main__":
    main()
