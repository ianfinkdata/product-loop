---
name: pbir-mockup-generator
description: >-
  Generates interactive, browser-viewable HTML mockups from Power BI PBIR report definition files (*.Report).
  Use this skill whenever the user or agent needs to visually inspect, QA, or preview Power BI report pages,
  visual layouts, coordinates, and formatting without requiring Power BI Desktop.
license: MIT
---

# PBIR Visual Mockup Generator

This skill generates standalone, interactive HTML mockups directly from Power BI Developer Mode (`.pbip` / PBIR) report folders (`*.Report/definition/pages/*`). It allows developers and coding agents to preview report pages, verify visual layout changes, inspect coordinates and measures, and QA formatting changes in any web browser without opening Power BI Desktop.

## Workflow & Procedures

### 1. Generating a Mockup

Run the bundled generation script:

```bash
python3 .agents/skills/pbir-mockup-generator/scripts/generate_mockup.py [OPTIONS]
```

#### CLI Options
* `--report-dir`, `-r`: Path to a `.pbip` file, parent project directory, or `.Report` directory (e.g. `products/pbip-workbench/shared/PBIP_Files/crossfilter_demo/crossfilter_sales.pbip` or `products/pbip-workbench/shared/PBIP_Files/visual_template/visual_template.Report`). If omitted, the script auto-discovers reports in the project tree.
* `--output`, `-o`: Custom output path for the HTML mockup file (defaults to `<report_name>_mockup.html`).
* `--title`, `-t`: Custom header title for the mockup viewer.

### 2. Examples

#### Auto-detect and generate for default report:
```bash
python3 .agents/skills/pbir-mockup-generator/scripts/generate_mockup.py
```

#### Specify a `.pbip` or `.Report` path and output file:
```bash
python3 .agents/skills/pbir-mockup-generator/scripts/generate_mockup.py \
  --report-dir products/pbip-workbench/shared/PBIP_Files/crossfilter_demo/crossfilter_sales.pbip \
  --output products/pbip-workbench/feat/layout-and-theme-tools/delivery/visual_template_mockup.html \
  --title "Crossfilter Sales Demo"
```

### 3. Mockup Viewer Features

The generated HTML file is fully self-contained (zero external network dependencies) and dynamically parameterized from the PBIR and TMDL files (no hardcoded visual data or colors):
1. **Dynamic Semantic Model & Theme Resolution**:
   - Follows `definition.pbir` to the paired `*.SemanticModel` and parses `relationships.tmdl`, `expressions.tmdl` (linked SQLite `.db` files), and `tables/*.tmdl` (embedded Base64 Deflate M tables, `DATATABLE`s, M `Date.StartOf*` / `Table.TransformColumns` steps, `GroupingDesignState` bin groups, `INFO.VIEW` metadata, and DAX measures).
   - Merges `BaseThemes/*.json` and `RegisteredResources/*.json` (`customTheme`) and resolves `ThemeDataColor(ColorId, Percent)` tint/shade expressions as well as explicit hex literals.
2. **Accurate Coordinate Canvas & Nested Visual Groups**: Resolves `parentGroupName` hierarchies across nested `visualGroup` containers so child visuals render at their true absolute canvas coordinates (`x`, `y`, `width`, `height`, `z-index`), while displaying non-blocking dashed outlines for visual groups.
3. **Page Navigation Tabs & Responsive View Modes**: Switch between report pages defined in `pages.json` and toggle between Split (2/3 Desktop + 1/3 Mobile), Desktop (16:9), and Mobile Only views.
4. **Synchronized Mobile Layouts & Auto-Synthesis**:
   - **Authored `mobile.json` Parity**: For pages where `mobile.json` visual container states are authored (e.g. `visual_template`), positions and visual container objects are faithfully respected.
   - **Auto-Synthesized Mobile Layout**: For pages lacking explicit `mobile.json` files (e.g. `crossfilter_demo`), the engine automatically synthesizes an optimized single-column phone layout (323px phone canvas width) ordered by semantic visual hierarchy (slicers $\rightarrow$ KPIs $\rightarrow$ gauges $\rightarrow$ donut charts $\rightarrow$ bar/column/combo charts $\rightarrow$ tables/matrices).
   - **Interactive Synchronization**: Desktop (16:9) and Mobile (323px) views stay in 100% interactive lockstep under slicer selection and cross-filtering.
   - **Mobile Layout Export**: Export individual `mobile.json` container states directly from the visual inspector or export the full page's `mobile.json` bundle via the "Export Layout" modal to save directly to report folders.
5. **Visual Rendering & Page Cross-Filtering**:
   - **Textboxes**: Formatted paragraphs, font styling, bold/underline text runs.
   - **Cards (`cardVisual`)**: Horizontal or vertical (`orientation: 1D`) multi-measure KPI stacks and category-split multi-card tiles with conditional `cardCalloutArea` background fill colors.
   - **Gauges (`gauge`)**: SVG semi-circular arc gauges with Value (`Y`), Target line (`TargetValue`), and Maximum (`MaxValue`) markers formatted using visual `labelDisplayUnits` and `labelPrecision`.
   - **Clustered Bar & Column Charts (`clusteredBarChart`, `clusteredColumnChart`)**: Horizontal and vertical series bars with `dataPoint` category/series colors, `sortByColumn` / `sortDefinition` ordering, data labels, and click-to-cross-filter interactivity.
   - **Matrices (`pivotTable`) & Tables (`tableEx`)**: Multi-column tables and 2D pivot matrices with conditional cell background rules (e.g., `values.backColor` measure rules).
   - **Slicers (`slicer`, `advancedSlicerVisual`)**: Interactive pills that respect page-level `visualInteractions` (`NoFilter` isolation) and dynamically update connected visuals when clicked.
4. **Visual Inspector**: Clicking any visual opens a sidebar displaying:
   - Visual ID, Type, Parent Visual Group, Resolved Absolute & Group-Relative Canvas coordinates
   - Projected DAX measures and columns
   - Path to the underlying `visual.json`
   - Complete PBIR visual objects JSON configuration.
5. **Zoom Controls**: Fit to window, 50%, 65%, 75%, and 100% viewport scaling.

### 4. Verification

After generating the file:
1. Confirm the output file was created and is non-empty:
   ```bash
   ls -lh <output_mockup.html>
   ```
2. Provide the user with a clickable `file://` link to the generated HTML file.
