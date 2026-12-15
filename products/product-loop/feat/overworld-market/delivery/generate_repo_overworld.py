#!/usr/bin/env python3
"""
generate_repo_overworld.py - Single-File Offline Overworld HTML Generator.

Supports two modes via --mode:
  - pbip (default): Scans tmdl-py-scripts read-only (README.md, PBIP_Tools/,
    PBIP_Files/, scripts/, summaries/INDEX.md, data/, discovery/, .agents/skills/)
    and builds the PBIP Overworld prototype.
  - product-loop: PBIP-agnostic public-spinout mode (public-spinout-manifest.md §3A)
    with Door 0 (The Product Loop), Door 1 (PBIP Workbench), Door 2 (Itsy-Bitsy
    Bites), Door 3 (UT2004 Mod2004), and Door 4 (Agent Skills catalog).

Features:
  - Retro splash screen with 1-click "Jump Straight to Products" bypass button
  - 2D side-view Overworld with stick-figure avatar and platform doors
  - Toggleable Mind-Map overlay (M) & Skill Book soft-unlock tracker (K, localStorage)
  - 3-way control parity: Mouse/Click, Full Keyboard, and Offline Plain-English Prompt Bar

Standard library only (Python 3.9+). Strictly read-only on all repository fixtures.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import pathlib
import re
import webbrowser
from typing import Any, Dict, List, Tuple

_THIS_FILE = pathlib.Path(__file__).resolve()
REPO_ROOT = next(
    (p for p in _THIS_FILE.parents if (p / ".agents").is_dir() or (p / "README.md").is_file()),
    _THIS_FILE.parent.parent,
)
DEFAULT_OUTPUT = (
    REPO_ROOT / "discovery" / "prototypes" / "repo-overworld" / "pbip_overworld.html"
)


# ---------------------------------------------------------------------------
# Curated plain-English metadata (grounded in real repo files)
# ---------------------------------------------------------------------------

TOOL_CATALOG_META: Dict[str, Dict[str, str]] = {
    "pbip_template_gallery.html": {
        "friendly_name": "Report Template Gallery",
        "category": "Preview & Mockups",
        "audience": "Product Partners & BI Analysts",
        "plain_summary": (
            "Browse lo-fi wireframe thumbnails of every Power BI report in this repo "
            "using a simple 3-up carousel—no Power BI Desktop required."
        ),
        "skill_id": "pbir-template-engine",
    },
    "visual_template_mockup.html": {
        "friendly_name": "Interactive Sales Report Mockup",
        "category": "Preview & Mockups",
        "audience": "Stakeholders & Analysts",
        "plain_summary": (
            "Open a clickable, browser-based preview of the Crossfilter Sales report "
            "to inspect page layouts and visuals without installing anything."
        ),
        "skill_id": "pbir-mockup-generator",
    },
    "pbir_layout_editor.html": {
        "friendly_name": "Desktop 16:9 Visual Layout Editor",
        "category": "Layout Editors",
        "audience": "BI Analysts & Designers",
        "plain_summary": (
            "Sketch and adjust desktop Power BI report visual boxes on a 16:9 canvas "
            "and export clean layout coordinates."
        ),
        "skill_id": "pbir-mockup-generator",
    },
    "pbir_mobile_layout_editor.html": {
        "friendly_name": "Mobile Portrait Layout Editor",
        "category": "Layout Editors",
        "audience": "BI Analysts & Mobile Reviewers",
        "plain_summary": (
            "Design and test phone-friendly portrait report layouts so key KPIs stay "
            "readable on smaller screens."
        ),
        "skill_id": "pbir-mockup-generator",
    },
    "pbir_theme_generator.html": {
        "friendly_name": "Accessible Desktop Theme Studio",
        "category": "Accessible Themes",
        "audience": "Designers & BI Teams",
        "plain_summary": (
            "Build high-contrast, accessibility-checked Power BI color themes with a "
            "guided color picker and real-time contrast coaching."
        ),
        "skill_id": "embed-base64-background",
    },
    "pbir_mobile_theme_generator.html": {
        "friendly_name": "Mobile Theme & Contrast Studio",
        "category": "Accessible Themes",
        "audience": "Designers & Mobile Reviewers",
        "plain_summary": (
            "Preview and tune Power BI color contrast specifically for mobile screens "
            "using a touch-friendly dock."
        ),
        "skill_id": "embed-base64-background",
    },
}

SKILL_META: Dict[str, Dict[str, Any]] = {
    "pbir-mockup-generator": {
        "door_id": "door-1",
        "episode": "Episode I (Unlocked)",
        "friendly_title": "Visual Mockup Generator",
        "plain_summary": (
            "Turns Power BI report folders into clickable HTML previews you can QA in "
            "any web browser without opening Power BI Desktop."
        ),
        "when_to_use": "When you want stakeholders to review report layouts quickly in a browser.",
    },
    "pbir-template-engine": {
        "door_id": "door-1",
        "episode": "Episode I (Unlocked)",
        "friendly_title": "Report Template Engine",
        "plain_summary": (
            "Extracts reusable report templates from existing Power BI projects and "
            "re-applies them onto new datasets or slots visuals across reports."
        ),
        "when_to_use": "When you want to reuse a proven report layout with a brand-new dataset.",
    },
    "embed-base64-background": {
        "door_id": "door-1",
        "episode": "Episode I (Unlocked)",
        "friendly_title": "Theme Background Embedder",
        "plain_summary": (
            "Packages a background image directly inside a Power BI theme or template "
            "file so visuals stay crisp and portable everywhere."
        ),
        "when_to_use": "When branding a Power BI theme with a custom background image.",
    },
    "pbip-summary": {
        "door_id": "door-2",
        "episode": "Episode II (Shareware Locked)",
        "friendly_title": "PBIP Project Summarizer",
        "plain_summary": (
            "Inventories report pages, visuals, tables, measures, and relationships "
            "into a concise summary without dumping huge raw files."
        ),
        "when_to_use": "When someone asks 'What is inside this Power BI project?'",
    },
    "tmdl-model-expander": {
        "door_id": "door-2",
        "episode": "Episode II (Shareware Locked)",
        "friendly_title": "Semantic Model Expander",
        "plain_summary": (
            "Audits and enriches Power BI semantic models with descriptions, business "
            "measures, and controlled cross-filtering patterns."
        ),
        "when_to_use": "When documenting or expanding a semantic model safely.",
    },
    "chat-to-query": {
        "door_id": "door-4",
        "episode": "Episode IV (Shareware Locked)",
        "friendly_title": "Chat-to-Query SQLite Explorer",
        "plain_summary": (
            "Turns plain-English questions into verified, read-only queries against "
            "local sample SQLite databases."
        ),
        "when_to_use": "When exploring sample datasets without writing SQL by hand.",
    },
    "db-lofi-eda": {
        "door_id": "door-4",
        "episode": "Episode IV (Shareware Locked)",
        "friendly_title": "Lo-Fi Database Explorer (EDA)",
        "plain_summary": (
            "Generates a quick Markdown profile of a local SQLite database paired with "
            "wireframe sketches modeled after its PBIP report."
        ),
        "when_to_use": "When profiling a new database before building visuals.",
    },
}

COMING_SOON_SKILL_IDS = frozenset(
    {
        "chat-to-query",
        "db-lofi-eda",
        "github-issues",
        "pbip-summary",
        "tmdl-model-expander",
    }
)

PRODUCT_LOOP_CORE_SKILLS: List[Dict[str, Any]] = [
    {
        "id": "prd-brd-requirements",
        "stage": "1. Discover (Define)",
        "name": "PRD / BRD Requirements",
        "door_id": "door-0",
        "episode": "Core Product Loop",
        "v1_unlockable": True,
        "core_loop": True,
        "plain_summary": (
            "Standalone requirements & Definition-of-Done skill that frames user value, "
            "scope boundaries, and embeds the Red / Yellow / Blue promotion gate & learn table."
        ),
        "when_to_use": "At the start of any feature or product to align scope and acceptance criteria.",
        "technical_desc": "R1 (Define): Canonical Lean & Split PRD/BRD templates with Audit Results table.",
        "repo_path": ".agents/skills/prd-brd-requirements/SKILL.md",
    },
    {
        "id": "product-prototype-loop",
        "stage": "2. Prototype (Build)",
        "name": "Product Prototype Loop",
        "door_id": "door-0",
        "episode": "Core Product Loop",
        "v1_unlockable": True,
        "core_loop": True,
        "plain_summary": (
            "4-role subagent prototyping loop that turns a PRD/BRD into the cheapest "
            "useful working artifact, scores observations, and hands off to audit."
        ),
        "when_to_use": "When rapidly building and validating a lo-fi or hi-fi prototype.",
        "technical_desc": "R1 (Build): Consumes PRD/BRD, runs iterative build/verify, hands off at Phase 4.",
        "repo_path": ".agents/skills/product-prototype-loop/SKILL.md",
    },
    {
        "id": "red-yellow-blue-audit",
        "stage": "3. Gate (Audit)",
        "name": "Red / Yellow / Blue Audit",
        "door_id": "door-0",
        "episode": "Core Product Loop",
        "v1_unlockable": True,
        "core_loop": True,
        "plain_summary": (
            "Standalone review skill running blocking Red (Security & Hardening) and "
            "Yellow (Product & Simplicity) gates before promotion, plus non-blocking "
            "Blue (Learn & Improve) notes that feed the next loop."
        ),
        "when_to_use": "Before promoting any prototype to production, CI/CD, or a public repository.",
        "technical_desc": "R1 (Audit & Gate): Records Red/Yellow PASS/FAIL verdicts and Blue Learn & Improve notes in the PRD/BRD.",
        "repo_path": ".agents/skills/red-yellow-blue-audit/SKILL.md",
    },
]


# ---------------------------------------------------------------------------
# Read-only repository collectors
# ---------------------------------------------------------------------------

def _read_text(path: pathlib.Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _extract_markdown_section(md_text: str, heading: str) -> str:
    """Return plain-text paragraphs under a level-2 markdown heading."""
    pattern = re.compile(
        rf"^##\s+{re.escape(heading)}\s*$(.*?)(?=^##\s+|\Z)",
        re.MULTILINE | re.DOTALL,
    )
    match = pattern.search(md_text)
    if not match:
        return ""
    body = match.group(1).strip()
    # Keep concise, readable plain text (strip backticks/markdown emphasis)
    body = re.sub(r"`([^`]+)`", r"\1", body)
    body = re.sub(r"\*\*([^*]+)\*\*", r"\1", body)
    return body.strip()


def _parse_frontmatter(md_text: str) -> Dict[str, str]:
    """Minimal YAML frontmatter extractor for SKILL.md files (stdlib only)."""
    if not md_text.startswith("---"):
        return {}
    parts = md_text.split("---", 2)
    if len(parts) < 3:
        return {}
    raw = parts[1]
    result: Dict[str, str] = {}
    current_key = ""
    buf: List[str] = []
    for line in raw.splitlines():
        if re.match(r"^[A-Za-z0-9_-]+:\s*", line):
            if current_key:
                result[current_key] = " ".join(buf).strip()
            key, val = line.split(":", 1)
            current_key = key.strip()
            val = val.strip()
            buf = [] if val in (">-", ">", "|", "|-") else [val]
        elif current_key and line.startswith((" ", "\t")):
            buf.append(line.strip())
    if current_key:
        result[current_key] = " ".join(buf).strip()
    return result


def collect_readme_tutorial(repo_root: pathlib.Path) -> Dict[str, Any]:
    readme_path = repo_root / "README.md"
    md = _read_text(readme_path) if readme_path.exists() else ""
    why_exists = _extract_markdown_section(md, "Why this project exists")
    for_product = _extract_markdown_section(md, "For the product people")
    for_engineers = _extract_markdown_section(md, "For the engineers")

    # Clean bullet lines into readable sentences for non-technical cards
    def first_paragraphs(text: str, max_chars: int = 520) -> str:
        if not text:
            return ""
        cleaned = re.sub(r"\n{3,}", "\n\n", text).strip()
        if len(cleaned) <= max_chars:
            return cleaned
        return cleaned[: max_chars - 1].rsplit(" ", 1)[0] + "…"

    return {
        "source_path": "README.md",
        "plain_overview": (
            first_paragraphs(for_product)
            or "This repository turns opaque Power BI projects into clear, visual tools "
            "and traceable stories—so both product teams and engineers can see where "
            "report numbers come from without guesswork."
        ),
        "why_exists": (
            first_paragraphs(why_exists)
            or "Power BI projects spread logic across SQL queries, Power Query steps, "
            "semantic models, and report visuals. This toolkit makes every layer easy "
            "to inspect."
        ),
        "engineer_notes": (
            first_paragraphs(for_engineers)
            or "Extracts Power Query M, restores SQL, maps PBIR visual bindings, and "
            "provides standalone HTML editors and reusable template engines."
        ),
        "lineage_steps": [
            {"label": "1. Source SQL", "desc": "Original database queries & tables"},
            {"label": "2. Power Query M", "desc": "Data shaping & transformation steps"},
            {"label": "3. Semantic Model", "desc": "Tables, relationships & DAX measures"},
            {"label": "4. Report Visuals", "desc": "Interactive charts, layouts & themes"},
        ],
    }


def collect_pbip_tools(
    repo_root: pathlib.Path, output_dir: pathlib.Path, mode: str = "pbip"
) -> Dict[str, Any]:
    html_files: List[pathlib.Path] = []
    tmpl_files: List[pathlib.Path] = []
    repo_rel_dir = "PBIP_Tools"

    if mode == "product-loop":
        pbip_product_dir = repo_root / "products" / "pbip-workbench"
        feature_deliveries = (
            sorted(
                list(pbip_product_dir.glob("feat/*/delivery"))
                + list(pbip_product_dir.glob("enhance/*/delivery"))
                + list(pbip_product_dir.glob("fix/*/delivery"))
                + list(pbip_product_dir.glob("*/delivery"))
            )
            if pbip_product_dir.is_dir()
            else []
        )
        nested_tools = pbip_product_dir / "PBIP_Tools"
        if feature_deliveries:
            repo_rel_dir = "products/pbip-workbench"
            for delivery_dir in feature_deliveries:
                if delivery_dir.is_dir():
                    html_files.extend(sorted(delivery_dir.glob("*.html")))
                    tmpl_dir = delivery_dir / "templates"
                    if tmpl_dir.is_dir():
                        tmpl_files.extend(sorted(tmpl_dir.glob("*.json")))
        elif nested_tools.is_dir():
            repo_rel_dir = "products/pbip-workbench/PBIP_Tools"
            html_files = sorted(nested_tools.glob("*.html"))
            tmpl_dir = nested_tools / "templates"
            if tmpl_dir.is_dir():
                tmpl_files = sorted(tmpl_dir.glob("*.json"))
        else:
            tools_dir = repo_root / "PBIP_Tools"
            if tools_dir.is_dir():
                html_files = sorted(tools_dir.glob("*.html"))
                tmpl_dir = tools_dir / "templates"
                if tmpl_dir.is_dir():
                    tmpl_files = sorted(tmpl_dir.glob("*.json"))
    else:
        tools_dir = repo_root / "PBIP_Tools"
        if tools_dir.is_dir():
            html_files = sorted(tools_dir.glob("*.html"))
            tmpl_dir = tools_dir / "templates"
            if tmpl_dir.is_dir():
                tmpl_files = sorted(tmpl_dir.glob("*.json"))

    tools: List[Dict[str, Any]] = []
    for html_file in sorted(html_files, key=lambda p: p.name):
        head = _read_text(html_file)[:2400]
        m = re.search(r"<title>(.*?)</title>", head, re.IGNORECASE | re.DOTALL)
        raw_title = html.unescape(m.group(1).strip()) if m else html_file.stem
        meta = TOOL_CATALOG_META.get(
            html_file.name,
            {
                "friendly_name": html_file.stem.replace("_", " ").title(),
                "category": "Browser Tools",
                "audience": "All Explorers",
                "plain_summary": f"Standalone browser utility ({raw_title}).",
                "skill_id": "pbir-mockup-generator",
            },
        )
        rel_href = pathlib.Path(
            os.path.relpath(html_file, output_dir)
        ).as_posix()
        rel_repo_path = html_file.relative_to(repo_root).as_posix()
        tools.append(
            {
                "id": html_file.stem,
                "filename": html_file.name,
                "repo_path": rel_repo_path,
                "href": rel_href,
                "raw_title": raw_title,
                "friendly_name": meta["friendly_name"],
                "category": meta["category"],
                "audience": meta["audience"],
                "plain_summary": meta["plain_summary"],
                "skill_id": meta["skill_id"],
            }
        )

    templates: List[Dict[str, str]] = []
    for tmpl in sorted(tmpl_files, key=lambda p: p.name):
        templates.append(
            {
                "filename": tmpl.name,
                "repo_path": tmpl.relative_to(repo_root).as_posix(),
                "plain_summary": (
                    "Mobile portrait layout blueprint"
                    if "mobile" in tmpl.name.lower()
                    else "Reusable Power BI report layout template"
                ),
            }
        )

    return {"tools": tools, "templates": templates, "repo_rel_dir": repo_rel_dir}


def collect_skills(repo_root: pathlib.Path, mode: str = "pbip") -> List[Dict[str, Any]]:
    skills_dir = repo_root / ".agents" / "skills"
    if mode == "product-loop":
        discovered_by_id: Dict[str, Dict[str, Any]] = {}
        if skills_dir.is_dir():
            for skill_md in sorted(skills_dir.glob("*/SKILL.md")):
                fm = _parse_frontmatter(_read_text(skill_md))
                sid = fm.get("name") or skill_md.parent.name
                meta = SKILL_META.get(sid)
                is_coming_soon = sid in COMING_SOON_SKILL_IDS
                discovered_by_id[sid] = {
                    "id": sid,
                    "name": meta["friendly_title"] if meta else sid.replace("-", " ").title(),
                    "door_id": "door-1" if (meta and meta["door_id"] == "door-1") else "door-4",
                    "episode": (
                        "Coming Soon (Blue Team — Learn & Improve)"
                        if is_coming_soon
                        else (
                            "Aisle 1 · PBIP Workbench"
                            if (meta and meta["door_id"] == "door-1")
                            else "Agent Skills Catalog"
                        )
                    ),
                    "v1_unlockable": not is_coming_soon,
                    "coming_soon": is_coming_soon,
                    "core_loop": False,
                    "discovered_in_repo": True,
                    "plain_summary": (
                        meta["plain_summary"]
                        if meta
                        else (fm.get("description") or "Reusable agent skill.")
                    ),
                    "when_to_use": (
                        "Interactive walkthrough planned in a future Blue Team iteration; usable via CLI/agent today."
                        if is_coming_soon
                        else (
                            meta["when_to_use"]
                            if meta
                            else "Invoke directly from .agents/skills/ whenever this workflow applies."
                        )
                    ),
                    "technical_desc": fm.get("description", ""),
                    "repo_path": f".agents/skills/{skill_md.parent.name}/SKILL.md",
                }

        skills: List[Dict[str, Any]] = []
        for core in PRODUCT_LOOP_CORE_SKILLS:
            entry = dict(core)
            entry["coming_soon"] = False
            if core["id"] in discovered_by_id:
                disc = discovered_by_id.pop(core["id"])
                entry["discovered_in_repo"] = True
                if disc.get("technical_desc"):
                    entry["technical_desc"] = disc["technical_desc"]
                entry["repo_path"] = disc["repo_path"]
            else:
                entry["discovered_in_repo"] = False
            skills.append(entry)

        for sid in sorted(discovered_by_id.keys()):
            skills.append(discovered_by_id[sid])

        skill_order = {
            "prd-brd-requirements": 1,
            "product-prototype-loop": 2,
            "red-yellow-blue-audit": 3,
            "pbir-template-engine": 4,
            "pbip-summary": 5,
            "tmdl-model-expander": 6,
            "pbir-mockup-generator": 7,
            "embed-base64-background": 8,
            "db-lofi-eda": 9,
            "chat-to-query": 10,
        }
        skills.sort(key=lambda s: (skill_order.get(s["id"], 9.5), s["id"]))
        return skills

    skills = [
        {
            "id": "overworld-navigator",
            "name": "Overworld Navigator",
            "door_id": "door-0",
            "episode": "Episode I (Unlocked)",
            "v1_unlockable": True,
            "plain_summary": (
                "Starter orientation badge proving you know how to explore this "
                "repository using clicks, keyboard controls, the Mind-Map, or prompts."
            ),
            "when_to_use": "Unlocked automatically when you visit Door 0 (Tutorial Hall).",
            "technical_desc": "In-game onboarding milestone backed by README.md.",
            "repo_path": "README.md",
        }
    ]
    if skills_dir.is_dir():
        for skill_md in sorted(skills_dir.glob("*/SKILL.md")):
            fm = _parse_frontmatter(_read_text(skill_md))
            sid = fm.get("name") or skill_md.parent.name
            meta = SKILL_META.get(
                sid,
                {
                    "door_id": "door-3",
                    "episode": "Future Episode (Shareware Locked)",
                    "friendly_title": sid.replace("-", " ").title(),
                    "plain_summary": fm.get("description", "Reusable agent skill."),
                    "when_to_use": "Available in future Overworld episodes.",
                },
            )
            skills.append(
                {
                    "id": sid,
                    "name": meta["friendly_title"],
                    "door_id": meta["door_id"],
                    "episode": meta["episode"],
                    "v1_unlockable": meta["door_id"] in ("door-0", "door-1"),
                    "plain_summary": meta["plain_summary"],
                    "when_to_use": meta["when_to_use"],
                    "technical_desc": fm.get("description", ""),
                    "repo_path": f".agents/skills/{skill_md.parent.name}/SKILL.md",
                }
            )
    return skills


def collect_product_loop_showcases(
    repo_root: pathlib.Path, output_dir: pathlib.Path
) -> Dict[str, Any]:
    bites_dir = repo_root / "products" / "itsy-bitsy-bites"
    feature_indices = (
        sorted(
            list(bites_dir.glob("feat/*/delivery/index.html"))
            + list(bites_dir.glob("*/delivery/index.html"))
        )
        if bites_dir.is_dir()
        else []
    )
    if feature_indices:
        bites_index = feature_indices[0]
        bites_repo_path = bites_index.relative_to(repo_root).as_posix()
        feature_root = bites_index.parent.parent
        bites_artifacts = sorted(
            p.relative_to(feature_root).as_posix()
            for lane in ("discovery", "delivery")
            if (feature_root / lane).is_dir()
            for p in (feature_root / lane).iterdir()
            if p.is_file()
        )
    else:
        bites_index = bites_dir / "index.html"
        bites_repo_path = "products/itsy-bitsy-bites/feat/v1-spider-sim/delivery/index.html"
        bites_artifacts = (
            sorted(p.name for p in bites_dir.iterdir() if p.is_file())
            if bites_dir.is_dir() and any(bites_dir.iterdir())
            else [
                "delivery/index.html (single-file offline HTML/JS game MVP)",
                "delivery/test_sim.mjs (94-assertion headless test suite)",
                "discovery/{PRD_BRD,SPEC,MARKET_RESEARCH,AGENTS_BRIEF}.md",
            ]
        )

    bites_playable = bites_index.is_file()
    bites_href = (
        pathlib.Path(os.path.relpath(bites_index, output_dir)).as_posix()
        if bites_playable
        else ""
    )

    rocks_dir = repo_root / "products" / "rocks-at-trains"
    rocks_indices = (
        sorted(
            list(rocks_dir.glob("feat/*/delivery/index.html"))
            + list(rocks_dir.glob("*/delivery/index.html"))
        )
        if rocks_dir.is_dir()
        else []
    )
    if rocks_indices:
        rocks_index = rocks_indices[0]
        rocks_repo_path = rocks_index.relative_to(repo_root).as_posix()
        rocks_feature_root = rocks_index.parent.parent
        rocks_artifacts = sorted(
            p.relative_to(rocks_feature_root).as_posix()
            for lane in ("discovery", "delivery")
            if (rocks_feature_root / lane).is_dir()
            for p in (rocks_feature_root / lane).iterdir()
            if p.is_file()
        )
    else:
        rocks_index = rocks_dir / "index.html"
        rocks_repo_path = "products/rocks-at-trains/feat/v1-holiday-arcade/delivery/index.html"
        rocks_artifacts = (
            sorted(p.name for p in rocks_dir.iterdir() if p.is_file())
            if rocks_dir.is_dir() and any(rocks_dir.iterdir())
            else [
                "delivery/index.html (single-file offline HTML5 Canvas + Web Audio game)",
                "delivery/test_game.mjs (19-assertion dual-runtime test suite)",
                "discovery/{PRD_BRD,SPEC,MARKET_RESEARCH,AGENTS_BRIEF}.md",
            ]
        )

    rocks_playable = rocks_index.is_file()
    rocks_href = (
        pathlib.Path(os.path.relpath(rocks_index, output_dir)).as_posix()
        if rocks_playable
        else ""
    )

    return {
        "stages": [
            {
                "label": "1. Discover",
                "skill_id": "prd-brd-requirements",
                "desc": "Frame user value, Definition of Done & promotion gates in a lean PRD/BRD.",
            },
            {
                "label": "2. Prototype",
                "skill_id": "product-prototype-loop",
                "desc": "Build the cheapest useful working artifact via 4-role subagent loops.",
            },
            {
                "label": "3. Gate",
                "skill_id": "red-yellow-blue-audit",
                "desc": "Pass Red (Security & Hardening) and Yellow (Product & Simplicity) gates before promotion.",
            },
            {
                "label": "4. Learn",
                "skill_id": "",
                "desc": "Log Blue (Learn & Improve) ideas & reusable lessons (RECALL → PLAN → ACT → VERIFY → REFLECT) — often sparking a new Discover cycle.",
            },
        ],
        "core_skills": PRODUCT_LOOP_CORE_SKILLS,
        "itsy_bitsy_bites": {
            "title": "Itsy-Bitsy Bites",
            "subtitle": "Showcase 2 · Rapid Game MVP (Offline Single-File HTML/JS)",
            "playable": bites_playable,
            "href": bites_href,
            "repo_path": bites_repo_path,
            "summary": (
                "A cozy, zero-dependency browser spider simulation built end-to-end "
                "through the Product Development Loop—from market research and PRD/BRD "
                "through a 94-assertion headless test suite."
            ),
            "highlights": [
                "100% offline single-file HTML/JS with zero external calls or trackers.",
                "Verified by a 94-assertion headless simulation suite (test_sim.mjs).",
                "Full Phase 0–4 artifact trail: PRD/BRD, SPEC, Market Research & Agent Brief.",
            ],
            "artifacts": bites_artifacts,
        },
        "rocks_at_trains": {
            "title": "Rocks @ Trains",
            "subtitle": "Showcase 3 · Holiday Arcade Gallery Shooter (Offline Canvas + Web Audio)",
            "playable": rocks_playable,
            "href": rocks_href,
            "repo_path": rocks_repo_path,
            "summary": (
                "A festive, mid-morning snowy Philadelphia rail-yard arcade gallery shooter "
                "with 2-track parabolic rock-throwing physics, 6 train car types, procedural "
                "Web Audio SFX, and a 75-second holiday rush."
            ),
            "highlights": [
                "100% offline single-file HTML5 Canvas + Web Audio with zero external CDNs or trackers.",
                "Verified by a 19-assertion dual-runtime (Node + GJS) suite (test_game.mjs) & Red → Yellow → Blue gate.",
                "Full Phase 0–4 multi-agent loop trail: PRD/BRD, SPEC, Market Research & Agent Brief.",
            ],
            "artifacts": rocks_artifacts,
        },
        "ut2004_mod": {
            "title": "UT2004 Mod2004",
            "subtitle": "Showcase 4 · Self-Improvement Loop Case Study (External Repo)",
            "external_url": "https://github.com/ianfinkdata/unreal",
            "summary": (
                "Public Unreal Tournament 2004 mod repository demonstrating how an "
                "automated ucc compiler/test oracle paired with a 5-stage self-improvement "
                "loop drives reliable iterative delivery."
            ),
            "loop_stages": [
                {"label": "1. RECALL", "desc": "Load prior lessons & known constraints"},
                {"label": "2. PLAN", "desc": "Scope minimal change with test oracle"},
                {"label": "3. ACT", "desc": "Implement focused UnrealScript edits"},
                {"label": "4. VERIFY", "desc": "Run automated ucc build & check oracle"},
                {"label": "5. REFLECT", "desc": "Promote repeatable lessons after 2 runs"},
            ],
            "highlights": [
                "Linked externally (REFERENCE_ONLY) — zero binary or .uc duplication.",
                "Origin of the 5-stage RECALL → PLAN → ACT → VERIFY → REFLECT loop.",
                "Demonstrates 2-experiment lesson promotion backed by an automated oracle.",
            ],
        },
    }


def collect_live_counts(repo_root: pathlib.Path) -> Dict[str, Any]:
    # PBIP_Files
    pbip_dir = repo_root / "PBIP_Files"
    active_pbips: List[str] = []
    legacy_pbips: List[str] = []
    if pbip_dir.is_dir():
        for p in sorted(pbip_dir.rglob("*.pbip")):
            rel_parts = p.relative_to(pbip_dir).parts
            if "legacy" in rel_parts:
                legacy_pbips.append(p.stem)
            else:
                active_pbips.append(p.stem)

    # scripts/
    scripts_dir = repo_root / "scripts"
    script_files: List[str] = []
    if scripts_dir.is_dir():
        for p in sorted(scripts_dir.iterdir()):
            if p.is_file() and p.suffix in (".py", ".sh"):
                script_files.append(p.name)

    # summaries/INDEX.md
    index_path = repo_root / "summaries" / "INDEX.md"
    summary_stats = {
        "projects": len(active_pbips) + len(legacy_pbips),
        "tables": 0,
        "columns": 0,
        "measures": 0,
        "relationships": 0,
        "report_pages": 0,
    }
    if index_path.exists():
        idx_txt = _read_text(index_path)
        m_proj = re.search(r"Cataloged Projects:\*\*\s*(\d+)", idx_txt)
        if m_proj:
            summary_stats["projects"] = int(m_proj.group(1))
        m_tot = re.search(
            r"Totals:\*\*\s*(\d+)\s+tables,\s*(\d+)\s+columns,\s*(\d+)\s+measures,"
            r"\s*(\d+)\s+relationships,\s*(\d+)\s+report pages",
            idx_txt,
        )
        if m_tot:
            summary_stats["tables"] = int(m_tot.group(1))
            summary_stats["columns"] = int(m_tot.group(2))
            summary_stats["measures"] = int(m_tot.group(3))
            summary_stats["relationships"] = int(m_tot.group(4))
            summary_stats["report_pages"] = int(m_tot.group(5))

    # data/
    data_dir = repo_root / "data"
    dbs = sorted(p.name for p in data_dir.glob("*.db")) if data_dir.is_dir() else []

    # discovery/
    req_dir = repo_root / "discovery" / "requirements"
    proto_dir = repo_root / "discovery" / "prototypes"
    req_docs = (
        sorted(
            p.name
            for p in req_dir.glob("*.md")
            if not p.name.endswith("_template.md")
        )
        if req_dir.is_dir()
        else []
    )
    proto_folders = (
        sorted(p.name for p in proto_dir.iterdir() if p.is_dir())
        if proto_dir.is_dir()
        else []
    )

    return {
        "active_pbips": active_pbips,
        "legacy_pbips": legacy_pbips,
        "script_files": script_files,
        "summary_stats": summary_stats,
        "dbs": dbs,
        "req_docs": req_docs,
        "proto_folders": proto_folders,
    }


def build_snapshot(
    repo_root: pathlib.Path, output_dir: pathlib.Path, mode: str = "pbip"
) -> Dict[str, Any]:
    if mode not in ("pbip", "product-loop"):
        raise ValueError(f"Unsupported mode: {mode!r}")

    tutorial = collect_readme_tutorial(repo_root)
    pbip_tools = collect_pbip_tools(repo_root, output_dir, mode=mode)
    skills = collect_skills(repo_root, mode=mode)

    if mode == "product-loop":
        product_loop = collect_product_loop_showcases(repo_root, output_dir)
        bites = product_loop["itsy_bitsy_bites"]
        rocks = product_loop["rocks_at_trains"]
        discovered_count = sum(1 for s in skills if s.get("discovered_in_repo"))
        coming_soon_count = sum(1 for s in skills if s.get("coming_soon"))
        doors: List[Dict[str, Any]] = [
            {
                "id": "door-0",
                "number": 0,
                "code": "A0",
                "kind": "product-loop",
                "title": "The Product Loop (Store Directory)",
                "short_label": "THE LOOP",
                "repo_folder": ".agents/skills/ (3 core loop skills)",
                "status": "open",
                "episode": "Aisle 0 · Discover → Prototype → Gate → Learn",
                "x": 150,
                "y": 0,
                "platform": None,
                "tagline": (
                    "3 composable skills (prd-brd-requirements, product-prototype-loop, "
                    "red-yellow-blue-audit) powering Discover → Prototype → Gate → Learn."
                ),
                "aliases": [
                    "aisle 0", "a0", "door 0", "0", "d0", "store directory", "directory",
                    "product loop", "the product loop", "the loop", "loop",
                    "open product loop", "discover", "prototype", "gate", "learn",
                    "tutorial", "start", "intro",
                ],
                "counts_badge": "4 stages · 3 composable skills",
                "unlocks_skills": [
                    "prd-brd-requirements",
                    "product-prototype-loop",
                    "red-yellow-blue-audit",
                ],
            },
            {
                "id": "door-1",
                "number": 1,
                "code": "A1",
                "kind": "pbip-workbench",
                "title": "PBIP Workbench Shelf",
                "short_label": "PBIP SHELF",
                "repo_folder": f"{pbip_tools['repo_rel_dir']}/",
                "status": "open",
                "episode": "Showcase 1 · Enterprise BI & Analytics Tools",
                "x": 315,
                "y": 64,
                "platform": {"x": 245, "w": 140, "y": 64},
                "tagline": (
                    f"{len(pbip_tools['tools'])} browser tools & "
                    f"{len(pbip_tools['templates'])} templates for Power BI PBIR prototyping."
                ),
                "aliases": [
                    "aisle 1", "a1", "shelf 1", "door 1", "1", "d1", "pbip workbench",
                    "pbip workbench shelf", "pbip shelf", "open pbip workbench",
                    "workbench", "pbip", "pbip tools", "tools", "bi", "analytics",
                    "showcase 1",
                ],
                "counts_badge": f"{len(pbip_tools['tools'])} tools · {len(pbip_tools['templates'])} templates",
                "unlocks_skills": [
                    "pbir-mockup-generator",
                    "pbir-template-engine",
                    "embed-base64-background",
                ],
            },
            {
                "id": "door-2",
                "number": 2,
                "code": "A2",
                "kind": "itsy-bitsy-bites",
                "title": "Itsy-Bitsy Bites Shelf",
                "short_label": "BITES SHELF",
                "repo_folder": "products/itsy-bitsy-bites/",
                "status": "open",
                "episode": "Showcase 2 · Rapid Game MVP",
                "x": 475,
                "y": 0,
                "platform": None,
                "tagline": (
                    "Playable single-file offline spider sim MVP — click to launch!"
                    if bites["playable"]
                    else "Rapid game MVP showcase: offline HTML/JS spider sim + 94-assertion test suite."
                ),
                "aliases": [
                    "aisle 2", "a2", "shelf 2", "door 2", "2", "d2",
                    "itsy-bitsy bites", "itsy-bitsy bites shelf", "itsy bitsy bites",
                    "bites shelf", "itsy-bitsy", "itsy", "bites", "spider",
                    "game", "mvp", "showcase 2",
                ],
                "counts_badge": "Playable locally" if bites["playable"] else "Showcase preview",
                "unlocks_skills": [],
            },
            {
                "id": "door-3",
                "number": 3,
                "code": "A3",
                "kind": "rocks-at-trains",
                "title": "Rocks @ Trains Shelf",
                "short_label": "ROCKS@TRAINS",
                "repo_folder": "products/rocks-at-trains/",
                "status": "open",
                "episode": "Showcase 3 · Holiday Arcade Gallery Shooter",
                "x": 635,
                "y": 64,
                "platform": {"x": 565, "w": 140, "y": 64},
                "tagline": (
                    "Playable mid-morning Philly rail-yard holiday arcade shooter — click to launch!"
                    if rocks["playable"]
                    else "Holiday arcade gallery shooter: offline HTML5 Canvas + Web Audio + 19-assertion test suite."
                ),
                "aliases": [
                    "aisle 3", "a3", "shelf 3", "door 3", "3", "d3",
                    "rocks @ trains", "rocks at trains", "rocks-at-trains",
                    "rocks @ trains shelf", "rocks", "trains", "train",
                    "holiday", "christmas", "arcade", "showcase 3",
                ],
                "counts_badge": "Playable locally" if rocks["playable"] else "Showcase preview",
                "unlocks_skills": [],
            },
            {
                "id": "door-4",
                "number": 4,
                "code": "A4",
                "kind": "ut2004-mod",
                "title": "UT2004 Mod2004 Partner Aisle",
                "short_label": "UT2004 AISLE",
                "repo_folder": "https://github.com/ianfinkdata/unreal",
                "status": "open",
                "episode": "Showcase 4 · Self-Improvement Loop Case Study",
                "x": 790,
                "y": 0,
                "platform": None,
                "tagline": (
                    "External GitHub repo showing RECALL → PLAN → ACT → VERIFY → REFLECT "
                    "with an automated ucc compiler/test oracle."
                ),
                "aliases": [
                    "aisle 4", "a4", "shelf 4", "partner aisle", "door 4", "4", "d4",
                    "ut2004", "mod2004", "ut2004 mod2004", "unreal", "mod",
                    "self-improvement", "case study", "showcase 4",
                ],
                "counts_badge": "External GitHub repo",
                "unlocks_skills": [],
            },
            {
                "id": "door-5",
                "number": 5,
                "code": "A5",
                "kind": "agent-skills",
                "title": "Agent Skills",
                "short_label": "SKILLS SHELF",
                "repo_folder": ".agents/skills/",
                "status": "open",
                "episode": "Reusable Agent Capabilities · Blue Team Backlog",
                "x": 930,
                "y": 0,
                "platform": None,
                "tagline": (
                    f"{len(skills)} cataloged agent skills ({discovered_count} discovered in "
                    f".agents/skills/, {coming_soon_count} Coming Soon CLI/agent walkthroughs)."
                ),
                "aliases": [
                    "aisle 5", "a5", "shelf 5", "skills shelf", "stocking soon",
                    "door 5", "5", "d5", "skills", "agent skills", "open skills",
                    "skills catalog", "catalog",
                ],
                "counts_badge": f"{len(skills)} skills · {coming_soon_count} coming soon",
                "unlocks_skills": [],
            },
        ]

        return {
            "meta": {
                "mode": "product-loop",
                "title": "Product Market Overworld — Discover · Prototype · Gate · Learn",
                "hud_title": "PRODUCT MARKET",
                "hud_badge": "PUBLIC SHOWCASE · 6 AISLES",
                "repo_name": "product-loop",
                "version": "v2.0 Product Market Edition",
                "stage_left_label": "PRODUCT MARKET · AISLES 0–5",
                "stage_right_label": "DISCOVER · PROTOTYPE · GATE · LEARN",
                "splash_sub": (
                    "Push your #-cart through a plain-English grocery-aisle tour of the "
                    "Product Development Loop and 4 showcase products."
                ),
                "splash_intro": (
                    "Roll your <code>#</code> shopping cart through <strong>Aisle 0 (The Product Loop)</strong> to see the 3 composable skills, "
                    "browse <strong>Aisles 1–4</strong> for live product shelves (PBIP Workbench, Itsy-Bitsy Bites, "
                    "Rocks @ Trains, UT2004 Mod2004), or inspect <strong>Aisle 5 (Agent Skills)</strong>. "
                    "Want to skip the aisles? Hit <strong>Jump Straight to Products</strong> below."
                ),
                "map_sub": "See how the Product Development Loop connects to every product shelf and agent skill aisle.",
                "hub_label": "Product Market Hub (6 Open Aisles)",
                "storage_key": "product_loop_overworld_save_v1",
                "save_filename": "product-loop-overworld-save.json",
                "prompt_placeholder": (
                    'Try "navigate to aisle 1", "open product loop", "go to aisle 3", '
                    '"rocks @ trains", "open skills", "products", or "show map"'
                ),
                "prompt_chips": [
                    "navigate to aisle 0",
                    "navigate to aisle 1",
                    "go to aisle 2",
                    "rocks @ trains",
                    "open ut2004",
                    "open skills",
                    "products",
                ],
                "generated_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
                "open_doors_count": sum(1 for d in doors if d["status"] == "open"),
                "total_doors_count": len(doors),
            },
            "tutorial": tutorial,
            "pbip_tools": pbip_tools,
            "product_loop": product_loop,
            "skills": skills,
            "doors": doors,
        }

    counts = collect_live_counts(repo_root)

    doors = [
        {
            "id": "door-0",
            "number": 0,
            "code": "A0",
            "kind": "pbip-tutorial",
            "title": "Tutorial Hall (Store Directory)",
            "short_label": "DIRECTORY",
            "repo_folder": "README.md",
            "status": "open",
            "episode": "Aisle 0 · Episode I",
            "x": 150,
            "y": 0,  # ground level
            "platform": None,
            "tagline": "Start here! Plain-English guide to this repo & how to browse the aisles.",
            "aliases": [
                "aisle 0", "a0", "door 0", "0", "d0", "directory", "store directory",
                "tutorial", "tutorial hall", "readme", "how to play", "start",
                "intro", "guide", "instructions",
            ],
            "counts_badge": "3-step tour",
            "unlocks_skills": ["overworld-navigator"],
        },
        {
            "id": "door-1",
            "number": 1,
            "code": "A1",
            "kind": "pbip-workbench",
            "title": "PBIP Tools Shelf",
            "short_label": "PBIP TOOLS",
            "repo_folder": "PBIP_Tools/",
            "status": "open",
            "episode": "Aisle 1 · Episode I Showcase",
            "x": 315,
            "y": 64,  # elevated platform 1
            "platform": {"x": 245, "w": 140, "y": 64},
            "tagline": (
                f"{len(pbip_tools['tools'])} browser tools & "
                f"{len(pbip_tools['templates'])} templates you can open right now."
            ),
            "aliases": [
                "aisle 1", "a1", "shelf 1", "door 1", "1", "d1", "tools",
                "pbip tools", "pbip_tools", "pbip tools shelf", "arcade",
                "pbip tools arcade", "toolbox", "visual tools",
            ],
            "counts_badge": f"{len(pbip_tools['tools'])} tools · {len(pbip_tools['templates'])} templates",
            "unlocks_skills": [
                "pbir-mockup-generator",
                "pbir-template-engine",
                "embed-base64-background",
            ],
        },
        {
            "id": "door-2",
            "number": 2,
            "code": "A2",
            "kind": "shareware-locked",
            "title": "PBIP Project Vault",
            "short_label": "PBIP FILES",
            "repo_folder": "PBIP_Files/",
            "status": "locked",
            "episode": "Episode II — Stocking Soon",
            "x": 475,
            "y": 0,
            "platform": None,
            "tagline": (
                f"{len(counts['active_pbips'])} active Power BI projects & "
                f"{len(counts['legacy_pbips'])} legacy templates waiting on this shelf."
            ),
            "aliases": [
                "aisle 2", "a2", "shelf 2", "door 2", "2", "d2", "files",
                "pbip files", "pbip_files", "vault", "projects",
                "pbip project vault", "models",
            ],
            "counts_badge": f"{len(counts['active_pbips'])} active · {len(counts['legacy_pbips'])} legacy",
            "teaser_bullets": [
                f"Active PBIP projects: {', '.join(counts['active_pbips']) or 'None detected'}",
                f"Legacy reference projects: {len(counts['legacy_pbips'])} preserved snapshots",
                "Episode II will let you walk inside each semantic model & report wireframe.",
            ],
            "unlocks_skills": ["pbip-summary", "tmdl-model-expander"],
        },
        {
            "id": "door-3",
            "number": 3,
            "code": "A3",
            "kind": "shareware-locked",
            "title": "Lineage Workshop",
            "short_label": "SCRIPTS",
            "repo_folder": "scripts/",
            "status": "locked",
            "episode": "Episode III — Stocking Soon",
            "x": 635,
            "y": 64,  # elevated platform 2
            "platform": {"x": 565, "w": 140, "y": 64},
            "tagline": (
                f"{len(counts['script_files'])} Python & shell utilities tracing "
                "SQL → Power Query M → Semantic Models → Visuals."
            ),
            "aliases": [
                "aisle 3", "a3", "shelf 3", "door 3", "3", "d3", "scripts",
                "workshop", "lineage", "lineage workshop", "python", "code",
            ],
            "counts_badge": f"{len(counts['script_files'])} scripts",
            "teaser_bullets": [
                f"{len(counts['script_files'])} first-party scripts currently live in scripts/",
                "Highlights: extract_m_and_sql.py, parse_sql_dependencies.py, extract_report_lineage.py, pbir_template_engine.py",
                "Episode III will turn the 3-stage lineage pipeline into an interactive walkthrough.",
            ],
            "unlocks_skills": [],
        },
        {
            "id": "door-4",
            "number": 4,
            "code": "A4",
            "kind": "shareware-locked",
            "title": "Summary & Data Library",
            "short_label": "DATA/SUMM",
            "repo_folder": "summaries/ & data/",
            "status": "locked",
            "episode": "Episode IV — Stocking Soon",
            "x": 790,
            "y": 0,
            "platform": None,
            "tagline": (
                f"{counts['summary_stats']['projects']} cataloged projects "
                f"({counts['summary_stats']['tables']} tables, "
                f"{counts['summary_stats']['measures']} measures) + "
                f"{len(counts['dbs'])} SQLite databases."
            ),
            "aliases": [
                "aisle 4", "a4", "shelf 4", "door 4", "4", "d4", "data",
                "summaries", "summary", "library", "sqlite", "databases",
                "summary & data library",
            ],
            "counts_badge": f"{counts['summary_stats']['tables']} tables · {len(counts['dbs'])} DBs",
            "teaser_bullets": [
                (
                    f"Inventory catalog: {counts['summary_stats']['projects']} projects, "
                    f"{counts['summary_stats']['tables']} tables, "
                    f"{counts['summary_stats']['columns']} columns, "
                    f"{counts['summary_stats']['measures']} measures, "
                    f"{counts['summary_stats']['report_pages']} report pages"
                ),
                f"Local SQLite sample databases: {', '.join(counts['dbs']) or 'None detected'}",
                "Episode IV will let you browse model summaries and sample database profiles.",
            ],
            "unlocks_skills": ["chat-to-query", "db-lofi-eda"],
        },
        {
            "id": "door-5",
            "number": 5,
            "code": "A5",
            "kind": "shareware-locked",
            "title": "Discovery & Blueprints",
            "short_label": "DISCOVERY",
            "repo_folder": "discovery/",
            "status": "locked",
            "episode": "Episode V — Stocking Soon",
            "x": 930,
            "y": 0,
            "platform": None,
            "tagline": (
                f"{len(counts['req_docs'])} requirement docs & "
                f"{len(counts['proto_folders'])} prototype workspaces (including this market!)."
            ),
            "aliases": [
                "aisle 5", "a5", "shelf 5", "door 5", "5", "d5", "discovery",
                "blueprints", "specs", "prd", "brd", "prototypes",
                "discovery & blueprints",
            ],
            "counts_badge": f"{len(counts['req_docs'])} docs · {len(counts['proto_folders'])} prototypes",
            "teaser_bullets": [
                f"Requirement docs in discovery/requirements/: {len(counts['req_docs'])}",
                f"Active prototype workspaces: {', '.join(counts['proto_folders']) or 'repo-overworld'}",
                "Meta note: You are exploring one of these discovery prototypes right now!",
            ],
            "unlocks_skills": [],
        },
    ]

    return {
        "meta": {
            "mode": "pbip",
            "title": "PBIP Market Overworld — Episode I: The Toolbox",
            "hud_title": "PBIP MARKET",
            "hud_badge": "EPISODE I · SHAREWARE v1",
            "repo_name": "tmdl-py-scripts",
            "version": "v1.0 Shareware Market",
            "stage_left_label": "PBIP MARKET · tmdl-py-scripts",
            "stage_right_label": "EPISODE I: DIRECTORY + PBIP TOOLS SHELF",
            "splash_sub": "A plain-English, 8-bit grocery-aisle mind-map tour of the tmdl-py-scripts repository.",
            "splash_intro": (
                "New here? You don't need to know Git, Python, or Power BI code. Push our <code>#</code> shopping cart through "
                "<strong>Aisle 0 (Tutorial Hall)</strong> and <strong>Aisle 1 (PBIP Tools Shelf)</strong> to unlock real browser tools "
                "and skills—and peek at <strong>Aisles 2–5</strong> to see what's stocking soon."
            ),
            "map_sub": "See how every aisle of tmdl-py-scripts connects. Click any aisle to roll straight there.",
            "hub_label": "tmdl-py-scripts (Market Hub)",
            "storage_key": "pbip_overworld_save_v1",
            "save_filename": "pbip-overworld-save.json",
            "prompt_placeholder": (
                'Try "navigate to aisle 1", "open tutorial", "show map", '
                '"what have I unlocked?", or "help"'
            ),
            "prompt_chips": [
                "navigate to aisle 0",
                "navigate to aisle 1",
                "open theme generator",
                "show map",
                "what have I unlocked?",
            ],
            "generated_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
            "open_doors_count": sum(1 for d in doors if d["status"] == "open"),
            "total_doors_count": len(doors),
        },
        "tutorial": tutorial,
        "pbip_tools": pbip_tools,
        "skills": skills,
        "doors": doors,
    }


# ---------------------------------------------------------------------------
# Self-contained HTML renderer
# ---------------------------------------------------------------------------

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>__PAGE_TITLE__</title>
<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'><rect width='64' height='64' rx='12' fill='%230f1320'/><rect x='3' y='3' width='58' height='58' rx='9' fill='none' stroke='%235ce1e6' stroke-width='3'/><circle cx='32' cy='19' r='8' fill='none' stroke='%23ffffff' stroke-width='4'/><circle cx='35' cy='18' r='2' fill='%235ce1e6'/><path d='M32 27v17M20 35h24M32 44l-9 13M32 44l9 13' stroke='%23ffffff' stroke-width='4' stroke-linecap='round' fill='none'/></svg>" />
<style>
  :root {
    --bg: #0f1320;
    --panel: #171d2f;
    --panel-alt: #1f2740;
    --border: #334066;
    --text: #edf2ff;
    --muted: #a6b3d6;
    --amber: #f7b955;
    --cyan: #5ce1e6;
    --green: #6ee7a8;
    --rose: #ff7a90;
    --violet: #b692ff;
    --shadow: 0 14px 36px rgba(0, 0, 0, 0.45);
    --mono: ui-monospace, "Cascadia Code", "Fira Code", Consolas, monospace;
    --sans: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  }
  * { box-sizing: border-box; }
  html, body {
    margin: 0;
    padding: 0;
    background: var(--bg);
    color: var(--text);
    font-family: var(--sans);
    min-height: 100vh;
    display: flex;
    flex-direction: column;
  }

  /* Top HUD */
  .hud {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 10px 16px;
    background: var(--panel);
    border-bottom: 2px solid var(--border);
  }
  .hud-brand {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .hud-title {
    font-family: var(--mono);
    font-weight: 700;
    font-size: 1rem;
    letter-spacing: 0.04em;
    color: var(--amber);
  }
  .badge {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 3px 9px;
    border-radius: 999px;
    font-family: var(--mono);
    font-size: 0.74rem;
    border: 1px solid var(--border);
    background: var(--panel-alt);
    color: var(--cyan);
  }
  .badge.green { color: var(--green); border-color: rgba(110, 231, 168, 0.45); }
  .badge.amber { color: var(--amber); border-color: rgba(247, 185, 85, 0.45); }
  .badge.locked { color: var(--rose); border-color: rgba(255, 122, 144, 0.45); }
  .hud-actions {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
  }
  .btn {
    cursor: pointer;
    border: 1px solid var(--border);
    background: var(--panel-alt);
    color: var(--text);
    padding: 7px 12px;
    border-radius: 8px;
    font-size: 0.85rem;
    font-weight: 600;
    font-family: var(--sans);
    transition: background 0.15s, border-color 0.15s, transform 0.08s;
  }
  .btn:hover, .btn:focus-visible {
    background: #293354;
    border-color: var(--cyan);
    outline: none;
  }
  .btn:active { transform: translateY(1px); }
  .btn.primary {
    background: linear-gradient(135deg, #27537c, #1f6b6d);
    border-color: var(--cyan);
    color: #fff;
  }
  .btn.amber {
    background: #3d2f18;
    border-color: var(--amber);
    color: var(--amber);
  }
  .btn.sm { padding: 5px 9px; font-size: 0.78rem; }

  /* Main Stage Wrapper */
  .stage-wrap {
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 14px 16px 10px;
    gap: 10px;
    position: relative;
  }
  .stage-card {
    width: 100%;
    max-width: 1060px;
    background: #0b0f1a;
    border: 2px solid var(--border);
    border-radius: 12px;
    overflow: hidden;
    box-shadow: var(--shadow);
    position: relative;
  }
  canvas#overworld {
    display: block;
    width: 100%;
    height: auto;
    aspect-ratio: 1040 / 390;
    cursor: pointer;
    background: #0b0f1a;
  }

  /* Quick Door Strip + Simple Controls */
  .stage-bar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding: 9px 12px;
    background: var(--panel);
    border-top: 1px solid var(--border);
  }
  .quick-doors {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }
  .door-pill {
    cursor: pointer;
    font-family: var(--mono);
    font-size: 0.76rem;
    padding: 5px 9px;
    border-radius: 6px;
    border: 1px solid var(--border);
    background: var(--panel-alt);
    color: var(--text);
  }
  .door-pill:hover, .door-pill:focus-visible { border-color: var(--cyan); outline: none; }
  .door-pill.open { border-color: rgba(110, 231, 168, 0.55); }
  .door-pill.explored { background: rgba(110, 231, 168, 0.14); color: var(--green); }
  .door-pill.locked { color: var(--muted); border-style: dashed; }
  .pad-controls {
    display: flex;
    align-items: center;
    gap: 5px;
  }

  /* Toast & Status */
  .toast-bar {
    width: 100%;
    max-width: 1060px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 8px 14px;
    border-radius: 9px;
    background: var(--panel);
    border: 1px solid var(--border);
    font-size: 0.86rem;
    color: var(--muted);
  }
  .toast-bar strong { color: var(--cyan); }
  .toast-bar.celebrate { border-color: var(--green); color: var(--green); }

  /* Command Bar */
  .cmd-dock {
    width: 100%;
    max-width: 1060px;
    margin: 0 auto 14px;
    padding: 0 16px;
  }
  .cmd-form {
    display: flex;
    align-items: center;
    gap: 8px;
    background: var(--panel);
    border: 2px solid var(--border);
    border-radius: 10px;
    padding: 6px 10px;
  }
  .cmd-form:focus-within { border-color: var(--cyan); }
  .cmd-prefix {
    font-family: var(--mono);
    font-weight: 700;
    color: var(--amber);
    user-select: none;
  }
  .cmd-input {
    flex: 1;
    background: transparent;
    border: none;
    color: var(--text);
    font-family: var(--mono);
    font-size: 0.92rem;
    outline: none;
    padding: 5px 2px;
  }
  .cmd-input::placeholder { color: #7584ad; }
  .cmd-hints {
    margin-top: 6px;
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    align-items: center;
    font-size: 0.78rem;
    color: var(--muted);
  }
  .chip {
    cursor: pointer;
    border: 1px solid var(--border);
    background: var(--panel);
    color: var(--cyan);
    font-family: var(--mono);
    font-size: 0.74rem;
    padding: 2px 8px;
    border-radius: 999px;
  }
  .chip:hover { border-color: var(--cyan); background: var(--panel-alt); }

  /* Modals / Drawers */
  .overlay {
    position: fixed;
    inset: 0;
    background: rgba(7, 10, 18, 0.82);
    display: none;
    align-items: center;
    justify-content: center;
    padding: 18px;
    z-index: 40;
  }
  .overlay.active { display: flex; }
  .modal {
    width: 100%;
    max-width: 1120px;
    max-height: 90vh;
    overflow-y: auto;
    background: var(--panel);
    border: 2px solid var(--border);
    border-radius: 14px;
    box-shadow: var(--shadow);
    padding: 22px 24px;
  }
  .modal-header {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 12px;
    border-bottom: 1px solid var(--border);
    padding-bottom: 12px;
    margin-bottom: 16px;
  }
  .modal-header h2 {
    margin: 0 0 4px;
    font-size: 1.25rem;
    color: var(--amber);
    font-family: var(--mono);
  }
  .modal-sub {
    margin: 0;
    color: var(--muted);
    font-size: 0.9rem;
  }

  /* Splash Grid */
  .splash-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
    gap: 12px;
    margin: 16px 0 18px;
  }
  .info-card {
    background: var(--panel-alt);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 13px 14px;
  }
  .info-card h3 {
    margin: 0 0 6px;
    font-size: 0.94rem;
    color: var(--cyan);
  }
  .info-card p {
    margin: 0;
    font-size: 0.87rem;
    line-height: 1.48;
    color: var(--text);
  }

  /* Lineage Strip */
  .lineage-strip {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 8px;
    margin: 12px 0;
  }
  .lineage-node {
    background: #121829;
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 10px;
  }
  .lineage-node strong { display: block; color: var(--green); font-size: 0.84rem; margin-bottom: 3px; }
  .lineage-node span { font-size: 0.8rem; color: var(--muted); }

  /* Tool Cards */
  .filter-row {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-bottom: 12px;
  }
  .tool-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(245px, 1fr));
    gap: 12px;
  }
  .tool-card {
    background: var(--panel-alt);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 14px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 10px;
  }
  .tool-card.visited { border-color: rgba(110, 231, 168, 0.6); }
  .tool-card h3 { margin: 0 0 4px; font-size: 0.98rem; color: #fff; }
  .tool-card p { margin: 0; font-size: 0.86rem; line-height: 1.45; color: var(--muted); }
  .tool-meta { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 6px; }
  .tool-actions { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
  .tech-box {
    margin-top: 8px;
    padding: 8px 10px;
    border-radius: 7px;
    background: #101524;
    border: 1px dashed var(--border);
    font-family: var(--mono);
    font-size: 0.76rem;
    color: var(--muted);
    display: none;
  }
  .tech-box.show { display: block; }

  /* Shareware Box */
  .shareware-banner {
    background: linear-gradient(135deg, #2d1b2e, #1d223b);
    border: 2px dashed var(--amber);
    border-radius: 10px;
    padding: 14px 16px;
    margin-bottom: 14px;
  }
  .shareware-banner > strong {
    font-family: var(--mono);
    color: var(--amber);
    display: block;
    margin-bottom: 4px;
  }
  .bullet-list {
    margin: 8px 0 14px;
    padding-left: 20px;
    line-height: 1.55;
    font-size: 0.9rem;
  }

  /* Mind-Map Store Floor Plan */
  .mm-hub {
    text-align: center;
    padding: 10px 14px;
    margin: 0 auto 12px;
    max-width: 420px;
    border: 2px solid var(--cyan);
    border-radius: 10px;
    background: #122136;
    font-family: var(--mono);
    font-weight: 700;
    color: var(--cyan);
  }
  .mm-floorplan {
    display: flex;
    flex-direction: column;
    gap: 10px;
    padding: 14px;
    border: 2px solid var(--border);
    border-radius: 12px;
    background:
      linear-gradient(90deg, rgba(56, 189, 248, 0.04) 1px, transparent 1px) 0 0 / 24px 24px,
      linear-gradient(rgba(56, 189, 248, 0.04) 1px, transparent 1px) 0 0 / 24px 24px,
      #0c1222;
  }
  .mm-zone {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .mm-zone-label {
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-family: var(--mono);
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #8fa4d4;
    padding: 0 2px;
  }
  .mm-corridor {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 10px;
    padding: 5px 10px;
    border-top: 1px dashed rgba(56, 189, 248, 0.28);
    border-bottom: 1px dashed rgba(56, 189, 248, 0.28);
    background: rgba(18, 33, 54, 0.55);
    font-family: var(--mono);
    font-size: 0.68rem;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--cyan);
    border-radius: 6px;
  }
  .mm-aisles-row {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 10px;
  }
  .mm-aisles-row.cols-4 {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .mm-grid {
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .mm-node {
    width: 100%;
    text-align: left;
    cursor: pointer;
    background: var(--panel-alt);
    border: 2px solid var(--border);
    border-radius: 10px;
    padding: 12px;
    color: var(--text);
    transition: border-color 0.15s, transform 0.08s, box-shadow 0.15s;
  }
  .mm-node:hover, .mm-node:focus-visible { border-color: var(--cyan); transform: translateY(-1px); outline: none; }
  .mm-node.explored { border-color: var(--green); }
  .mm-node.ready { border-color: var(--amber); }
  .mm-node.locked { border-style: dashed; opacity: 0.9; }
  .mm-node.here {
    border-color: var(--cyan);
    box-shadow: 0 0 0 2px rgba(56, 189, 248, 0.28), inset 0 0 18px rgba(56, 189, 248, 0.08);
  }
  .mm-node-entrance {
    background: linear-gradient(135deg, rgba(18, 33, 54, 0.95), rgba(21, 28, 48, 0.95));
  }
  .mm-node-counter {
    background: linear-gradient(135deg, rgba(24, 22, 46, 0.95), rgba(18, 30, 48, 0.95));
  }
  .mm-here-pill {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    font-family: var(--mono);
    font-size: 0.68rem;
    font-weight: 700;
    padding: 2px 7px;
    border-radius: 999px;
    background: rgba(56, 189, 248, 0.18);
    border: 1px solid var(--cyan);
    color: var(--cyan);
    white-space: nowrap;
  }
  .mm-node-head {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 6px;
    margin-bottom: 6px;
  }
  .mm-node-badges {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 5px;
  }
  .mm-node-title { font-family: var(--mono); font-weight: 700; font-size: 0.9rem; margin-bottom: 2px; }
  .mm-node-desc { font-size: 0.82rem; color: var(--muted); margin-bottom: 8px; line-height: 1.4; }
  .mm-leaves { display: flex; flex-wrap: wrap; gap: 4px; }
  .mm-leaf {
    font-family: var(--mono);
    font-size: 0.7rem;
    padding: 2px 6px;
    border-radius: 5px;
    background: #111626;
    border: 1px solid var(--border);
    color: var(--muted);
  }
  @media (max-width: 720px) {
    .mm-aisles-row, .mm-aisles-row.cols-4 {
      grid-template-columns: 1fr;
    }
  }

  /* Skill Book */
  .skill-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
    gap: 10px;
    margin-top: 12px;
  }
  .skill-card {
    background: var(--panel-alt);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 12px 14px;
  }
  .skill-card.unlocked { border-color: var(--green); }
  .skill-card.silhouette { opacity: 0.72; border-style: dashed; }
  .skill-card h3 { margin: 0 0 5px; font-size: 0.95rem; }
  .skill-card p { margin: 0 0 6px; font-size: 0.84rem; color: var(--muted); line-height: 1.45; }
  .skill-grid.compact {
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 8px;
    margin-top: 10px;
  }
  @media (max-width: 780px) {
    .skill-grid.compact { grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); }
  }
  .skill-card.compact { padding: 9px 11px; }
  .skill-card.compact .skill-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 6px;
    margin-bottom: 5px;
  }
  .skill-card.compact h3 {
    margin: 0;
    font-size: 0.78rem;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    min-width: 0;
  }
  .skill-card.compact .badge {
    white-space: nowrap;
    flex-shrink: 0;
    font-size: 0.64rem;
    padding: 2px 6px;
  }
  .skill-card.compact p { margin: 0 0 4px; font-size: 0.76rem; line-height: 1.35; }
  .skill-card.compact .skill-path {
    margin: 0;
    font-size: 0.7rem;
    color: var(--cyan);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .progress-track {
    width: 100%;
    height: 10px;
    background: #101524;
    border: 1px solid var(--border);
    border-radius: 999px;
    overflow: hidden;
    margin: 8px 0 12px;
  }
  .progress-fill {
    height: 100%;
    background: linear-gradient(90deg, var(--cyan), var(--green));
    width: 0%;
    transition: width 0.25s;
  }

  details.tech-drawer {
    margin-top: 14px;
    background: #111626;
    border: 1px dashed var(--border);
    border-radius: 8px;
    padding: 10px 12px;
    font-size: 0.84rem;
    color: var(--muted);
  }
  details.tech-drawer summary {
    cursor: pointer;
    font-family: var(--mono);
    color: var(--cyan);
    font-weight: 600;
  }
  .footer-note {
    text-align: center;
    font-size: 0.75rem;
    color: #7080aa;
    padding-bottom: 10px;
    font-family: var(--mono);
  }
  a.btn { text-decoration: none; display: inline-flex; align-items: center; }
</style>
</head>
<body>
  <header class="hud">
    <div class="hud-brand">
      <span class="hud-title" id="hud-title">PBIP MARKET</span>
      <span class="badge amber" id="hud-episode">EPISODE I · SHAREWARE v1</span>
      <span class="badge green" id="hud-progress">Aisles 0/2 · Skills 0/4</span>
    </div>
    <div class="hud-actions">
      <button class="btn amber" id="btn-hud-products" type="button" title="Jump Straight to Products">Products</button>
      <button class="btn" id="btn-map" type="button" title="Toggle Mind-Map (M)">Mind-Map (M)</button>
      <button class="btn" id="btn-skills" type="button" title="Open Skill Book (K)">Skill Book (K)</button>
      <button class="btn" id="btn-help" type="button" title="How to Play (?)">? Help</button>
    </div>
  </header>

  <main class="stage-wrap">
    <section class="stage-card" aria-label="Product Market 2D Stage">
      <canvas id="overworld" width="1040" height="390" tabindex="0"
              aria-label="Interactive 2D Product Market stage with navigable aisles and shelves"></canvas>
      <div class="stage-bar">
        <div class="quick-doors" id="quick-doors" aria-label="Quick Aisle Navigation"></div>
        <div class="pad-controls" aria-label="Simple Movement Buttons">
          <button class="btn sm" id="pad-left" type="button" title="Roll Left (← / A)">← Left</button>
          <button class="btn sm" id="pad-jump" type="button" title="Jump (Space / W)">↑ Jump</button>
          <button class="btn sm" id="pad-right" type="button" title="Roll Right (→ / D)">Right →</button>
          <button class="btn sm primary" id="pad-open" type="button" title="Browse Nearby Aisle (Enter / E)">Browse Aisle</button>
        </div>
      </div>
    </section>

    <div class="toast-bar" id="status-bar" role="status" aria-live="polite">
      <span><strong>Welcome!</strong> Roll your <code>#</code> cart with arrow keys, click any aisle shelf, or type a plain-English prompt below.</span>
      <span style="font-family:var(--mono);font-size:0.78rem;">Press <code>/</code> for Prompt</span>
    </div>
  </main>

  <section class="cmd-dock" aria-label="Plain-English Command Bar">
    <form class="cmd-form" id="cmd-form" autocomplete="off">
      <span class="cmd-prefix">PROMPT &gt;</span>
      <input class="cmd-input" id="cmd-input" type="text"
             placeholder='Try "navigate to door 1", "open tutorial", "show map", "what have I unlocked?", or "help"' />
      <button class="btn primary sm" type="submit">Run</button>
    </form>
    <div class="cmd-hints" id="cmd-hints">
      <span>Quick prompts:</span>
      <button class="chip" type="button" data-cmd="navigate to door 0">navigate to door 0</button>
      <button class="chip" type="button" data-cmd="navigate to door 1">navigate to door 1</button>
      <button class="chip" type="button" data-cmd="open theme generator">open theme generator</button>
      <button class="chip" type="button" data-cmd="show map">show map</button>
      <button class="chip" type="button" data-cmd="what have I unlocked?">what have I unlocked?</button>
    </div>
  </section>

  <div class="footer-note" id="footer-note"></div>

  <!-- Splash / Start Screen Overlay -->
  <div class="overlay active" id="overlay-splash" role="dialog" aria-modal="true" aria-labelledby="splash-title">
    <div class="modal">
      <div class="modal-header">
        <div>
          <h2 id="splash-title">PBIP OVERWORLD — EPISODE I: THE TOOLBOX</h2>
          <p class="modal-sub" id="splash-sub">A plain-English, 8-bit mind-map tour of the <strong>tmdl-py-scripts</strong> repository.</p>
        </div>
        <span class="badge amber" id="splash-version">SHAREWARE PROTOTYPE v1.0</span>
      </div>
      <p id="splash-intro" style="margin:0 0 12px;line-height:1.55;font-size:0.94rem;">
        New here? You don't need to know Git, Python, or Power BI code. Walk our stick-figure explorer through
        <strong>Door 0 (Tutorial Hall)</strong> and <strong>Door 1 (PBIP Tools Arcade)</strong> to unlock real browser tools
        and skills—and peek at <strong>Doors 2–5</strong> to see what's coming in future episodes.
      </p>
      <div class="splash-grid">
        <div class="info-card">
          <h3>1. Click Any Aisle</h3>
          <p>Click any shelf on the floor, any aisle button below it, or any node in the Store Mind-Map.</p>
        </div>
        <div class="info-card">
          <h3>2. Full Keyboard</h3>
          <p>Roll with <code>←</code><code>→</code> or <code>A</code>/<code>D</code>, jump with <code>Space</code>/<code>W</code>, browse with <code>Enter</code>/<code>E</code>, <code>M</code> for Map, <code>K</code> for Skills, <code>0–5</code> to warp.</p>
        </div>
        <div class="info-card">
          <h3>3. Plain-English Prompts</h3>
          <p>Press <code>/</code> and type things like <code>navigate to aisle 1</code>, <code>open product loop</code>, or <code>what have I unlocked?</code>.</p>
        </div>
      </div>
      <div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px;margin-top:8px;">
        <span style="font-size:0.82rem;color:var(--muted);">100% offline · zero servers · nothing in the real repo is locked or hidden.</span>
        <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;">
          <button class="btn amber" id="btn-jump-products" type="button">Jump Straight to Products →</button>
          <button class="btn primary" id="btn-start" type="button">Enter Overworld (Press ENTER)</button>
        </div>
      </div>
    </div>
  </div>

  <!-- Door Content / Shareware Modal -->
  <div class="overlay" id="overlay-door" role="dialog" aria-modal="true" aria-labelledby="door-modal-title">
    <div class="modal">
      <div class="modal-header">
        <div>
          <h2 id="door-modal-title">Door</h2>
          <p class="modal-sub" id="door-modal-sub"></p>
        </div>
        <button class="btn sm" data-close="overlay-door" type="button">Close (Esc)</button>
      </div>
      <div id="door-modal-body"></div>
    </div>
  </div>

  <!-- Mind-Map Overlay -->
  <div class="overlay" id="overlay-map" role="dialog" aria-modal="true" aria-labelledby="map-modal-title">
    <div class="modal">
      <div class="modal-header">
        <div>
          <h2 id="map-modal-title">Repository Mind-Map</h2>
          <p class="modal-sub" id="map-modal-sub">See how every section of <strong>tmdl-py-scripts</strong> connects. Click any door to jump straight there.</p>
        </div>
        <button class="btn sm" data-close="overlay-map" type="button">Close (Esc)</button>
      </div>
      <div class="mm-hub" id="mm-hub">tmdl-py-scripts (Overworld Hub)</div>
      <div id="mm-legend" style="display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin-bottom:14px;">
        <span class="badge green">● Unlocked &amp; Explored</span>
        <span class="badge amber">○ Unlocked &amp; Ready</span>
        <span class="badge locked">🔒 Shareware Locked (Preview)</span>
      </div>
      <div class="mm-grid" id="mindmap-grid"></div>
    </div>
  </div>

  <!-- Skill Book Overlay -->
  <div class="overlay" id="overlay-skills" role="dialog" aria-modal="true" aria-labelledby="skills-modal-title">
    <div class="modal">
      <div class="modal-header">
        <div>
          <h2 id="skills-modal-title">Skill Book &amp; Discoveries</h2>
          <p class="modal-sub">Exploring doors and tools unlocks plain-English skill cards (saved locally in your browser).</p>
        </div>
        <button class="btn sm" data-close="overlay-skills" type="button">Close (Esc)</button>
      </div>
      <div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;">
        <strong id="skill-progress-label" style="font-family:var(--mono);color:var(--green);"></strong>
        <div style="display:flex;flex-wrap:wrap;gap:6px;">
          <button class="btn sm" id="btn-export-save" type="button">Export Save (JSON)</button>
          <button class="btn sm" id="btn-import-save" type="button">Import Save</button>
          <button class="btn sm amber" id="btn-reset-save" type="button">Reset Progress</button>
          <input type="file" id="import-file" accept=".json" style="display:none" />
        </div>
      </div>
      <div class="progress-track"><div class="progress-fill" id="skill-progress-fill"></div></div>
      <div class="skill-grid" id="skill-grid"></div>
    </div>
  </div>

<script>
const REPO_DATA = __SNAPSHOT_JSON__;

(function() {
  "use strict";

  const MODE = REPO_DATA.meta.mode || "pbip";
  const STORAGE_KEY = REPO_DATA.meta.storage_key || "pbip_overworld_save_v1";
  const STAGE_W = 1040;
  const STAGE_H = 390;
  const GROUND_Y = 330;

  // Safe localStorage wrapper (graceful fallback on restricted file:// browsers)
  let memorySave = null;
  function loadProgress() {
    const fallback = { doorsExplored: [], toolsVisited: [], skillsUnlocked: [] };
    try {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      if (!raw) return fallback;
      const parsed = JSON.parse(raw);
      return {
        doorsExplored: Array.isArray(parsed.doorsExplored) ? parsed.doorsExplored : [],
        toolsVisited: Array.isArray(parsed.toolsVisited) ? parsed.toolsVisited : [],
        skillsUnlocked: Array.isArray(parsed.skillsUnlocked) ? parsed.skillsUnlocked : [],
      };
    } catch (_err) {
      return memorySave ? JSON.parse(JSON.stringify(memorySave)) : fallback;
    }
  }
  function saveProgress(prog) {
    memorySave = JSON.parse(JSON.stringify(prog));
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(prog));
    } catch (_err) {
      // Fallback already persisted in memorySave
    }
  }

  let progress = loadProgress();
  let cmdHistory = [];
  let cmdHistoryIdx = -1;
  let activeDoorFilter = "All";

  // Player physics state (simple stick figure, no sprite sheets)
  const player = {
    x: 74,
    y: GROUND_Y,
    vx: 0,
    vy: 0,
    onGround: true,
    facing: 1,
    targetX: null,
    pendingDoorId: null,
  };
  const keys = { left: false, right: false };

  // DOM refs
  const canvas = document.getElementById("overworld");
  const ctx = canvas.getContext("2d");
  const hudProgress = document.getElementById("hud-progress");
  const quickDoorsEl = document.getElementById("quick-doors");
  const statusBar = document.getElementById("status-bar");
  const cmdForm = document.getElementById("cmd-form");
  const cmdInput = document.getElementById("cmd-input");
  const footerNote = document.getElementById("footer-note");

  const overlays = {
    splash: document.getElementById("overlay-splash"),
    door: document.getElementById("overlay-door"),
    map: document.getElementById("overlay-map"),
    skills: document.getElementById("overlay-skills"),
  };

  footerNote.textContent =
    `${REPO_DATA.meta.title} · Snapshot built ${REPO_DATA.meta.generated_at} · ` +
    `${REPO_DATA.meta.open_doors_count}/${REPO_DATA.meta.total_doors_count} Aisles Open · 100% Offline`;

  // Hydrate mode-specific labels, splash copy, mind-map header, and prompt chips
  (function applyModeChrome() {
    const m = REPO_DATA.meta;
    const hudTitle = document.getElementById("hud-title");
    const hudEp = document.getElementById("hud-episode");
    const splashTitle = document.getElementById("splash-title");
    const splashSub = document.getElementById("splash-sub");
    const splashVer = document.getElementById("splash-version");
    const splashIntro = document.getElementById("splash-intro");
    const mapSub = document.getElementById("map-modal-sub");
    const mmHub = document.getElementById("mm-hub");
    const mmLegend = document.getElementById("mm-legend");
    const hintsEl = document.getElementById("cmd-hints");

    if (hudTitle && m.hud_title) hudTitle.textContent = m.hud_title;
    if (hudEp && m.hud_badge) hudEp.textContent = m.hud_badge;
    if (splashTitle && m.title) splashTitle.textContent = m.title.toUpperCase();
    if (splashSub && m.splash_sub) splashSub.textContent = m.splash_sub;
    if (splashVer && m.version) splashVer.textContent = m.version.toUpperCase();
    if (splashIntro && m.splash_intro) splashIntro.innerHTML = m.splash_intro;
    if (mapSub && m.map_sub) mapSub.textContent = m.map_sub;
    if (mmHub && m.hub_label) mmHub.textContent = m.hub_label;
    if (mmLegend && MODE === "product-loop") {
      mmLegend.innerHTML =
        '<span class="mm-here-pill"># You Are Here (Cart)</span>' +
        '<span class="badge green">● Explored</span>' +
        '<span class="badge amber">○ Ready to Explore</span>';
    }
    if (m.prompt_placeholder) cmdInput.placeholder = m.prompt_placeholder;
    if (hintsEl && Array.isArray(m.prompt_chips) && m.prompt_chips.length) {
      hintsEl.innerHTML =
        "<span>Quick prompts:</span>" +
        m.prompt_chips
          .map((c) => `<button class="chip" type="button" data-cmd="${esc(c)}">${esc(c)}</button>`)
          .join("");
    }
  })();

  function setStatus(htmlText, celebrate) {
    statusBar.classList.toggle("celebrate", Boolean(celebrate));
    statusBar.innerHTML =
      `<span>${htmlText}</span>` +
      `<span style="font-family:var(--mono);font-size:0.78rem;">Press <code>/</code> for Prompt</span>`;
  }

  function esc(str) {
    return String(str == null ? "" : str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function anyOverlayOpen() {
    return Object.values(overlays).some((el) => el.classList.contains("active"));
  }

  function closeAllOverlays() {
    Object.values(overlays).forEach((el) => el.classList.remove("active"));
    canvas.focus({ preventScroll: true });
  }

  function openOverlay(name) {
    Object.entries(overlays).forEach(([k, el]) => {
      el.classList.toggle("active", k === name);
    });
  }

  function unlockSkill(skillId) {
    if (!skillId) return false;
    if (!progress.skillsUnlocked.includes(skillId)) {
      progress.skillsUnlocked.push(skillId);
      saveProgress(progress);
      updateHUD();
      const sk = REPO_DATA.skills.find((s) => s.id === skillId);
      if (sk) {
        setStatus(`<strong>★ Skill Unlocked:</strong> ${esc(sk.name)} — added to your Skill Book (press K).`, true);
      }
      return true;
    }
    return false;
  }

  function markDoorExplored(doorId) {
    if (!progress.doorsExplored.includes(doorId)) {
      progress.doorsExplored.push(doorId);
      saveProgress(progress);
      updateHUD();
    }
  }

  function markToolVisited(toolId, skillId) {
    if (!progress.toolsVisited.includes(toolId)) {
      progress.toolsVisited.push(toolId);
      saveProgress(progress);
    }
    if (skillId) unlockSkill(skillId);
    updateHUD();
  }

  function updateHUD() {
    const openDoors = REPO_DATA.doors.filter((d) => d.status === "open");
    const exploredOpen = openDoors.filter((d) => progress.doorsExplored.includes(d.id)).length;
    const v1Skills = REPO_DATA.skills.filter((s) => s.v1_unlockable);
    const unlockedV1 = v1Skills.filter((s) => progress.skillsUnlocked.includes(s.id)).length;
    hudProgress.textContent = `Aisles ${exploredOpen}/${openDoors.length} · Skills ${unlockedV1}/${v1Skills.length}`;
    renderQuickDoors();
  }

  function renderQuickDoors() {
    quickDoorsEl.innerHTML = "";
    REPO_DATA.doors.forEach((d) => {
      const btn = document.createElement("button");
      btn.type = "button";
      const explored = progress.doorsExplored.includes(d.id);
      btn.className = "door-pill " + (d.status === "open" ? (explored ? "open explored" : "open") : "locked");
      const icon = d.status === "open" ? (explored ? "✓" : "○") : "🔒";
      btn.textContent = `${icon} ${d.code}: ${d.short_label}`;
      btn.title = `Aisle ${d.number}: ${d.title} (${d.repo_folder})`;
      btn.addEventListener("click", () => navigateToDoor(d.id, true));
      quickDoorsEl.appendChild(btn);
    });
  }

  // -------------------------------------------------------------------------
  // Door Modals (Door 0 Tutorial, Door 1 PBIP Tools, Doors 2-5 Shareware)
  // -------------------------------------------------------------------------
  // 1-Click Products Showcase Drawer (#48 Yellow Team note)
  // -------------------------------------------------------------------------

  function openProductsShowcase() {
    if (MODE !== "product-loop") {
      const door1 = REPO_DATA.doors.find((d) => d.id === "door-1") || REPO_DATA.doors[0];
      if (door1) {
        player.x = door1.x;
        player.y = GROUND_Y - door1.y;
        openDoorModal(door1);
      }
      return;
    }

    const titleEl = document.getElementById("door-modal-title");
    const subEl = document.getElementById("door-modal-sub");
    const bodyEl = document.getElementById("door-modal-body");
    const pl = REPO_DATA.product_loop;
    const bites = pl.itsy_bitsy_bites;
    const rocks = pl.rocks_at_trains;
    const ut = pl.ut2004_mod;
    const tools = REPO_DATA.pbip_tools.tools || [];

    titleEl.textContent = "Products Showcase — Quick Launch";
    subEl.textContent = "Skip the Overworld walk and jump straight into any showcase product or skill catalog.";

    bodyEl.innerHTML = `
      <div class="tool-grid" style="margin-bottom:14px;">
        <article class="tool-card">
          <div>
            <div class="tool-meta">
              <span class="badge">Showcase 1</span>
              <span class="badge green">${tools.length} Browser Tools</span>
            </div>
            <h3>PBIP Workbench</h3>
            <p>Enterprise Power BI / PBIR browser tools: interactive mockups, layout editors, template gallery, and accessible theme studios.</p>
          </div>
          <div class="tool-actions">
            <button class="btn sm primary" type="button" data-jump-door="door-1">Open PBIP Workbench →</button>
          </div>
        </article>

        <article class="tool-card">
          <div>
            <div class="tool-meta">
              <span class="badge">Showcase 2</span>
              <span class="badge ${bites.playable ? "green" : "amber"}">${bites.playable ? "Playable Locally" : "Preview Card"}</span>
            </div>
            <h3>${esc(bites.title)}</h3>
            <p>${esc(bites.summary)}</p>
          </div>
          <div class="tool-actions">
            ${bites.playable
              ? `<a class="btn sm primary" href="${esc(bites.href)}" target="_blank" rel="noopener">Play Game ↗</a>`
              : ""}
            <button class="btn sm ${bites.playable ? "" : "primary"}" type="button" data-jump-door="door-2">Open Showcase Details →</button>
          </div>
        </article>

        <article class="tool-card">
          <div>
            <div class="tool-meta">
              <span class="badge">Showcase 3</span>
              <span class="badge ${rocks.playable ? "green" : "amber"}">${rocks.playable ? "Playable Locally" : "Preview Card"}</span>
            </div>
            <h3>${esc(rocks.title)}</h3>
            <p>${esc(rocks.summary)}</p>
          </div>
          <div class="tool-actions">
            ${rocks.playable
              ? `<a class="btn sm primary" href="${esc(rocks.href)}" target="_blank" rel="noopener">Play Game ↗</a>`
              : ""}
            <button class="btn sm ${rocks.playable ? "" : "primary"}" type="button" data-jump-door="door-3">Open Showcase Details →</button>
          </div>
        </article>

        <article class="tool-card">
          <div>
            <div class="tool-meta">
              <span class="badge">Showcase 4</span>
              <span class="badge amber">External GitHub Repo</span>
            </div>
            <h3>${esc(ut.title)}</h3>
            <p>${esc(ut.summary)}</p>
          </div>
          <div class="tool-actions">
            <a class="btn sm primary" href="${esc(ut.external_url)}" target="_blank" rel="noopener noreferrer">Open on GitHub ↗</a>
            <button class="btn sm" type="button" data-jump-door="door-4">Case Study Details →</button>
          </div>
        </article>
      </div>

      <div class="info-card" style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px;">
        <div>
          <h3 style="margin-bottom:4px;">Want the Process or Agent Skills?</h3>
          <p>Inspect the 3 composable Product Loop skills (Aisle 0) or browse the full <code>.agents/skills/</code> shelf (Aisle 5).</p>
        </div>
        <div style="display:flex;flex-wrap:wrap;gap:8px;">
          <button class="btn sm" type="button" data-jump-door="door-0">Aisle 0: The Product Loop</button>
          <button class="btn sm" type="button" data-jump-door="door-5">Aisle 5: Agent Skills</button>
        </div>
      </div>
    `;

    bodyEl.querySelectorAll("[data-jump-door]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const target = REPO_DATA.doors.find((d) => d.id === btn.getAttribute("data-jump-door"));
        if (target) {
          player.x = target.x;
          player.y = GROUND_Y - target.y;
          openDoorModal(target);
        }
      });
    });

    openOverlay("door");
    setStatus(`<strong>Products Showcase:</strong> Jumped straight to all 4 showcase products.`, false);
  }

  // -------------------------------------------------------------------------
  // Door Modals (PBIP mode & Product Loop mode)
  // -------------------------------------------------------------------------

  let activeSkillsFilter = "All";

  function openDoorModal(door) {
    const titleEl = document.getElementById("door-modal-title");
    const subEl = document.getElementById("door-modal-sub");
    const bodyEl = document.getElementById("door-modal-body");

    titleEl.textContent = `Aisle ${door.number}: ${door.title}`;
    subEl.textContent = `${door.episode} · Location: ${door.repo_folder}`;

    const kind = door.kind || (door.id === "door-0" ? "pbip-tutorial" : door.id === "door-1" ? "pbip-workbench" : "shareware-locked");

    if (kind === "product-loop") {
      markDoorExplored(door.id);
      renderProductLoopDoor0(bodyEl);
      setStatus(`<strong>Aisle 0 (The Product Loop):</strong> Discover → Prototype → Gate → Learn.`, false);
    } else if (kind === "pbip-tutorial") {
      markDoorExplored(door.id);
      const newlyUnlocked = unlockSkill("overworld-navigator");
      const tut = REPO_DATA.tutorial;
      bodyEl.innerHTML = `
        <div class="info-card" style="margin-bottom:12px;border-color:rgba(110,231,168,0.5);">
          <h3>Welcome to Tutorial Hall ${newlyUnlocked ? "— ★ Overworld Navigator Badge Unlocked!" : "✓"}</h3>
          <p>${esc(tut.plain_overview)}</p>
        </div>
        <div class="info-card" style="margin-bottom:12px;">
          <h3>Why This Repository Exists</h3>
          <p>${esc(tut.why_exists)}</p>
        </div>
        <h3 style="margin:14px 0 6px;font-size:0.95rem;color:var(--amber);font-family:var(--mono);">How Data Moves Here (4 Simple Stages)</h3>
        <div class="lineage-strip">
          ${tut.lineage_steps.map((s) => `
            <div class="lineage-node">
              <strong>${esc(s.label)}</strong>
              <span>${esc(s.desc)}</span>
            </div>
          `).join("")}
        </div>
        <div class="info-card" style="margin-top:12px;">
          <h3>Your Next Quest</h3>
          <p>Head right to <strong>Door 1: PBIP Tools Arcade</strong> (walk &amp; jump, click the door, or type <code>navigate to door 1</code>) to explore 6 interactive browser tools and unlock 3 real repository skills.</p>
        </div>
        <details class="tech-drawer">
          <summary>Under the Hood (For Engineers — README.md)</summary>
          <p style="margin:8px 0 4px;">${esc(tut.engineer_notes)}</p>
          <p style="margin:0;font-family:var(--mono);font-size:0.78rem;">Source file: <code>${esc(tut.source_path)}</code></p>
        </details>
      `;
      if (!newlyUnlocked) {
        setStatus(`<strong>Door 0 (Tutorial Hall):</strong> Reviewed plain-English guide from README.md.`, false);
      }
    } else if (kind === "pbip-workbench") {
      markDoorExplored(door.id);
      renderDoor1Body(bodyEl);
      setStatus(`<strong>Aisle 1 (${esc(door.title)}):</strong> Open or inspect any tool card to unlock its matching skill!`, false);
    } else if (kind === "itsy-bitsy-bites") {
      markDoorExplored(door.id);
      renderItsyBitsyDoor(bodyEl);
      setStatus(`<strong>Aisle 2 (Itsy-Bitsy Bites Shelf):</strong> Showcase 2 — Rapid Game MVP.`, false);
    } else if (kind === "rocks-at-trains") {
      markDoorExplored(door.id);
      renderRocksAtTrainsDoor(bodyEl);
      setStatus(`<strong>Aisle 3 (Rocks @ Trains Shelf):</strong> Showcase 3 — Holiday Arcade Gallery Shooter.`, false);
    } else if (kind === "ut2004-mod") {
      markDoorExplored(door.id);
      renderUT2004Door(bodyEl);
      setStatus(`<strong>Aisle 4 (UT2004 Mod2004 Partner Aisle):</strong> Showcase 4 — Self-Improvement Loop case study.`, false);
    } else if (kind === "agent-skills") {
      markDoorExplored(door.id);
      renderAgentSkillsDoor(bodyEl);
      setStatus(`<strong>Aisle 5 (Agent Skills Shelf):</strong> Browsing ${REPO_DATA.skills.length} cataloged agent skills.`, false);
    } else {
      // Shareware locked shelves (Aisles 2-5 in pbip mode)
      const lockedSkills = REPO_DATA.skills.filter((s) => (door.unlocks_skills || []).includes(s.id));
      bodyEl.innerHTML = `
        <div class="shareware-banner">
          <strong>★ STOCKING SOON — ${esc(door.episode.toUpperCase())} ★</strong>
          <p style="margin:0;font-size:0.9rem;color:var(--text);">
            Just like classic 1990s PC shareware, Episode I stocks the Store Directory and PBIP Tools Shelf.
            This aisle previews real content already sitting in <code>${esc(door.repo_folder)}</code>!
          </p>
        </div>
        <p style="margin:0 0 8px;font-size:0.93rem;"><strong>Live Snapshot:</strong> ${esc(door.tagline)}</p>
        <ul class="bullet-list">
          ${(door.teaser_bullets || []).map((b) => `<li>${esc(b)}</li>`).join("")}
        </ul>
        ${lockedSkills.length ? `
          <div class="info-card" style="border-style:dashed;">
            <h3 style="color:var(--amber);">Skills Stocking on This Shelf</h3>
            <p>${lockedSkills.map((s) => `<strong>${esc(s.name)}</strong> (${esc(s.id)})`).join(" · ")}</p>
          </div>
        ` : ""}
        <p style="margin:14px 0 0;font-size:0.84rem;color:var(--muted);">
          <em>Nothing in the real repository is actually locked—you can open <code>${esc(door.repo_folder)}</code> directly on disk or GitHub anytime.</em>
        </p>
      `;
      setStatus(`<strong>Aisle ${door.number} (${esc(door.title)}):</strong> Stocking soon preview — ${esc(door.counts_badge)}.`, false);
    }

    openOverlay("door");
  }

  function renderProductLoopDoor0(container) {
    const pl = REPO_DATA.product_loop;
    const coreSkills = REPO_DATA.skills.filter((s) => s.core_loop);
    container.innerHTML = `
      <div class="info-card" style="margin-bottom:12px;border-color:rgba(110,231,168,0.5);">
        <h3>The Product Development Loop</h3>
        <p>Each of the 3 core skills works <strong>standalone</strong> on any project and <strong>composes</strong> cleanly into a repeatable 4-stage loop: <strong>Discover → Prototype → Gate → Learn</strong>.</p>
      </div>
      <div class="lineage-strip">
        ${pl.stages.map((st) => `
          <div class="lineage-node">
            <strong>${esc(st.label)}</strong>
            <span>${esc(st.desc)}</span>
          </div>
        `).join("")}
      </div>
      <h3 style="margin:14px 0 8px;font-size:0.95rem;color:var(--amber);font-family:var(--mono);">3 Composable Core Skills</h3>
      <div class="tool-grid">
        ${coreSkills.map((s) => {
          const unlocked = progress.skillsUnlocked.includes(s.id);
          return `
            <article class="tool-card ${unlocked ? "visited" : ""}">
              <div>
                <div class="tool-meta">
                  <span class="badge">${esc(s.stage || "Core Loop")}</span>
                  <span class="badge ${unlocked ? "green" : "amber"}">${unlocked ? "✓ Unlocked" : "Ready"}</span>
                </div>
                <h3>${esc(s.name)}</h3>
                <p>${esc(s.plain_summary)}</p>
                <p style="margin-top:6px;font-size:0.78rem;color:#8fa4d4;"><code>${esc(s.id)}</code></p>
              </div>
              <div class="tool-actions">
                <button class="btn sm ${unlocked ? "" : "primary"}" type="button" data-unlock-core="${esc(s.id)}">
                  ${unlocked ? "Unlocked ✓" : "Unlock Skill"}
                </button>
              </div>
            </article>
          `;
        }).join("")}
      </div>
      <div class="info-card" style="margin-top:12px;display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px;">
        <div>
          <h3>Next: See the Loop in Action</h3>
          <p>Jump straight to the 3 showcase products built with this workflow.</p>
        </div>
        <button class="btn sm amber" type="button" id="btn-loop-to-products">Open Products Showcase →</button>
      </div>
    `;
    container.querySelectorAll("[data-unlock-core]").forEach((btn) => {
      btn.addEventListener("click", () => {
        unlockSkill(btn.getAttribute("data-unlock-core"));
        renderProductLoopDoor0(container);
      });
    });
    const toProducts = container.querySelector("#btn-loop-to-products");
    if (toProducts) toProducts.addEventListener("click", openProductsShowcase);
  }

  function renderItsyBitsyDoor(container) {
    const bites = REPO_DATA.product_loop.itsy_bitsy_bites;
    container.innerHTML = `
      <div class="info-card" style="margin-bottom:12px;border-color:${bites.playable ? "rgba(110,231,168,0.55)" : "rgba(247,185,85,0.55)"};">
        <h3>${esc(bites.title)} — ${bites.playable ? "Playable Offline MVP" : "Showcase Preview Card"}</h3>
        <p>${esc(bites.summary)}</p>
      </div>
      <ul class="bullet-list">
        ${bites.highlights.map((h) => `<li>${esc(h)}</li>`).join("")}
      </ul>
      <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:12px 0;">
        ${bites.playable
          ? `<a class="btn primary" href="${esc(bites.href)}" target="_blank" rel="noopener">Play Itsy-Bitsy Bites ↗</a>`
          : `<span class="badge amber">Expected at <code>${esc(bites.repo_path)}</code> when materialized in the public spinout repo</span>`}
      </div>
      <details class="tech-drawer">
        <summary>Included Showcase Artifacts (${bites.artifacts.length})</summary>
        <ul class="bullet-list" style="margin-bottom:4px;">
          ${bites.artifacts.map((a) => `<li><code>${esc(a)}</code></li>`).join("")}
        </ul>
      </details>
    `;
  }

  function renderRocksAtTrainsDoor(container) {
    const rocks = REPO_DATA.product_loop.rocks_at_trains;
    container.innerHTML = `
      <div class="info-card" style="margin-bottom:12px;border-color:${rocks.playable ? "rgba(110,231,168,0.55)" : "rgba(247,185,85,0.55)"};">
        <h3>${esc(rocks.title)} — ${rocks.playable ? "Playable Offline Holiday Arcade" : "Showcase Preview Card"}</h3>
        <p>${esc(rocks.summary)}</p>
      </div>
      <ul class="bullet-list">
        ${rocks.highlights.map((h) => `<li>${esc(h)}</li>`).join("")}
      </ul>
      <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:12px 0;">
        ${rocks.playable
          ? `<a class="btn primary" href="${esc(rocks.href)}" target="_blank" rel="noopener">Play Rocks @ Trains ↗</a>`
          : `<span class="badge amber">Expected at <code>${esc(rocks.repo_path)}</code> when materialized</span>`}
      </div>
      <details class="tech-drawer">
        <summary>Included Showcase Artifacts (${rocks.artifacts.length})</summary>
        <ul class="bullet-list" style="margin-bottom:4px;">
          ${rocks.artifacts.map((a) => `<li><code>${esc(a)}</code></li>`).join("")}
        </ul>
      </details>
    `;
  }

  function renderUT2004Door(container) {
    const ut = REPO_DATA.product_loop.ut2004_mod;
    container.innerHTML = `
      <div class="info-card" style="margin-bottom:12px;border-color:rgba(92,225,230,0.5);">
        <h3>${esc(ut.title)} — Self-Improvement Loop Case Study</h3>
        <p>${esc(ut.summary)}</p>
      </div>
      <h3 style="margin:14px 0 6px;font-size:0.95rem;color:var(--amber);font-family:var(--mono);">5-Stage Self-Improvement Loop</h3>
      <div class="lineage-strip">
        ${ut.loop_stages.map((st) => `
          <div class="lineage-node">
            <strong>${esc(st.label)}</strong>
            <span>${esc(st.desc)}</span>
          </div>
        `).join("")}
      </div>
      <ul class="bullet-list">
        ${ut.highlights.map((h) => `<li>${esc(h)}</li>`).join("")}
      </ul>
      <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:12px;">
        <a class="btn primary" href="${esc(ut.external_url)}" target="_blank" rel="noopener noreferrer">Open ianfinkdata/unreal on GitHub ↗</a>
        <span style="font-size:0.82rem;color:var(--muted);">External reference link (zero duplicated binaries)</span>
      </div>
    `;
  }

  function renderAgentSkillsDoor(container) {
    const allSkills = REPO_DATA.skills;
    const comingSoonSkills = allSkills.filter((s) => s.coming_soon);
    const filters = ["All", "Core Loop", "Available Now", "Coming Soon"];
    const filtered = allSkills.filter((s) => {
      if (activeSkillsFilter === "Core Loop") return Boolean(s.core_loop);
      if (activeSkillsFilter === "Available Now") return Boolean(s.v1_unlockable);
      if (activeSkillsFilter === "Coming Soon") return Boolean(s.coming_soon);
      return true;
    });

    container.innerHTML = `
      <p style="margin:0 0 10px;font-size:0.88rem;line-height:1.45;">
        Skills discovered dynamically from <code>.agents/skills/</code> alongside the 3 composable Product Loop skills.
      </p>
      ${comingSoonSkills.length ? `
        <div class="shareware-banner" style="margin-bottom:10px;padding:10px 12px;">
          <strong>★ COMING SOON (BLUE TEAM — LEARN &amp; IMPROVE) ★</strong>
          <p style="margin:0;font-size:0.84rem;color:var(--text);">
            ${comingSoonSkills.length} CLI/agent skills (${comingSoonSkills.map((s) => `<code>${esc(s.id)}</code>`).join(", ")})
            work in your editor/terminal today, and interactive shelf walkthroughs are planned for a future Blue Team iteration.
            Your Skill Book tracks the <strong>${allSkills.filter((s) => s.v1_unlockable).length} interactive v1 skills</strong>.
          </p>
        </div>
      ` : ""}
      <div class="filter-row">
        ${filters.map((f) => `
          <button type="button" class="btn sm ${f === activeSkillsFilter ? "primary" : ""}" data-skill-filter="${esc(f)}">${esc(f)}</button>
        `).join("")}
        <button type="button" class="btn sm amber" id="btn-open-skillbook-from-door" style="margin-left:auto;">Open Skill Book (K)</button>
      </div>
      <div class="skill-grid compact">
        ${filtered.map((s) => {
          const unlocked = progress.skillsUnlocked.includes(s.id);
          const isComingSoon = Boolean(s.coming_soon);
          const badgeHtml = isComingSoon
            ? '<span class="badge locked">Coming Soon</span>'
            : (s.core_loop
                ? '<span class="badge amber">Core Loop</span>'
                : '<span class="badge green">Aisle 1</span>');
          return `
            <article class="skill-card compact ${isComingSoon ? "silhouette" : (unlocked ? "unlocked" : "")}">
              <div class="skill-head">
                <h3 title="${esc(s.name)}" style="color:${unlocked ? "var(--green)" : "var(--text)"};">${esc(s.name)}</h3>
                ${badgeHtml}
              </div>
              <p>${esc(s.plain_summary)}</p>
              <p class="skill-path" title="${esc(s.repo_path)}"><code>${esc(s.repo_path)}</code></p>
            </article>
          `;
        }).join("")}
      </div>
    `;
    container.querySelectorAll("[data-skill-filter]").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeSkillsFilter = btn.getAttribute("data-skill-filter");
        renderAgentSkillsDoor(container);
      });
    });
    const openSb = container.querySelector("#btn-open-skillbook-from-door");
    if (openSb) openSb.addEventListener("click", openSkillBook);
  }

  function renderDoor1Body(container) {
    const tools = REPO_DATA.pbip_tools.tools;
    const templates = REPO_DATA.pbip_tools.templates;
    const repoRelDir = REPO_DATA.pbip_tools.repo_rel_dir || "PBIP_Tools";
    const categories = ["All", ...Array.from(new Set(tools.map((t) => t.category)))];
    const filtered = activeDoorFilter === "All"
      ? tools
      : tools.filter((t) => t.category === activeDoorFilter);

    container.innerHTML = `
      <p style="margin:0 0 12px;font-size:0.92rem;line-height:1.5;">
        Every tool below is a standalone web page already inside <code>${esc(repoRelDir)}/</code>.
        Click <strong>Open Tool ↗</strong> to launch it in a new tab, or click <strong>Inspect Card</strong> to log your discovery and unlock its matching skill.
      </p>
      <div class="filter-row" id="door1-filters">
        ${categories.map((cat) => `
          <button type="button" class="btn sm ${cat === activeDoorFilter ? "primary" : ""}" data-cat="${esc(cat)}">${esc(cat)}</button>
        `).join("")}
        <button type="button" class="btn sm amber" id="btn-inspect-all" style="margin-left:auto;">Unlock All Skills</button>
      </div>
      <div class="tool-grid">
        ${filtered.map((t) => {
          const visited = progress.toolsVisited.includes(t.id);
          return `
            <article class="tool-card ${visited ? "visited" : ""}">
              <div>
                <div class="tool-meta">
                  <span class="badge">${esc(t.category)}</span>
                  <span class="badge ${visited ? "green" : "amber"}">${visited ? "✓ Discovered" : "New"}</span>
                </div>
                <h3>${esc(t.friendly_name)}</h3>
                <p>${esc(t.plain_summary)}</p>
                <p style="margin-top:6px;font-size:0.78rem;color:#8fa4d4;">Best for: ${esc(t.audience)}</p>
                <div class="tech-box" id="tech-${esc(t.id)}">
                  File: ${esc(t.repo_path)}<br/>
                  HTML Title: ${esc(t.raw_title)}<br/>
                  Unlocks Skill: ${esc(t.skill_id)}
                </div>
              </div>
              <div class="tool-actions">
                <a class="btn sm primary" href="${esc(t.href)}" target="_blank" rel="noopener"
                   data-visit-tool="${esc(t.id)}" data-skill="${esc(t.skill_id)}">Open Tool ↗</a>
                <button class="btn sm" type="button"
                        data-inspect-tool="${esc(t.id)}" data-skill="${esc(t.skill_id)}">
                  ${visited ? "Inspected ✓" : "Inspect Card"}
                </button>
                <button class="btn sm" type="button" data-toggle-tech="tech-${esc(t.id)}">Under the Hood</button>
              </div>
            </article>
          `;
        }).join("")}
      </div>
      <details class="tech-drawer">
        <summary>Reusable JSON Layout Templates (${templates.length} files in ${esc(repoRelDir)}/templates/)</summary>
        <ul class="bullet-list" style="margin-bottom:4px;">
          ${templates.map((tp) => `<li><code>${esc(tp.filename)}</code> — ${esc(tp.plain_summary)}</li>`).join("")}
        </ul>
      </details>
    `;

    container.querySelectorAll("[data-cat]").forEach((btn) => {
      btn.addEventListener("click", () => {
        activeDoorFilter = btn.getAttribute("data-cat");
        renderDoor1Body(container);
      });
    });
    const inspectAllBtn = container.querySelector("#btn-inspect-all");
    if (inspectAllBtn) {
      inspectAllBtn.addEventListener("click", () => {
        tools.forEach((t) => markToolVisited(t.id, t.skill_id));
        renderDoor1Body(container);
        setStatus(`<strong>★ All Aisle 1 Tools Inspected!</strong> Unlocked all 3 PBIP Tools skills in your Skill Book.`, true);
      });
    }
    container.querySelectorAll("[data-visit-tool]").forEach((link) => {
      link.addEventListener("click", () => {
        markToolVisited(link.getAttribute("data-visit-tool"), link.getAttribute("data-skill"));
        renderDoor1Body(container);
      });
    });
    container.querySelectorAll("[data-inspect-tool]").forEach((btn) => {
      btn.addEventListener("click", () => {
        markToolVisited(btn.getAttribute("data-inspect-tool"), btn.getAttribute("data-skill"));
        renderDoor1Body(container);
      });
    });
    container.querySelectorAll("[data-toggle-tech]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const box = document.getElementById(btn.getAttribute("data-toggle-tech"));
        if (box) box.classList.toggle("show");
      });
    });
  }

  // -------------------------------------------------------------------------
  // Mind-Map Overlay
  // -------------------------------------------------------------------------

  function findClosestAisle() {
    let closest = REPO_DATA.doors[0] || null;
    let bestDist = Infinity;
    for (const d of REPO_DATA.doors) {
      const dx = Math.abs(player.x - d.x);
      if (dx < bestDist) {
        bestDist = dx;
        closest = d;
      }
    }
    return closest;
  }

  function createMindMapNode(d, closestId, extraClass) {
    const explored = progress.doorsExplored.includes(d.id);
    const isHere = d.id === closestId;
    const cls = d.status === "open" ? (explored ? "explored" : "ready") : "locked";
    const statusBadge =
      d.status === "open"
        ? (explored ? '<span class="badge green">✓ Explored</span>' : '<span class="badge amber">○ Ready</span>')
        : '<span class="badge locked">🔒 Shareware</span>';
    const hereBadge = isHere
      ? '<span class="mm-here-pill" data-you-are-here="true"># You Are Here</span>'
      : "";

    let leaves = [];
    if (d.kind === "product-loop") {
      leaves = ["prd-brd-requirements", "product-prototype-loop", "red-yellow-blue-audit"];
    } else if (d.kind === "pbip-workbench" || d.id === "door-1") {
      leaves = REPO_DATA.pbip_tools.tools.map((t) => t.friendly_name);
    } else if (d.kind === "itsy-bitsy-bites") {
      leaves = ["Offline HTML/JS Game", "94-Assertion Suite", "Phase 0-4 Artifacts"];
    } else if (d.kind === "rocks-at-trains") {
      leaves = ["Mid-Morning Philly Arcade", "19-Assertion Suite", "Phase 0-4 Artifacts"];
    } else if (d.kind === "ut2004-mod") {
      leaves = ["github.com/ianfinkdata/unreal", "RECALL→REFLECT Loop", "ucc Oracle"];
    } else if (d.kind === "agent-skills") {
      leaves = REPO_DATA.skills.map((s) => s.id);
    } else if (d.id === "door-0") {
      leaves = ["Plain-English README", "4-Stage Lineage", "Controls Guide"];
    } else {
      leaves = [d.repo_folder, d.counts_badge];
    }

    const card = document.createElement("button");
    card.type = "button";
    card.className = `mm-node ${cls}${isHere ? " here" : ""}${extraClass ? " " + extraClass : ""}`;
    card.dataset.doorId = d.id;
    card.innerHTML = `
      <div class="mm-node-head">
        <span class="mm-node-title">Aisle ${d.number}: ${esc(d.title)}</span>
        <span class="mm-node-badges">${hereBadge}${statusBadge}</span>
      </div>
      <div class="mm-node-desc">${esc(d.tagline)}</div>
      <div class="mm-leaves">
        ${leaves.slice(0, 4).map((l) => `<span class="mm-leaf">${esc(l)}</span>`).join("")}
        ${leaves.length > 4 ? `<span class="mm-leaf">+${leaves.length - 4} more</span>` : ""}
      </div>
    `;
    card.addEventListener("click", () => {
      closeAllOverlays();
      navigateToDoor(d.id, true);
    });
    return card;
  }

  function openMindMap() {
    const grid = document.getElementById("mindmap-grid");
    grid.innerHTML = "";
    const doors = REPO_DATA.doors || [];
    const closest = findClosestAisle();
    const closestId = closest ? closest.id : "";

    const floorplan = document.createElement("div");
    floorplan.className = "mm-floorplan";
    floorplan.setAttribute("aria-label", "Store Floor Plan");

    if (doors.length >= 3) {
      const entranceDoor = doors[0];
      const backWallDoor = doors[doors.length - 1];
      const mainAisles = doors.slice(1, doors.length - 1);

      // Zone 1: Store Entrance / Directory (Front)
      const entranceZone = document.createElement("section");
      entranceZone.className = "mm-zone mm-zone-entrance";
      entranceZone.innerHTML = `
        <div class="mm-zone-label">
          <span>Store Entrance &amp; Directory (Front)</span>
          <span>Start Here</span>
        </div>
      `;
      entranceZone.appendChild(createMindMapNode(entranceDoor, closestId, "mm-node-entrance"));
      floorplan.appendChild(entranceZone);

      // Front Walkway Corridor
      const frontCorridor = document.createElement("div");
      frontCorridor.className = "mm-corridor";
      frontCorridor.textContent = "↕ Main Shopping Walkway · Click Any Aisle To Roll #-Cart ↕";
      floorplan.appendChild(frontCorridor);

      // Zone 2: Main Shopping Floor (Parallel Shelving Aisles)
      const mainZone = document.createElement("section");
      mainZone.className = "mm-zone mm-zone-main";
      mainZone.innerHTML = `
        <div class="mm-zone-label">
          <span>Main Shopping Floor (Product Aisles)</span>
          <span>${mainAisles.length} Parallel Aisles</span>
        </div>
      `;
      const aislesRow = document.createElement("div");
      aislesRow.className = `mm-aisles-row${mainAisles.length === 4 ? " cols-4" : ""}`;
      mainAisles.forEach((d) => {
        aislesRow.appendChild(createMindMapNode(d, closestId, ""));
      });
      mainZone.appendChild(aislesRow);
      floorplan.appendChild(mainZone);

      // Back Walkway Corridor
      const backCorridor = document.createElement("div");
      backCorridor.className = "mm-corridor";
      backCorridor.textContent = "↕ Back Wall Specialty Counter ↕";
      floorplan.appendChild(backCorridor);

      // Zone 3: Back Wall / Specialty Counter (Full-Width)
      const backZone = document.createElement("section");
      backZone.className = "mm-zone mm-zone-back";
      backZone.innerHTML = `
        <div class="mm-zone-label">
          <span>Back Wall · Specialty Counter</span>
          <span>Full-Width Counter</span>
        </div>
      `;
      backZone.appendChild(createMindMapNode(backWallDoor, closestId, "mm-node-counter"));
      floorplan.appendChild(backZone);
    } else {
      doors.forEach((d) => floorplan.appendChild(createMindMapNode(d, closestId, "")));
    }

    grid.appendChild(floorplan);
    openOverlay("map");
    const whereText = closest ? ` Your #-cart is near <strong>Aisle ${closest.number}</strong>.` : "";
    setStatus(`<strong>Store Floor Plan Open:</strong>${whereText} Click any aisle to roll your cart directly to that shelf.`, false);
  }

  // -------------------------------------------------------------------------
  // Skill Book Overlay
  // -------------------------------------------------------------------------

  function openSkillBook() {
    const grid = document.getElementById("skill-grid");
    const label = document.getElementById("skill-progress-label");
    const fill = document.getElementById("skill-progress-fill");

    const v1Skills = REPO_DATA.skills.filter((s) => s.v1_unlockable);
    const unlockedV1 = v1Skills.filter((s) => progress.skillsUnlocked.includes(s.id)).length;
    const pct = v1Skills.length ? Math.round((unlockedV1 / v1Skills.length) * 100) : 0;

    const progPrefix = MODE === "product-loop" ? "Skill Progress" : "Episode I Progress";
    const comingSoonCount = REPO_DATA.skills.filter((s) => s.coming_soon).length;
    label.textContent = comingSoonCount
      ? `${progPrefix}: ${unlockedV1} / ${v1Skills.length} Unlockable Skills (${pct}%) · ${comingSoonCount} Coming Soon`
      : `${progPrefix}: ${unlockedV1} / ${v1Skills.length} Unlockable Skills (${pct}%) · ${REPO_DATA.skills.length} Total`;
    fill.style.width = `${pct}%`;

    grid.innerHTML = REPO_DATA.skills.map((s) => {
      const unlocked = progress.skillsUnlocked.includes(s.id);
      const cls = unlocked ? "unlocked" : "silhouette";
      const badge = unlocked
        ? '<span class="badge green">★ Unlocked</span>'
        : (s.coming_soon
            ? '<span class="badge locked">Coming Soon</span>'
            : (s.v1_unlockable
                ? `<span class="badge amber">${MODE === "product-loop" ? "Ready" : "Ready in Episode I"}</span>`
                : `<span class="badge locked">🔒 ${esc(s.episode)}</span>`));

      return `
        <article class="skill-card ${cls}">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:6px;">
            <h3 style="margin:0;color:${unlocked ? "var(--green)" : "var(--text)"};">${esc(s.name)}</h3>
            ${badge}
          </div>
          <p>${esc(s.plain_summary)}</p>
          <p style="font-size:0.79rem;color:var(--cyan);"><strong>When to use:</strong> ${esc(s.when_to_use)}</p>
          <details class="tech-drawer" style="margin-top:8px;padding:6px 8px;">
            <summary>Under the Hood</summary>
            <p style="margin:6px 0 2px;font-family:var(--mono);font-size:0.74rem;">Skill ID: ${esc(s.id)}</p>
            <p style="margin:0;font-family:var(--mono);font-size:0.74rem;">Path: ${esc(s.repo_path)}</p>
          </details>
        </article>
      `;
    }).join("");

    openOverlay("skills");
    setStatus(`<strong>Skill Book:</strong> ${unlockedV1}/${v1Skills.length} Episode I skills unlocked.`, false);
  }

  // -------------------------------------------------------------------------
  // Navigation & Offline Plain-English Command Parser
  // -------------------------------------------------------------------------

  function findNearbyDoor() {
    let best = null;
    let bestDist = 48;
    for (const d of REPO_DATA.doors) {
      const dx = Math.abs(player.x - d.x);
      const dy = Math.abs((GROUND_Y - player.y) - d.y);
      if (dx < bestDist && dy < 45) {
        best = d;
        bestDist = dx;
      }
    }
    return best;
  }

  function navigateToDoor(doorId, autoOpen) {
    const door = REPO_DATA.doors.find((d) => d.id === doorId);
    if (!door) return;
    closeAllOverlays();
    player.targetX = door.x;
    player.pendingDoorId = autoOpen ? door.id : null;
    if (door.y > 0 && player.onGround) {
      player.vy = -10.5;
      player.onGround = false;
    }
    setStatus(`<strong>Rolling →</strong> Pushing #-cart to Aisle ${door.number}: ${esc(door.title)}...`, false);
  }

  function runCommand(rawInput) {
    const trimmed = rawInput.trim();
    if (!trimmed) return;
    cmdHistory.unshift(trimmed);
    if (cmdHistory.length > 40) cmdHistory.pop();
    cmdHistoryIdx = -1;

    const clean = trimmed
      .toLowerCase()
      .replace(/[?!.,]/g, " ")
      .replace(/\b(please|can you|could you|take me to|i want to|let me)\b/g, " ")
      .replace(/\s+/g, " ")
      .trim();

    // 1. Start / close / back
    if (/^(start|begin|enter overworld|play)$/.test(clean)) {
      closeAllOverlays();
      setStatus(`<strong>Overworld Active!</strong> Use arrows, clicks, or prompts to explore.`, false);
      return;
    }
    if (/^(close|back|exit|leave|cancel)$/.test(clean)) {
      closeAllOverlays();
      setStatus(`<strong>Closed overlay.</strong> Back on the Overworld stage.`, false);
      return;
    }

    // 2. Help / list / where / products shortcut
    if (/^(help|commands|how to play|\?)$/.test(clean) || clean.includes("what can i type")) {
      const cmdHint =
        MODE === "product-loop"
          ? `<code>navigate to aisle 1</code> · <code>open product loop</code> · <code>go to aisle 2</code> · <code>open ut2004</code> · <code>open skills</code> · <code>products</code> · <code>show map</code> · <code>what have i unlocked</code>`
          : `<code>navigate to aisle 0-5</code> · <code>open tutorial</code> · <code>open theme generator</code> · <code>products</code> · <code>show map</code> · <code>what have i unlocked</code> · <code>walk left/right</code> · <code>jump</code> · <code>reset progress</code>`;
      setStatus(`<strong>Commands:</strong> ${cmdHint}`, false);
      return;
    }
    if (
      clean === "products" ||
      clean.includes("jump to products") ||
      clean.includes("jump straight to products") ||
      clean.includes("show products") ||
      clean === "showcase"
    ) {
      openProductsShowcase();
      return;
    }
    if (clean.includes("list aisles") || clean === "aisles" || clean.includes("list doors") || clean === "doors") {
      const summary = REPO_DATA.doors.map((d) => `${d.code} ${d.title} (${d.status})`).join(" | ");
      setStatus(`<strong>Aisles:</strong> ${esc(summary)}`, false);
      return;
    }
    if (clean.includes("where am i") || clean === "where" || clean === "location") {
      const near = findNearbyDoor();
      setStatus(
        near
          ? `<strong>Location:</strong> Parked in front of Aisle ${near.number} (${esc(near.title)}). Type <code>open</code> or press Enter.`
          : `<strong>Location:</strong> Rolling on the Market floor (x=${Math.round(player.x)}). Try <code>navigate to aisle 0</code> or <code>aisle 1</code>.`,
        false
      );
      return;
    }

    // 3. Map & Skill Book (in product-loop mode, "open skills" / "agent skills" routes to Door 4)
    if (clean.includes("map") || clean.includes("mindmap") || clean.includes("mind map")) {
      if (clean.startsWith("close") || clean.startsWith("hide")) {
        closeAllOverlays();
        setStatus(`<strong>Mind-Map closed.</strong>`, false);
      } else {
        openMindMap();
      }
      return;
    }
    const wantsSkillCatalogDoor =
      MODE === "product-loop" &&
      !clean.includes("skill book") &&
      !clean.includes("unlock") &&
      !clean.includes("progress") &&
      (clean === "skills" || clean === "open skills" || clean.includes("agent skills") || clean.includes("skills catalog"));
    if (wantsSkillCatalogDoor) {
      navigateToDoor("door-4", true);
      return;
    }
    if (
      clean.includes("skill book") ||
      clean.includes("unlock") ||
      clean.includes("progress") ||
      clean.includes("inventory") ||
      clean.includes("badge") ||
      (MODE !== "product-loop" && clean.includes("skill"))
    ) {
      if (clean.includes("reset")) {
        resetAllProgress();
      } else {
        openSkillBook();
      }
      return;
    }

    // 4. Reset
    if (clean.includes("reset")) {
      resetAllProgress();
      return;
    }

    // 5. Direct Door 1 tool lookup (e.g., "open theme generator", "launch template gallery")
    for (const t of REPO_DATA.pbip_tools.tools) {
      const hay = `${t.friendly_name} ${t.filename} ${t.id} ${t.category}`.toLowerCase();
      const tokens = clean
        .replace(/^(open|launch|inspect|show|go to|navigate to)\s+/, "")
        .trim();
      if (
        tokens.length >= 4 &&
        (hay.includes(tokens) ||
          (tokens.includes("gallery") && t.id.includes("gallery")) ||
          (tokens.includes("mobile layout") && t.id.includes("mobile_layout")) ||
          (tokens.includes("layout") && !tokens.includes("mobile") && t.id === "pbir_layout_editor") ||
          (tokens.includes("mobile theme") && t.id.includes("mobile_theme")) ||
          (tokens.includes("theme") && !tokens.includes("mobile") && t.id === "pbir_theme_generator") ||
          (tokens.includes("mockup") && t.id.includes("mockup")))
      ) {
        markDoorExplored("door-1");
        markToolVisited(t.id, t.skill_id);
        player.x = REPO_DATA.doors[1].x;
        player.y = GROUND_Y - REPO_DATA.doors[1].y;
        openDoorModal(REPO_DATA.doors[1]);
        setStatus(
          `<strong>Found Tool:</strong> ${esc(t.friendly_name)} inside Aisle 1! Marked discovered &amp; unlocked <code>${esc(t.skill_id)}</code>.`,
          true
        );
        return;
      }
    }

    // 6. Inspect all tools shortcut
    if (clean.includes("inspect all") || clean.includes("unlock all")) {
      markDoorExplored("door-1");
      REPO_DATA.pbip_tools.tools.forEach((t) => markToolVisited(t.id, t.skill_id));
      openDoorModal(REPO_DATA.doors[1]);
      setStatus(`<strong>★ All Aisle 1 tools inspected!</strong> Check your Skill Book (press K).`, true);
      return;
    }

    // 7. Match a Door by alias or number
    const stripped = clean.replace(/^(navigate to|go to|walk to|move to|enter|open|visit|inspect|warp to)\s+/, "").trim();
    for (const d of REPO_DATA.doors) {
      if (
        d.aliases.some((a) => stripped === a || clean.includes(a)) ||
        stripped === d.title.toLowerCase()
      ) {
        navigateToDoor(d.id, true);
        return;
      }
    }

    // 8. Basic movement & open nearby
    if (clean === "open" || clean === "enter") {
      const near = findNearbyDoor();
      if (near) {
        openDoorModal(near);
      } else {
        setStatus(`No door right beside you—try <code>navigate to door 0</code> or <code>navigate to door 1</code>.`, false);
      }
      return;
    }
    if (clean.includes("jump")) {
      closeAllOverlays();
      if (player.onGround) {
        player.vy = -10.5;
        player.onGround = false;
      }
      setStatus(`<strong>Jump!</strong>`, false);
      return;
    }
    if (clean.includes("left")) {
      closeAllOverlays();
      player.targetX = Math.max(40, player.x - 130);
      player.pendingDoorId = null;
      setStatus(`<strong>Walking left...</strong>`, false);
      return;
    }
    if (clean.includes("right")) {
      closeAllOverlays();
      player.targetX = Math.min(STAGE_W - 40, player.x + 130);
      player.pendingDoorId = null;
      setStatus(`<strong>Walking right...</strong>`, false);
      return;
    }

    // Friendly offline fallback
    setStatus(
      `I'm an offline command bar—not an AI yet! Try <code>navigate to door 1</code>, <code>open tutorial</code>, <code>show map</code>, or <code>help</code>.`,
      false
    );
  }

  function resetAllProgress() {
    progress = { doorsExplored: [], toolsVisited: [], skillsUnlocked: [] };
    saveProgress(progress);
    updateHUD();
    if (overlays.skills.classList.contains("active")) openSkillBook();
    setStatus(`<strong>Progress Reset.</strong> Ready for a fresh playtest!`, false);
  }

  // -------------------------------------------------------------------------
  // Physics & 8-Bit Stick-Figure Rendering
  // -------------------------------------------------------------------------

  function stepPhysics() {
    if (player.targetX !== null) {
      const diff = player.targetX - player.x;
      if (Math.abs(diff) <= 5) {
        player.x = player.targetX;
        player.vx = 0;
        player.targetX = null;
        if (player.pendingDoorId) {
          const targetDoor = REPO_DATA.doors.find((d) => d.id === player.pendingDoorId);
          player.pendingDoorId = null;
          if (targetDoor) {
            player.y = GROUND_Y - targetDoor.y;
            player.vy = 0;
            player.onGround = true;
            openDoorModal(targetDoor);
          }
        }
      } else {
        player.vx = Math.sign(diff) * 5.2;
        player.facing = Math.sign(diff);
      }
    } else if (!anyOverlayOpen()) {
      const speed = 4.2;
      if (keys.left && !keys.right) {
        player.vx = -speed;
        player.facing = -1;
      } else if (keys.right && !keys.left) {
        player.vx = speed;
        player.facing = 1;
      } else {
        player.vx *= 0.72;
        if (Math.abs(player.vx) < 0.2) player.vx = 0;
      }
    } else {
      player.vx = 0;
    }

    player.x = Math.max(32, Math.min(STAGE_W - 32, player.x + player.vx));

    // Vertical gravity & platform landing
    const prevY = player.y;
    player.vy += 0.55;
    player.y += player.vy;
    player.onGround = false;

    // Check elevated platforms when falling
    for (const d of REPO_DATA.doors) {
      if (d.platform) {
        const platY = GROUND_Y - d.platform.y;
        const withinX = player.x >= d.platform.x && player.x <= d.platform.x + d.platform.w;
        if (withinX && player.vy >= 0 && prevY <= platY + 6 && player.y >= platY) {
          player.y = platY;
          player.vy = 0;
          player.onGround = true;
        }
      }
    }

    // Ground floor
    if (player.y >= GROUND_Y) {
      player.y = GROUND_Y;
      player.vy = 0;
      player.onGround = true;
    }
  }

  function drawOverworld() {
    // Background retro grid
    ctx.fillStyle = "#0b0f1a";
    ctx.fillRect(0, 0, STAGE_W, STAGE_H);

    ctx.strokeStyle = "rgba(51, 64, 102, 0.25)";
    ctx.lineWidth = 1;
    for (let gx = 0; gx < STAGE_W; gx += 40) {
      ctx.beginPath();
      ctx.moveTo(gx, 0);
      ctx.lineTo(gx, GROUND_Y);
      ctx.stroke();
    }
    for (let gy = 40; gy < GROUND_Y; gy += 40) {
      ctx.beginPath();
      ctx.moveTo(0, gy);
      ctx.lineTo(STAGE_W, gy);
      ctx.stroke();
    }

    // Subtle header banner inside stage
    ctx.fillStyle = "rgba(166, 179, 214, 0.65)";
    ctx.font = "bold 12px monospace";
    ctx.textAlign = "left";
    ctx.fillText(REPO_DATA.meta.stage_left_label || "OVERWORLD HUB · tmdl-py-scripts", 18, 26);
    ctx.textAlign = "right";
    ctx.fillText(REPO_DATA.meta.stage_right_label || "EPISODE I: TUTORIAL + PBIP TOOLS", STAGE_W - 18, 26);

    // Ground floor
    ctx.fillStyle = "#1b243d";
    ctx.fillRect(0, GROUND_Y, STAGE_W, STAGE_H - GROUND_Y);
    ctx.fillStyle = "#3c4d7a";
    ctx.fillRect(0, GROUND_Y, STAGE_W, 4);

    // Subtle retro floor bricks
    ctx.strokeStyle = "rgba(11, 15, 26, 0.55)";
    for (let bx = 0; bx < STAGE_W; bx += 52) {
      ctx.strokeRect(bx, GROUND_Y + 4, 52, 26);
    }

    const nearDoor = findNearbyDoor();

    // Draw elevated mezzanine decks and grocery aisle shelves
    REPO_DATA.doors.forEach((d, idx) => {
      const floorY = GROUND_Y - d.y;
      if (d.platform) {
        ctx.fillStyle = "#253152";
        ctx.fillRect(d.platform.x, floorY, d.platform.w, 12);
        ctx.fillStyle = "#5ce1e6";
        ctx.fillRect(d.platform.x, floorY, d.platform.w, 3);
      }

      const dw = 74;
      const dh = 92;
      const dx = d.x - dw / 2;
      const dy = floorY - dh;
      const isNear = nearDoor && nearDoor.id === d.id;
      const explored = progress.doorsExplored.includes(d.id);

      // Shelf glow when nearby
      if (isNear) {
        ctx.fillStyle = d.status === "open" ? "rgba(92, 225, 230, 0.16)" : "rgba(247, 185, 85, 0.14)";
        ctx.fillRect(dx - 8, dy - 8, dw + 16, dh + 10);
      }

      // Shelf bay back panel
      ctx.fillStyle = d.status === "open" ? (explored ? "#152f27" : "#16243d") : "#211a2c";
      ctx.fillRect(dx, dy + 22, dw, dh - 22);

      // Vertical rack posts
      ctx.fillStyle = d.status === "open" ? (explored ? "#6ee7a8" : "#5ce1e6") : "#b5697a";
      ctx.fillRect(dx, dy + 22, 4, dh - 22);
      ctx.fillRect(dx + dw - 4, dy + 22, 4, dh - 22);

      // Overhead hanging Aisle Sign plaque
      ctx.fillStyle = d.status === "open" ? "#1e2e4f" : "#2c1e35";
      ctx.fillRect(dx - 3, dy, dw + 6, 22);
      ctx.lineWidth = isNear ? 2.5 : 1.5;
      ctx.strokeStyle = d.status === "open" ? (explored ? "#6ee7a8" : "#f7b955") : "#b5697a";
      if (d.status === "locked") ctx.setLineDash([4, 3]);
      ctx.strokeRect(dx - 3, dy, dw + 6, 22);
      ctx.setLineDash([]);

      // Aisle code on sign
      ctx.textAlign = "center";
      ctx.fillStyle = d.status === "open" ? "#f7b955" : "#ff9fb0";
      ctx.font = "bold 11px monospace";
      ctx.fillText(`AISLE ${d.number}`, d.x, dy + 15);

      // 3 horizontal shelf planks + stocked product boxes
      const shelfYs = [dy + 44, dy + 66, dy + 86];
      const boxColors = ["#5ce1e6", "#f7b955", "#6ee7a8", "#b692ff", "#ff7a90"];
      shelfYs.forEach((sy, sIdx) => {
        ctx.fillStyle = "#3c4d7a";
        ctx.fillRect(dx + 4, sy, dw - 8, 3);
        if (d.status === "open") {
          // Stocked mini product boxes on shelves 1–3
          for (let b = 0; b < 3; b++) {
            const bx = dx + 10 + b * 19;
            const bh = 10 + ((idx + b + sIdx) % 2) * 3;
            ctx.fillStyle = boxColors[(idx + b + sIdx) % boxColors.length];
            ctx.fillRect(bx, sy - bh, 14, bh);
            ctx.fillStyle = "rgba(11, 15, 26, 0.35)";
            ctx.fillRect(bx + 2, sy - bh + 2, 10, 3);
          }
        } else {
          // Dashed outline crates for Stocking Soon shelves
          ctx.strokeStyle = "rgba(255, 159, 176, 0.55)";
          ctx.lineWidth = 1;
          ctx.setLineDash([3, 2]);
          ctx.strokeRect(dx + 12, sy - 11, 18, 10);
          ctx.strokeRect(dx + 42, sy - 11, 18, 10);
          ctx.setLineDash([]);
        }
      });

      // Shelf short label & status tag positioned ABOVE the aisle sign for high contrast
      ctx.fillStyle = "#edf2ff";
      ctx.font = "bold 10px monospace";
      ctx.fillText(d.short_label, d.x, dy - 18);

      ctx.font = "bold 9px monospace";
      if (d.status === "open") {
        ctx.fillStyle = explored ? "#6ee7a8" : "#5ce1e6";
        ctx.fillText(explored ? "[CHECKED]" : "[STOCKED]", d.x, dy - 6);
      } else {
        ctx.fillStyle = "#f7b955";
        ctx.fillText("[SOON]", d.x, dy - 6);
      }

      // Floating prompt above nearby aisle shelf (clears the above-aisle labels)
      if (isNear) {
        const pillText = d.status === "open" ? "ENTER / CLICK TO BROWSE" : "ENTER / CLICK TO PEEK";
        ctx.font = "bold 11px monospace";
        const tw = ctx.measureText(pillText).width + 16;
        ctx.fillStyle = "#171d2f";
        ctx.fillRect(d.x - tw / 2, dy - 54, tw, 20);
        ctx.strokeStyle = "#f7b955";
        ctx.lineWidth = 1.5;
        ctx.strokeRect(d.x - tw / 2, dy - 54, tw, 20);
        ctx.fillStyle = "#f7b955";
        ctx.fillText(pillText, d.x, dy - 40);
      }
    });

    // Draw stick-figure shopper pushing a lo-fi '#' shopping cart (flips with facing)
    // Thin black outline around stick figure & cart ensures crisp contrast over bright aisles.
    const px = player.x;
    const py = player.y;
    const f = player.facing >= 0 ? 1 : -1;
    ctx.lineCap = "round";
    ctx.lineJoin = "round";

    const strokeOutlined = (drawPath, color, width, outlineExtra = 2.6) => {
      ctx.beginPath();
      drawPath();
      ctx.strokeStyle = "#000000";
      ctx.lineWidth = width + outlineExtra;
      ctx.stroke();
      ctx.beginPath();
      drawPath();
      ctx.strokeStyle = color;
      ctx.lineWidth = width;
      ctx.stroke();
    };

    // Head (dark interior fill + black border + white ring)
    ctx.fillStyle = "#0b0f1a";
    ctx.beginPath();
    ctx.arc(px, py - 40, 8, 0, Math.PI * 2);
    ctx.fill();
    strokeOutlined(() => {
      ctx.arc(px, py - 40, 8, 0, Math.PI * 2);
    }, "#ffffff", 3, 2.6);

    // Facing indicator dot (tiny eye)
    ctx.fillStyle = "#5ce1e6";
    ctx.beginPath();
    ctx.arc(px + f * 3, py - 41, 1.8, 0, Math.PI * 2);
    ctx.fill();

    // Torso, arms, and legs with thin black border
    strokeOutlined(() => {
      // Torso
      ctx.moveTo(px, py - 32);
      ctx.lineTo(px, py - 14);
      // Arms reaching forward to push the #-cart handle
      ctx.moveTo(px, py - 26);
      ctx.lineTo(px + f * 12, py - 25);
      ctx.moveTo(px, py - 22);
      ctx.lineTo(px + f * 12, py - 24);
      // Legs
      ctx.moveTo(px, py - 14);
      ctx.lineTo(px - 7, py);
      ctx.moveTo(px, py - 14);
      ctx.lineTo(px + 7, py);
    }, "#ffffff", 3, 2.6);

    // Lo-fi '#' Shopping Cart in front of the shopper (flips cleanly left/right)
    const handleX = px + f * 12;
    const cartNearX = px + f * 15;
    const cartFarX = px + f * 35;
    const cartLeft = Math.min(cartNearX, cartFarX);
    const cartW = Math.abs(cartFarX - cartNearX);
    const cartTop = py - 26;
    const cartBot = py - 8;

    // Push handle connecting stick figure's hands to cart frame
    strokeOutlined(() => {
      ctx.moveTo(handleX, py - 27);
      ctx.lineTo(cartNearX, py - 24);
      ctx.lineTo(cartNearX, cartBot);
      ctx.lineTo(cartFarX, cartBot);
    }, "#f7b955", 2.5, 2.2);

    // '#' grid basket (2 vertical bars + 2 horizontal bars forming a clear '#' symbol)
    strokeOutlined(() => {
      // Vertical strokes of '#'
      ctx.moveTo(cartLeft + cartW * 0.34, cartTop);
      ctx.lineTo(cartLeft + cartW * 0.28, cartBot);
      ctx.moveTo(cartLeft + cartW * 0.72, cartTop);
      ctx.lineTo(cartLeft + cartW * 0.66, cartBot);
      // Horizontal strokes of '#'
      ctx.moveTo(cartLeft + 1, cartTop + 5);
      ctx.lineTo(cartLeft + cartW - 1, cartTop + 5);
      ctx.moveTo(cartLeft, cartTop + 12);
      ctx.lineTo(cartLeft + cartW - 2, cartTop + 12);
    }, "#5ce1e6", 2.2, 2.2);

    // 2 little cart wheels on the floor with thin black border
    [cartLeft + 4, cartLeft + cartW - 4].forEach((wx) => {
      ctx.beginPath();
      ctx.arc(wx, py - 3.5, 3, 0, Math.PI * 2);
      ctx.fillStyle = "#f7b955";
      ctx.fill();
      ctx.strokeStyle = "#000000";
      ctx.lineWidth = 1.4;
      ctx.stroke();
    });
  }

  function loop() {
    stepPhysics();
    drawOverworld();
    window.requestAnimationFrame(loop);
  }

  // -------------------------------------------------------------------------
  // Event Wiring (Focus-Safe Keyboard + Mouse + Prompt Bar)
  // -------------------------------------------------------------------------

  canvas.addEventListener("click", (evt) => {
    const rect = canvas.getBoundingClientRect();
    const scaleX = STAGE_W / rect.width;
    const scaleY = STAGE_H / rect.height;
    const cx = (evt.clientX - rect.left) * scaleX;
    const cy = (evt.clientY - rect.top) * scaleY;

    // Check if click landed on any door
    for (const d of REPO_DATA.doors) {
      const floorY = GROUND_Y - d.y;
      const dx = d.x - 38;
      const dy = floorY - 96;
      if (cx >= dx && cx <= dx + 76 && cy >= dy && cy <= floorY + 8) {
        navigateToDoor(d.id, true);
        return;
      }
    }
    // Otherwise walk stick figure to clicked X
    player.targetX = Math.max(32, Math.min(STAGE_W - 32, cx));
    player.pendingDoorId = null;
  });

  window.addEventListener("keydown", (evt) => {
    const typingInInput =
      document.activeElement === cmdInput ||
      (document.activeElement && ["INPUT", "TEXTAREA"].includes(document.activeElement.tagName));

    if (typingInInput) {
      if (evt.key === "Escape") {
        cmdInput.blur();
        closeAllOverlays();
      } else if (evt.key === "ArrowUp") {
        if (cmdHistory.length) {
          evt.preventDefault();
          cmdHistoryIdx = Math.min(cmdHistory.length - 1, cmdHistoryIdx + 1);
          cmdInput.value = cmdHistory[cmdHistoryIdx];
        }
      } else if (evt.key === "ArrowDown") {
        if (cmdHistory.length) {
          evt.preventDefault();
          cmdHistoryIdx = Math.max(-1, cmdHistoryIdx - 1);
          cmdInput.value = cmdHistoryIdx >= 0 ? cmdHistory[cmdHistoryIdx] : "";
        }
      }
      return;
    }

    // Focus command bar with /
    if (evt.key === "/") {
      evt.preventDefault();
      cmdInput.focus();
      return;
    }

    // Splash dismissal via Enter/Space
    if (overlays.splash.classList.contains("active")) {
      if (evt.key === "Enter" || evt.key === " " || evt.key === "Escape") {
        evt.preventDefault();
        closeAllOverlays();
      }
      return;
    }

    if (evt.key === "Escape") {
      if (anyOverlayOpen()) {
        evt.preventDefault();
        closeAllOverlays();
      }
      return;
    }

    if (evt.key === "m" || evt.key === "M") {
      evt.preventDefault();
      if (overlays.map.classList.contains("active")) closeAllOverlays();
      else openMindMap();
      return;
    }
    if (evt.key === "k" || evt.key === "K" || evt.key === "b" || evt.key === "B") {
      evt.preventDefault();
      if (overlays.skills.classList.contains("active")) closeAllOverlays();
      else openSkillBook();
      return;
    }
    if (evt.key === "?") {
      evt.preventDefault();
      openOverlay("splash");
      return;
    }

    if (anyOverlayOpen()) return;

    // Quick number keys warp to doors present in this mode
    if (/^[0-9]$/.test(evt.key) && REPO_DATA.doors.some((d) => String(d.number) === evt.key)) {
      evt.preventDefault();
      navigateToDoor(`door-${evt.key}`, true);
      return;
    }

    if (evt.key === "ArrowLeft" || evt.key === "a" || evt.key === "A") {
      player.targetX = null;
      keys.left = true;
    } else if (evt.key === "ArrowRight" || evt.key === "d" || evt.key === "D") {
      player.targetX = null;
      keys.right = true;
    } else if (evt.key === " " || evt.key === "ArrowUp" || evt.key === "w" || evt.key === "W") {
      evt.preventDefault();
      if (player.onGround) {
        player.vy = -10.5;
        player.onGround = false;
      }
    } else if (evt.key === "Enter" || evt.key === "e" || evt.key === "E") {
      const near = findNearbyDoor();
      if (near) {
        evt.preventDefault();
        openDoorModal(near);
      }
    }
  });

  window.addEventListener("keyup", (evt) => {
    if (evt.key === "ArrowLeft" || evt.key === "a" || evt.key === "A") keys.left = false;
    if (evt.key === "ArrowRight" || evt.key === "d" || evt.key === "D") keys.right = false;
  });

  // Buttons & Prompt Form
  document.getElementById("btn-start").addEventListener("click", () => {
    closeAllOverlays();
    setStatus(
      MODE === "product-loop"
        ? `<strong>Welcome to the Product Loop Overworld!</strong> Walk to any door or click Products anytime.`
        : `<strong>Welcome to the Overworld!</strong> Try Door 0 (Tutorial) or Door 1 (PBIP Tools).`,
      false
    );
  });
  document.getElementById("btn-jump-products").addEventListener("click", openProductsShowcase);
  document.getElementById("btn-hud-products").addEventListener("click", openProductsShowcase);
  document.getElementById("btn-map").addEventListener("click", () => {
    if (overlays.map.classList.contains("active")) closeAllOverlays();
    else openMindMap();
  });
  document.getElementById("btn-skills").addEventListener("click", () => {
    if (overlays.skills.classList.contains("active")) closeAllOverlays();
    else openSkillBook();
  });
  document.getElementById("btn-help").addEventListener("click", () => openOverlay("splash"));

  document.querySelectorAll("[data-close]").forEach((btn) => {
    btn.addEventListener("click", closeAllOverlays);
  });
  Object.values(overlays).forEach((ov) => {
    ov.addEventListener("click", (evt) => {
      if (evt.target === ov) closeAllOverlays();
    });
  });

  document.getElementById("pad-left").addEventListener("click", () => runCommand("walk left"));
  document.getElementById("pad-right").addEventListener("click", () => runCommand("walk right"));
  document.getElementById("pad-jump").addEventListener("click", () => runCommand("jump"));
  document.getElementById("pad-open").addEventListener("click", () => runCommand("open"));

  cmdForm.addEventListener("submit", (evt) => {
    evt.preventDefault();
    const val = cmdInput.value;
    cmdInput.value = "";
    runCommand(val);
  });

  document.querySelectorAll(".chip[data-cmd]").forEach((chip) => {
    chip.addEventListener("click", () => runCommand(chip.getAttribute("data-cmd")));
  });

  // Save Export / Import / Reset
  document.getElementById("btn-export-save").addEventListener("click", () => {
    const saveFilename = REPO_DATA.meta.save_filename || "pbip-overworld-save.json";
    const blob = new Blob([JSON.stringify(progress, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = saveFilename;
    a.click();
    URL.revokeObjectURL(url);
    setStatus(`<strong>Exported save file</strong> (${esc(saveFilename)}).`, false);
  });
  document.getElementById("btn-import-save").addEventListener("click", () => {
    document.getElementById("import-file").click();
  });
  document.getElementById("import-file").addEventListener("change", (evt) => {
    const file = evt.target.files && evt.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const data = JSON.parse(String(reader.result || "{}"));
        progress = {
          doorsExplored: Array.isArray(data.doorsExplored) ? data.doorsExplored : [],
          toolsVisited: Array.isArray(data.toolsVisited) ? data.toolsVisited : [],
          skillsUnlocked: Array.isArray(data.skillsUnlocked) ? data.skillsUnlocked : [],
        };
        saveProgress(progress);
        updateHUD();
        openSkillBook();
        setStatus(`<strong>Imported save progress cleanly!</strong>`, true);
      } catch (_err) {
        setStatus(`Could not read that save JSON file.`, false);
      }
    };
    reader.readAsText(file);
  });
  document.getElementById("btn-reset-save").addEventListener("click", resetAllProgress);

  updateHUD();
  loop();
})();
</script>
</body>
</html>
"""


