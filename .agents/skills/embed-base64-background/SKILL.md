---
name: embed-base64-background
description: >-
  Converts a background image to a base64 data URI, saves a matching <name>.base64.txt file,
  and embeds the image into Power BI theme JSONs (e.g. ClusteredContrastTheme.json) or PBIR
  layout templates (e.g. PBIR_template.json). Use when the user asks to embed a background
  image, convert an image to base64 for a theme or template, or export base64 text.
license: MIT
---

# Embed Base64 Background

Encodes a background image (PNG, JPG, SVG, WebP, GIF) as a `data:<mime>;base64,...` URI, writes a matching `<image_stem>.base64.txt` file alongside the image, and embeds the image into one or more target `.json` files:

- **Power BI Theme JSON** (e.g. `ClusteredContrastTheme.json`): Writes `visualStyles.page."*".background[0].image` (`name`, `scaling`, `url`) and `transparency`.
- **PBIR Layout Template JSON** (e.g. `PBIR_template.json`, detected by top-level `"canvas"`): Writes `canvas.backgroundImage` (`name`, `scaling`, `url`).

## Usage

```bash
python3 .agents/skills/embed-base64-background/scripts/embed_background.py \
  --image products/pbip-workbench/feat/layout-and-theme-tools/delivery/themes/assets/Template_background_horiz.png \
  --json products/pbip-workbench/feat/layout-and-theme-tools/delivery/themes/ClusteredContrastTheme.json \
  products/pbip-workbench/feat/layout-and-theme-tools/delivery/templates/PBIR_template.json
```

### Options

- `-i, --image` (required): Path to the source image file.
- `-j, --json`: One or more target `.json` theme or layout template files.
- `--scaling`: Image scaling mode (`Fit`, `Fill`, `Normal`; default `Fit`).
- `--transparency`: Background transparency `0–100` for Power BI theme JSONs (default `0`).
- `--text-out`: Custom output path for the base64 text file (defaults to `<image_dir>/<image_stem>.base64.txt`).
- `--no-text`: Skip writing the standalone `.base64.txt` file.
- `--dry-run`: Preview actions without modifying any files.
