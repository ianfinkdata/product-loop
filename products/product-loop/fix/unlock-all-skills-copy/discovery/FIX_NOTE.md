# Fix #1 — Rename "Unlock All Door 1 Skills" → "Unlock All Skills"

- **Issue:** https://github.com/ianfinkdata/product-loop/issues/1
- **Lane:** `products/product-loop/fix/unlock-all-skills-copy/`
- **Canonical Code Updated:** `products/product-loop/feat/overworld-market/delivery/generate_repo_overworld.py`

## Problem
In the **Aisle 1: PBIP Workbench Shelf** modal (`index.html`), `#btn-inspect-all` still displayed `Unlock All Door 1 Skills` (leftover copy from before the grocery/aisle reskin), alongside `Door 1` toast messages in the same handler and command bar.

## Fix Applied
- Updated `#btn-inspect-all` label from `Unlock All Door 1 Skills` → `Unlock All Skills`.
- Updated the related Aisle 1 tool-inspection status toasts (`All Door 1 Tools Inspected!` → `All Aisle 1 Tools Inspected!`, `inside Door 1` → `inside Aisle 1`).
- Preserved `"door 1"` inside command `aliases` so existing typed commands and unit tests remain backward-compatible.
- Regenerated root `index.html` and added regression assertions in `test_generate_repo_overworld.py`.

## Red → Yellow → Blue Audit
| Lane | Status | Notes |
|---|---|---|
| **Red (Security & Hardening)** | PASS | Text-only UI update; zero external dependencies, all dynamic text remains HTML-escaped via `esc()`. |
| **Yellow (Product & Simplicity)** | PASS | Removes confusing pre-reskin jargon without breaking backward-compatible `door 1` command aliases. |
| **Blue (Learn & Improve)** | NOTE | Consider adding a single UI copy linter test in future releases to flag leftover pre-reskin terminology automatically. |