def render_html(snapshot: Dict[str, Any]) -> str:
    payload = json.dumps(snapshot, indent=2, ensure_ascii=False)
    # Prevent accidental </script> termination in embedded JSON
    payload = payload.replace("</", "<\\/")
    page_title = html.escape(str(snapshot.get("meta", {}).get("title", "Overworld")), quote=True)
    return (
        HTML_TEMPLATE.replace("__PAGE_TITLE__", page_title)
        .replace("__SNAPSHOT_JSON__", payload)
    )


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build the self-contained offline Overworld HTML prototype."
    )
    parser.add_argument(
        "--mode",
        choices=("pbip", "product-loop"),
        default="pbip",
        help="Overworld catalog mode: 'pbip' (default repo-local) or 'product-loop' (public spinout §3A).",
    )
    parser.add_argument(
        "--repo-root",
        type=pathlib.Path,
        default=REPO_ROOT,
        help=f"Repository root to scan when building the Overworld (default: {REPO_ROOT})",
    )
    parser.add_argument(
        "--output",
        type=pathlib.Path,
        default=DEFAULT_OUTPUT,
        help=f"Output HTML path (default: {DEFAULT_OUTPUT})",
    )
    parser.add_argument(
        "--open",
        action="store_true",
        help="Open the generated HTML file in the default browser after building.",
    )
    args = parser.parse_args(argv)

    repo_root = args.repo_root.resolve()
    output_path = args.output.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    snapshot = build_snapshot(repo_root, output_path.parent, mode=args.mode)
    html_out = render_html(snapshot)
    output_path.write_text(html_out, encoding="utf-8")

    print(f"Built Overworld ({args.mode}) -> {output_path}")
    print(
        f"  Doors: {snapshot['meta']['open_doors_count']} open / "
        f"{snapshot['meta']['total_doors_count']} total | "
        f"PBIP Tools: {len(snapshot['pbip_tools']['tools'])} | "
        f"Skills cataloged: {len(snapshot['skills'])}"
    )

    if args.open:
        webbrowser.open(output_path.as_uri())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
