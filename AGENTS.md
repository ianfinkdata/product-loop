# Contributor & Agent Guidelines (`product-loop`)

These guidelines apply across the repository for all human contributors and AI coding agents.

## Core Philosophy, Structure & Review Lanes
This repository houses the **AI-Augmented Product Development & Management Loop** (`Discover → Prototype → Gate → Learn`) alongside showcase products built with that loop.

- **Product / Work-Item Folder Structure:** Every product lives under `products/<product>/` with three work-item lanes—`feat/` (net-new capabilities & living codebases), `enhance/` (upgrades/redesigns to existing features), and `fix/` (bug/polish fixes)—plus optional `shared/` fixtures. Each item subfolder contains `discovery/` (PRDs, BRDs, specs, research, lo-fi EDAs) and `delivery/` (shipped code, HTML tools, templates, tests, or verification notes). Living source code & tests stay in `feat/<feature>/delivery/` so `enhance/` and `fix/` changes edit the canonical code in place rather than duplicating scripts.
- **Red → Yellow → Blue Order:** Always evaluate in strict **Red → Yellow → Blue** order per [`docs/red-yellow-blue-review-standard.md`](docs/red-yellow-blue-review-standard.md):
  - **Red Team (Security & Defensive Hardening — Blocking):** Zero confirmed leaks, critical risks remediated, least-privilege workflow `permissions:`, `?mode=ro` read-only SQLite defaults, and fixture overwrite guards.
  - **Yellow Team (Product Mindset & Simplicity — Gate):** Real problem fit, reusability, Keep vs. Cut clarity, and rapid discovery over premature polish. Lo-fi prototypes may skip Hi-Fi and promote straight to Production / GitHub Pages when immediate value justifies it.
  - **Blue Team (Learn & Improve — Non-Blocking):** Captures *"not critical now, could be optimized in a future release"* ideas as part of the **Learn** stage (often sparking a new **Discover** cycle) without stalling v1.
- **Fixture Safety:** Treat checked-in `.pbip`, `.Report`, `.SemanticModel`, `.db`, and template JSON files under `products/*/shared/` as reference fixtures. Never overwrite or delete them unless explicitly instructed.
- **First-Party & Offline Portability:** Prefer Python 3.9+ standard library and zero-CDN offline HTML/JS tools. Always use `pathlib.Path` and UTF-8.
- **Sanitization:** Never commit private paths (`C:/Users/...`, `C:/github/...`, `/home/...`), credentials, `.env` files, or SQLite `-wal`/`-shm` runtime artifacts.
- **Concise Issue Tracking:** Keep GitHub issue comments clear and concise (under 6 sentences where possible).
