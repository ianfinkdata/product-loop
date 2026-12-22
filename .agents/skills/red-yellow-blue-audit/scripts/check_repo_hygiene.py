#!/usr/bin/env python3
"""Deterministic, stdlib-only repo hygiene checker for product-loop CI and RYB audits.

Checks:
  1. Zero broken relative Markdown links across tracked .md files (outside fenced code blocks).
  2. Zero leaked credential tokens or real local user paths in tracked text files.
  3. Zero bare sqlite3.connect(...) calls missing mode=ro in read-only tools.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[4]

LINK_RX = re.compile(r"\[[^\]]+\]\(([^)#]+)(?:#[^)]*)?\)")
FENCE_RX = re.compile(r"```.*?```", re.S)

SECRET_RXS = [
    ("github_token", re.compile(r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("github_pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z\-_]{35}\b")),
    ("openai_key", re.compile(r"\bsk-[A-Za-z0-9]{20,}\b")),
    ("aws_access_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("private_key_header", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----")),
]

# Allowed doc-example placeholders and synthetic test fixtures
ALLOWLIST_PATH_LINES = {
    "AGENTS.md",
    "docs/red-yellow-blue-review-standard.md",
    ".agents/skills/red-yellow-blue-audit/SKILL.md",
    ".agents/skills/tmdl-model-expander/references/testing_and_validation.md",
    "products/hw-loop/feat/device-registry/delivery/tests/test_device_registry.py",
    "products/rocks-at-trains/feat/v1-holiday-arcade/delivery/test_game.mjs",
    "products/product-loop/enhance/ryb-audit-and-exec-brief/discovery/RYB_AUDIT_REPORT.md",
}

PRIVATE_PATH_RX = re.compile(
    r"(?:[A-Za-z]:[/\\]{1,2}(?:Users|Github|Desktop|OneDrive)[/\\][^\s\"'`<>)]+|"
    r"/(?:home|Users)/[A-Za-z0-9._-]+(?:/[^\s\"'`<>)]*)?)",
    re.I,
)

TEXT_EXTS = {
    ".py", ".sh", ".mjs", ".js", ".html", ".htm", ".md", ".json",
    ".tmdl", ".sql", ".yml", ".yaml", ".txt", ".pbip", ".pbism", ".pbir",
}


def tracked_files() -> list[str]:
    out = subprocess.check_output(["git", "-C", str(REPO_ROOT), "ls-files"], text=True)
    return [line for line in out.splitlines() if line]


def check_markdown_links(files: list[str]) -> list[str]:
    errors: list[str] = []
    for rel in files:
        if not rel.endswith(".md"):
            continue
        p = REPO_ROOT / rel
        if not p.is_file():
            continue
        text = FENCE_RX.sub("", p.read_text(encoding="utf-8", errors="replace"))
        for match in LINK_RX.finditer(text):
            target = match.group(1).strip()
            if target.startswith(("http://", "https://", "mailto:", "file://", "<")):
                continue
            if not (p.parent / target).resolve().exists():
                errors.append(f"[BROKEN LINK] {rel} -> {target}")
    return errors


def check_secrets_and_paths(files: list[str]) -> list[str]:
    errors: list[str] = []
    for rel in files:
        p = REPO_ROOT / rel
        if not p.is_file() or p.suffix.lower() not in TEXT_EXTS or rel.endswith(".base64.txt"):
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        for lineno, line in enumerate(text.splitlines(), 1):
            for name, rx in SECRET_RXS:
                if rx.search(line):
                    errors.append(f"[SECRET:{name}] {rel}:{lineno}")
            if rel in ALLOWLIST_PATH_LINES:
                continue
            for m in PRIVATE_PATH_RX.finditer(line):
                val = m.group(0)
                if val.lower().endswith(("...",)):
                    continue
                errors.append(f"[PRIVATE PATH] {rel}:{lineno}: {val}")
    return errors


def check_sqlite_readonly(files: list[str]) -> list[str]:
    errors: list[str] = []
    for rel in files:
        if not rel.endswith(".py") or rel.endswith("check_repo_hygiene.py") or "/tests/test_" in rel:
            continue
        p = REPO_ROOT / rel
        if not p.is_file():
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        for lineno, line in enumerate(text.splitlines(), 1):
            if "sqlite3.connect(" in line and "mode=ro" not in line and "uri=True" not in line:
                errors.append(f"[SQLITE RW] {rel}:{lineno}: {line.strip()}")
    return errors


def main() -> int:
    files = tracked_files()
    errors = [
        *check_markdown_links(files),
        *check_secrets_and_paths(files),
        *check_sqlite_readonly(files),
    ]
    if errors:
        for err in errors:
            print(err)
        print(f"\nHygiene check FAILED with {len(errors)} finding(s).")
        return 1
    print(f"Hygiene check PASSED across {len(files)} tracked files (0 broken links, 0 secrets/paths, 0 RW sqlite3 connects).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
