# Product Loop — AI-Augmented Product Development & Management

An interactive, spec-governed workflow for taking ideas from problem discovery to verified, shippable products using composable agent skills, Red → Yellow → Blue review lanes, and closed-loop learning.

> **Interactive Entry Point:** Open [`index.html`](index.html) (or the GitHub Pages site) to explore the **Product Market Overworld** — roll the `#`-cart through Aisles 0–5 or hit **Jump Straight to Products**.

---

## Repository Folder Convention

Each product lives in its own folder under `products/`, organized into **`feat/`** (net-new features & living codebases), **`enhance/`** (upgrades/redesigns), and **`fix/`** (bug/polish fixes). Each work-item subfolder uses a **`discovery/`** lane (PRDs, BRDs, specs, research, lo-fi EDAs) and a **`delivery/`** lane (shipped code, offline HTML tools, templates, tests, or verification notes):

```text
products/
└── <product>/
    ├── shared/                  # Optional shared product fixtures (PBIP / SQLite)
    ├── feat/<feature>/          # Living feature codebase (discovery/ + delivery/)
    ├── enhance/<slug>/          # Scoped enhancement specs & verification notes
    └── fix/<slug>/              # Scoped bug-fix notes & verification logs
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

## Studio Products

| Product | Location / Link | What It Demonstrates |
|---|---|---|
| **0. Product Loop Overworld** | [`products/product-loop/feat/overworld-market/`](products/product-loop/feat/overworld-market/) | Interactive 8-bit Product Market shell (`index.html`, Aisles 0–5) + generator and unit tests (`5/5`). |
| **1. PBIP Workbench** | [`products/pbip-workbench/`](products/pbip-workbench/) | 3 living toolsets (`layout-and-theme-tools`, `pbir-template-engine`, `lineage-and-sql-explorer`), shared PBIP/SQLite fixtures, and 7 BI/SQL agent skills. |
| **2. Itsy-Bitsy Bites** | [`products/itsy-bitsy-bites/feat/v1-spider-sim/`](products/itsy-bitsy-bites/feat/v1-spider-sim/) | Offline single-file HTML/JS game MVP with a 105-assertion headless test suite (`delivery/`) and Phase 0–4 PRD/SPEC artifacts (`discovery/`). |
| **3. Rocks @ Trains** | [`products/rocks-at-trains/feat/v1-holiday-arcade/`](products/rocks-at-trains/feat/v1-holiday-arcade/) | Offline holiday arcade gallery shooter MVP (`19/19` dual-runtime tests incl. `TG-6` static security checks), wired as Aisle 3 in `index.html`. |
| **4. Hardware Loop (`hw-loop`)** | [`products/hw-loop/`](products/hw-loop/) | Pure-Python stdlib Linux Wayland `controller-hub` (`9/9`) and `device-registry` (`6/6`) with anonymized example schemas. |
| **5. Local Model Overwatch** | [`products/local-model-overwatch/feat/v1-overwatch-starter/`](products/local-model-overwatch/feat/v1-overwatch-starter/) | Containment `agents.md` spec, Ollama setup guides, and Lean PRD/BRD for constrained local model benchmarking. |
| **6. GNOME Keybind Manager** | [`products/gnome-keybind-manager/feat/repo-terminal-shortcuts/`](products/gnome-keybind-manager/feat/repo-terminal-shortcuts/) | Link-only external showcase following the Anti-Creep Rule (living scripts stay in `ubuntu2604`). |
| **External: UT2004 Mod2004** | [github.com/ianfinkdata/unreal](https://github.com/ianfinkdata/unreal) | External case study proving the 5-stage `RECALL → PLAN → ACT → VERIFY → REFLECT` self-improvement loop with an automated build/test oracle. |

---

## Quick Start (Regenerate From Repo Root)

```bash
# Regenerate the GitHub Pages / offline Overworld shell at repo root
python3 products/product-loop/feat/overworld-market/delivery/generate_repo_overworld.py \
  --mode product-loop --repo-root . --output index.html

# Regenerate the active-only PBIP Template Gallery
python3 products/pbip-workbench/feat/pbir-template-engine/delivery/generate_pbip_gallery.py \
  --root products/pbip-workbench/shared/PBIP_Files \
  --output products/pbip-workbench/feat/pbir-template-engine/delivery/pbip_template_gallery.html \
  --exclude-legacy
```

## Review Standard & Repo Lifecycle

- **Audit Gates:** [`docs/red-yellow-blue-review-standard.md`](docs/red-yellow-blue-review-standard.md) and [`.agents/skills/red-yellow-blue-audit/SKILL.md`](.agents/skills/red-yellow-blue-audit/SKILL.md).
- **Portfolio Lifecycle (Coalesce → Graduate → Retire):** [`docs/repo-lifecycle.md`](docs/repo-lifecycle.md).
