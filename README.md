# Product Loop — AI-Augmented Product Development & Management

An interactive, spec-governed workflow for taking ideas from problem discovery to verified, shippable products using composable agent skills, Red → Yellow → Blue review lanes, and closed-loop learning.

> **Interactive Entry Point:** Open [`index.html`](index.html) (or the GitHub Pages site) to explore the **Product Market Overworld** — roll the `#`-cart through Aisles 0–4 or hit **Jump Straight to Products**.

---

## Repository Folder Convention

Each product lives in its own folder under `products/`. Each released feature is a subfolder containing a **`discovery/`** lane (PRDs, BRDs, specs, research, lo-fi EDAs) and a **`delivery/`** lane (shipped code, offline HTML tools, templates, tests):

```text
products/
└── <product>/
    ├── shared/                  # Optional shared product fixtures (PBIP / SQLite)
    └── <feature>/
        ├── discovery/           # Problem framing, PRDs/BRDs, specs, research
        └── delivery/            # Shipped artifacts, scripts, HTML tools, tests
```

---

## The 4-Stage Product Development Loop

1. **Discover (`prd-brd-requirements`)** — Frame user value, scope boundaries, Definition of Done, and the Red / Yellow / Blue audit table in a lean PRD/BRD inside `<feature>/discovery/`.
2. **Prototype (`product-prototype-loop`)** — Build the cheapest useful working artifact in `<feature>/delivery/` via iterative subagent loops and score real observations.
3. **Gate (`red-yellow-blue-audit`)** — Clear both blocking gates before promoting:
   - **Red Team (Security & Hardening — Blocking):** Zero active leaks, vulnerabilities remediated, least-privilege & read-only defaults verified.
   - **Yellow Team (Product & Simplicity — Gate):** Real problem fit, reusability, Keep vs. Cut calls, and non-linear promotion path (Lo-Fi can skip straight to Production/Pages).
4. **Learn (`Blue Team` + `REFLECT`)** — Capture non-blocking **Blue Team (Learn & Improve)** optimization ideas and reusable lessons (`RECALL → PLAN → ACT → VERIFY → REFLECT`) that often spark the next **Discover** cycle.

---

## Showcase Products

| Showcase | Location / Link | What It Demonstrates |
|---|---|---|
| **0. Product Loop Overworld** | [`products/product-loop/overworld-market/`](products/product-loop/overworld-market/) | Interactive 8-bit Product Market shell (`index.html`) + generator and unit tests. |
| **1. PBIP Workbench** | [`products/pbip-workbench/`](products/pbip-workbench/) | 3 feature folders (`layout-and-theme-tools`, `pbir-template-engine`, `lineage-and-sql-explorer`), shared PBIP/SQLite fixtures, and 7 PBIP/SQLite agent skills. |
| **2. Itsy-Bitsy Bites** | [`products/itsy-bitsy-bites/v1-spider-sim/`](products/itsy-bitsy-bites/v1-spider-sim/) | Offline single-file HTML/JS game MVP with a 94-assertion headless test suite (`delivery/`) and Phase 0–4 PRD/SPEC artifacts (`discovery/`). |
| **3. UT2004 Mod2004** | [github.com/ianfinkdata/unreal](https://github.com/ianfinkdata/unreal) | External case study proving the 5-stage `RECALL → PLAN → ACT → VERIFY → REFLECT` self-improvement loop with an automated build/test oracle. |

---

## Quick Start (Regenerate From Repo Root)

```bash
# Regenerate the GitHub Pages / offline Overworld shell at repo root
python3 products/product-loop/overworld-market/delivery/generate_repo_overworld.py \
  --mode product-loop --repo-root . --output index.html

# Regenerate the active-only PBIP Template Gallery
python3 products/pbip-workbench/pbir-template-engine/delivery/generate_pbip_gallery.py \
  --root products/pbip-workbench/shared/PBIP_Files \
  --output products/pbip-workbench/pbir-template-engine/delivery/pbip_template_gallery.html \
  --exclude-legacy
```

## Review Standard

See [`docs/red-yellow-blue-review-standard.md`](docs/red-yellow-blue-review-standard.md) and [`.agents/skills/red-yellow-blue-audit/SKILL.md`](.agents/skills/red-yellow-blue-audit/SKILL.md).
