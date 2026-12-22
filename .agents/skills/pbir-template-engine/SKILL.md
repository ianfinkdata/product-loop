---
name: pbir-template-engine
description: >-
  Extract, variablize, re-hydrate, and mix-and-match slot Power BI PBIR report
  templates across different datasets using
  products/pbip-workbench/feat/pbir-template-engine/delivery/pbir_template_engine.py and
  products/pbip-workbench/feat/pbir-template-engine/delivery/generate_pbip_gallery.py.
license: MIT
---

# PBIR Template Engine Skill

Use this skill to browse PBIP reports as lo-fi wireframe thumbnails, extract dataset-agnostic PBIR report templates (`{{TABLE:...}}`, `{{COL_TABLE:...}}`, `{{COL_PROP:...}}`, `{{MEA_TABLE:...}}`, `{{MEA_PROP:...}}`), re-hydrate those templates onto a new dataset via `bindings.json`, or slot individual visuals from one report into another.

## 1. Browse the Lo-Fi Template Gallery
Generate or refresh the 3-up carousel splash page (`products/pbip-workbench/feat/pbir-template-engine/delivery/pbip_template_gallery.html`):

```bash
python3 products/pbip-workbench/feat/pbir-template-engine/delivery/generate_pbip_gallery.py --open
```

- Groups legacy reports under the **Legacy Reports** filter pill and flags their baseline state with `_before`.
- Displays detected **T**able / **C**olumn / **M**easure slot counts per page.

## 2. Extract (Variablize) a Report Template
Extract any `*.Report` directory into a reusable template folder + `bindings.json` manifest (never mutates checked-in fixtures in `products/pbip-workbench/shared/PBIP_Files/`):

```bash
python3 products/pbip-workbench/feat/pbir-template-engine/delivery/pbir_template_engine.py extract \
  --report products/pbip-workbench/shared/PBIP_Files/crossfilter_demo/crossfilter_sales.Report \
  --out /tmp/templates/crossfilter_sales_tpl \
  --overwrite
```

This creates:
- `report_template/` — full PBIR structure with all table, column, measure, and `queryRef` bindings parameterized.
- `bindings.json` — editable mapping (`tables`, `columns`, `measures`) plus a `visual_catalog` listing every visual's ID, type, title, and coordinates.

## 3. Re-Hydrate onto a New Dataset
Edit `bindings.json` (or save a copy like `new_dataset_bindings.json`) to point `tables`, `columns`, and `measures` to the target dataset:
- Renaming a table under `"tables"` automatically cascades to all its columns and measures unless overridden on an individual column/measure entry.
- Moving a specific column or measure to a different table only requires setting its `"table"` field in `"columns"` or `"measures"`.

```bash
python3 products/pbip-workbench/feat/pbir-template-engine/delivery/pbir_template_engine.py hydrate \
  --template /tmp/templates/crossfilter_sales_tpl \
  --bindings /tmp/templates/new_dataset_bindings.json \
  --out /tmp/out/new_dataset.Report \
  --overwrite
```

## 4. Slot Any Visual into Another Report
Take any single visual from any extracted template (`visual_id` from `bindings.json` -> `visual_catalog`), bind it to the target dataset, regenerate its 20-char PBIR visual ID, and insert it into a destination page:

```bash
python3 products/pbip-workbench/feat/pbir-template-engine/delivery/pbir_template_engine.py slot \
  --template /tmp/templates/crossfilter_sales_tpl \
  --visual-id 4c5ce3e157204ce8d364 \
  --target-report /tmp/out/new_dataset.Report \
  --target-page "Revenue by Date" \
  --bindings /tmp/templates/new_dataset_bindings.json \
  --x 40 --y 40 --width 600 --height 360
```

## Guardrails
- Never overwrite checked-in `.Report` fixtures in `products/pbip-workbench/shared/PBIP_Files/` unless explicitly asked. Direct experimental templates and hydrated outputs to `/tmp/` or a dedicated output directory.
- After hydrating or slotting, re-run `products/pbip-workbench/feat/pbir-template-engine/delivery/generate_pbip_gallery.py --root <out_dir>` to visually QA the wireframe layout.
