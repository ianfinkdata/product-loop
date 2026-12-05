# Enhance #2 — Redesign Repository Mind-Map as a Store Floor Plan

- **Issue:** https://github.com/ianfinkdata/product-loop/issues/2
- **Lane:** `products/product-loop/enhance/store-floor-plan-mindmap/`
- **Canonical Code Updated:** `products/product-loop/feat/overworld-market/delivery/generate_repo_overworld.py`

## Problem
The Repository Mind-Map (`M`) rendered the 5 aisles in a generic wrapping CSS grid (`4 + 1`), leaving Aisle 4 as an orphan card on row 2 and missing the spatial feel of the Product Market Overworld.

## Enhancement Delivered
- **3-Zone Store Floor Plan (`.mm-floorplan`):**
  - **Zone 1 — Store Entrance & Directory (Front):** Full-width card for **Aisle 0: The Product Loop (Store Directory)**.
  - **Zone 2 — Main Shopping Floor:** 3-column parallel shelving aisle grid (`.mm-aisles-row`) for **Aisle 1 (PBIP Workbench)**, **Aisle 2 (Itsy-Bitsy Bites)**, and **Aisle 3 (UT2004 Mod2004 Partner Aisle)**.
  - **Zone 3 — Back Wall Specialty Counter:** Full-width card for **Aisle 4: Agent Skills**, eliminating the orphan row-2 card.
- **Wayfinding & Corridors:** Added `.mm-corridor` horizontal walkways connecting entrance, main aisles, and back counter.
- **Live "You Are Here" (`#`-cart) Indicator:** Added `findClosestAisle()` synced to `player.x`, highlighting the nearest aisle with `.mm-node.here` and a `# You Are Here` badge (`.mm-here-pill`).
- **Navigation & Responsiveness:** Clicking any zone closes the overlay and calls `navigateToDoor(d.id, true)`. Narrow/mobile viewports (`@media (max-width: 720px)`) stack `.mm-aisles-row` cleanly into a single column.

## Red → Yellow → Blue Audit
| Lane | Status | Notes |
|---|---|---|
| **Red (Security & Hardening)** | PASS | Zero external CDNs; all dynamic labels/taglines escaped with `esc()`. |
| **Yellow (Product & Simplicity)** | PASS | Eliminates the orphan card, reinforces the market mental model, and keeps every zone one-click navigable. Promoted directly to `index.html` / GitHub Pages. |
| **Blue (Learn & Improve)** | NOTE | Future iteration could add mini ASCII/SVG shopping-cart path animation along the corridor when jumping between aisles. |
