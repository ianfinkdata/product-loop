#!/usr/bin/env python3
"""
generate_pbip_gallery.py - Multi-Report PBIP Lo-Fi Template Gallery & Splash Page Generator.

Scans all *.Report directories under a root folder (default: PBIP_Files/), parses every
PBIR page and visual bounding box + field binding metadata (tables, columns, measures),
and builds a standalone HTML splash-page gallery featuring:
  - Non-interactive lo-fi SVG wireframe thumbnails for every report page
  - A 3-up horizontal carousel with Prev/Next arrows and a synchronized slider scrubber
  - Per-report filter pills and Stage-2 template slot counts (tables / columns / measures)

Standard library only (Python 3.9+). Read-only on PBIP fixtures.
"""

from __future__ import annotations

import argparse
import html
import json
import pathlib
import webbrowser
from typing import Any, Dict, List, Set, Tuple

PRODUCT_ROOT = pathlib.Path(__file__).resolve().parents[3]
DEFAULT_ROOT = PRODUCT_ROOT / "shared" / "PBIP_Files"
DEFAULT_OUTPUT = PRODUCT_ROOT / "feat" / "pbir-template-engine" / "delivery" / "pbip_template_gallery.html"


# ---------------------------------------------------------------------------
# PBIR Parsing & Field Binding Discovery
# ---------------------------------------------------------------------------

def _load_json(path: pathlib.Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _extract_bindings(obj: Any, tables: Set[str], columns: Set[str], measures: Set[str]) -> None:
    """Recursively collect Entity (table), Column, and Measure references from PBIR JSON."""
    if isinstance(obj, dict):
        if "Column" in obj and isinstance(obj["Column"], dict):
            col_obj = obj["Column"]
            ent = col_obj.get("Expression", {}).get("SourceRef", {}).get("Entity")
            prop = col_obj.get("Property")
            if ent:
                tables.add(str(ent))
                if prop:
                    columns.add(f"{ent}.{prop}")
        if "Measure" in obj and isinstance(obj["Measure"], dict):
            mea_obj = obj["Measure"]
            ent = mea_obj.get("Expression", {}).get("SourceRef", {}).get("Entity")
            prop = mea_obj.get("Property")
            if ent:
                tables.add(str(ent))
            if prop:
                measures.add(f"{ent}.{prop}" if ent else str(prop))
        for val in obj.values():
            _extract_bindings(val, tables, columns, measures)
    elif isinstance(obj, list):
        for item in obj:
            _extract_bindings(item, tables, columns, measures)


def _extract_visual_title(vis_data: Dict[str, Any]) -> str:
    """Best-effort extraction of a literal visual title."""
    vco = vis_data.get("visual", {}).get("visualContainerObjects", {})
    titles = vco.get("title", [])
    if isinstance(titles, list):
        for entry in titles:
            text_obj = entry.get("properties", {}).get("text", {})
            lit = text_obj.get("expr", {}).get("Literal", {}).get("Value")
            if isinstance(lit, str) and lit.strip():
                return lit.strip().strip("'\"")
    return ""


def _discover_reports(root: pathlib.Path, exclude_legacy: bool = False) -> List[pathlib.Path]:
    """Find all *.Report folders containing a PBIR definition/pages directory."""
    reports = []
    for cand in sorted(root.rglob("*.Report")):
        if exclude_legacy and "legacy" in cand.parts:
            continue
        if cand.is_dir() and (cand / "definition" / "pages").is_dir():
            reports.append(cand)
    return reports


def _discover_semantic_models(root: pathlib.Path, exclude_legacy: bool = False) -> List[pathlib.Path]:
    """Find all *.SemanticModel folders under root."""
    return [
        cand
        for cand in sorted(root.rglob("*.SemanticModel"))
        if cand.is_dir() and not (exclude_legacy and "legacy" in cand.parts)
    ]


def parse_report_pages(report_dir: pathlib.Path, root: pathlib.Path) -> List[Dict[str, Any]]:
    """Parse all pages and visuals of a single PBIR *.Report directory."""
    pages_dir = report_dir / "definition" / "pages"
    pages_meta_path = pages_dir / "pages.json"
    page_order: List[str] = []
    if pages_meta_path.is_file():
        try:
            page_order = _load_json(pages_meta_path).get("pageOrder", [])
        except Exception:
            page_order = []

    discovered_dirs = {
        p.name: p for p in pages_dir.iterdir() if p.is_dir() and (p / "page.json").is_file()
    }
    ordered_ids = [pid for pid in page_order if pid in discovered_dirs]
    for pid in sorted(discovered_dirs):
        if pid not in ordered_ids:
            ordered_ids.append(pid)

    report_name = report_dir.name.removesuffix(".Report")
    rel_report = report_dir.relative_to(root).as_posix() if root in report_dir.parents else report_dir.name
    is_legacy = "legacy" in report_dir.parts
    display_report_name = f"{report_name}_before" if is_legacy and not report_name.endswith("_before") else report_name

    parsed_pages: List[Dict[str, Any]] = []
    for idx, pid in enumerate(ordered_ids, start=1):
        pdir = discovered_dirs[pid]
        pdata = _load_json(pdir / "page.json")
        width = float(pdata.get("width") or 1280)
        height = float(pdata.get("height") or 720)
        page_name = str(pdata.get("displayName") or pid)

        visuals: List[Dict[str, Any]] = []
        page_tables: Set[str] = set()
        page_columns: Set[str] = set()
        page_measures: Set[str] = set()

        vis_root = pdir / "visuals"
        if vis_root.is_dir():
            for vdir in sorted(vis_root.iterdir()):
                vjson = vdir / "visual.json"
                if not vjson.is_file():
                    continue
                try:
                    vdata = _load_json(vjson)
                except Exception:
                    continue
                pos = vdata.get("position", {})
                is_group = "visualGroup" in vdata and "visual" not in vdata
                vtype = "visualGroup" if is_group else str(vdata.get("visual", {}).get("visualType") or "unknown")

                vt, vc, vm = set(), set(), set()
                _extract_bindings(vdata, vt, vc, vm)
                page_tables.update(vt)
                page_columns.update(vc)
                page_measures.update(vm)

                visuals.append(
                    {
                        "id": str(vdata.get("name") or vdir.name),
                        "type": vtype,
                        "is_group": is_group,
                        "title": _extract_visual_title(vdata),
                        "x": float(pos.get("x") or 0),
                        "y": float(pos.get("y") or 0),
                        "z": float(pos.get("z") or 0),
                        "w": float(pos.get("width") or 0),
                        "h": float(pos.get("height") or 0),
                        "tables": sorted(vt),
                        "columns": sorted(vc),
                        "measures": sorted(vm),
                    }
                )

        visuals.sort(key=lambda v: (0 if v["is_group"] else 1, v["z"], v["y"], v["x"]))
        non_group_count = sum(1 for v in visuals if not v["is_group"])

        parsed_pages.append(
            {
                "report_name": report_name,
                "display_report_name": display_report_name,
                "report_rel": rel_report,
                "is_legacy": is_legacy,
                "page_id": pid,
                "page_index": idx,
                "page_total": len(ordered_ids),
                "page_name": page_name,
                "width": width,
                "height": height,
                "visuals": visuals,
                "visual_count": non_group_count,
                "tables": sorted(page_tables),
                "columns": sorted(page_columns),
                "measures": sorted(page_measures),
            }
        )
    return parsed_pages


# ---------------------------------------------------------------------------
# Lo-Fi SVG Wireframe Thumbnail Renderer (Non-Interactive)
# ---------------------------------------------------------------------------

def _visual_category(vtype: str) -> Tuple[str, str, str]:
    """Return (category, fill_color, stroke_color) for a PBIR visualType."""
    vt = vtype.lower()
    if vt == "visualgroup":
        return ("group", "none", "#cbd5e1")
    if any(k in vt for k in ("column", "bar", "waterfall", "ribbon")):
        return ("bar", "#eff6ff", "#60a5fa")
    if any(k in vt for k in ("line", "area", "combo", "scatter")):
        return ("line", "#eef2ff", "#818cf8")
    if any(k in vt for k in ("pie", "donut", "gauge", "funnel", "treemap")):
        return ("donut", "#fdf4ff", "#c084fc")
    if any(k in vt for k in ("card", "kpi")):
        return ("card", "#ecfdf5", "#34d399")
    if any(k in vt for k in ("table", "pivot", "matrix")):
        return ("table", "#fffbeb", "#fbbf24")
    if "slicer" in vt:
        return ("slicer", "#f0f9ff", "#38bdf8")
    if any(k in vt for k in ("textbox", "shape", "image", "button", "action", "navigator")):
        return ("chrome", "#f8fafc", "#cbd5e1")
    return ("generic", "#f1f5f9", "#94a3b8")


def _glyph_svg(cat: str, x: float, y: float, w: float, h: float, stroke: str) -> str:
    """Draw a minimal lo-fi wireframe glyph inside a visual's bounding box."""
    if w < 36 or h < 24:
        return ""
    pad_x = max(8.0, w * 0.1)
    pad_y = max(8.0, h * 0.16)
    ix, iy = x + pad_x, y + pad_y
    iw, ih = max(4.0, w - 2 * pad_x), max(4.0, h - 2 * pad_y)
    parts: List[str] = []

    if cat == "bar":
        heights = [0.45, 0.82, 0.62, 0.94, 0.55]
        gap = iw * 0.06
        bw = (iw - gap * (len(heights) - 1)) / len(heights)
        for i, frac in enumerate(heights):
            bh = ih * frac
            bx = ix + i * (bw + gap)
            by = iy + (ih - bh)
            parts.append(
                f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" '
                f'rx="3" fill="{stroke}" fill-opacity="0.42"/>'
            )
    elif cat == "line":
        pts = [
            (ix, iy + ih * 0.78),
            (ix + iw * 0.25, iy + ih * 0.42),
            (ix + iw * 0.50, iy + ih * 0.58),
            (ix + iw * 0.75, iy + ih * 0.20),
            (ix + iw, iy + ih * 0.34),
        ]
        pstr = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
        parts.append(
            f'<polyline points="{pstr}" fill="none" stroke="{stroke}" '
            f'stroke-width="{max(2.5, min(6.0, ih * 0.06)):.1f}" stroke-linecap="round" stroke-linejoin="round"/>'
        )
    elif cat == "donut":
        cx, cy = ix + iw / 2, iy + ih / 2
        r = min(iw, ih) * 0.36
        sw = max(4.0, r * 0.34)
        parts.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="none" '
            f'stroke="{stroke}" stroke-opacity="0.35" stroke-width="{sw:.1f}"/>'
        )
        parts.append(
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="none" '
            f'stroke="{stroke}" stroke-width="{sw:.1f}" stroke-dasharray="{r * 3.2:.1f} {r * 6.3:.1f}"/>'
        )
    elif cat == "card":
        bar_h = min(ih * 0.38, 34.0)
        sub_h = min(ih * 0.16, 14.0)
        parts.append(
            f'<rect x="{ix:.1f}" y="{iy + ih * 0.18:.1f}" width="{iw * 0.58:.1f}" height="{bar_h:.1f}" '
            f'rx="4" fill="{stroke}" fill-opacity="0.55"/>'
        )
        parts.append(
            f'<rect x="{ix:.1f}" y="{iy + ih * 0.18 + bar_h + 8:.1f}" width="{iw * 0.36:.1f}" height="{sub_h:.1f}" '
            f'rx="3" fill="{stroke}" fill-opacity="0.28"/>'
        )
    elif cat == "table":
        hdr_h = min(ih * 0.22, 22.0)
        parts.append(
            f'<rect x="{ix:.1f}" y="{iy:.1f}" width="{iw:.1f}" height="{hdr_h:.1f}" '
            f'rx="3" fill="{stroke}" fill-opacity="0.45"/>'
        )
        rows = 4
        step = (ih - hdr_h) / (rows + 0.5)
        for r in range(1, rows + 1):
            ry = iy + hdr_h + r * step
            if ry < iy + ih:
                parts.append(
                    f'<line x1="{ix:.1f}" y1="{ry:.1f}" x2="{ix + iw:.1f}" y2="{ry:.1f}" '
                    f'stroke="{stroke}" stroke-opacity="0.45" stroke-width="2"/>'
                )
    elif cat == "slicer":
        pills = min(4, max(2, int(ih // 28)))
        ph = min(16.0, (ih / pills) * 0.55)
        gap = (ih - pills * ph) / max(1, pills)
        for i in range(pills):
            py = iy + i * (ph + gap)
            parts.append(
                f'<rect x="{ix:.1f}" y="{py:.1f}" width="{iw * 0.72:.1f}" height="{ph:.1f}" '
                f'rx="4" fill="{stroke}" fill-opacity="0.38"/>'
            )
    elif cat == "chrome":
        lh = min(14.0, ih * 0.35)
        parts.append(
            f'<rect x="{ix:.1f}" y="{iy + (ih - lh) / 2:.1f}" width="{iw * 0.45:.1f}" height="{lh:.1f}" '
            f'rx="3" fill="{stroke}" fill-opacity="0.35"/>'
        )
    return "".join(parts)


def render_page_wireframe_svg(page: Dict[str, Any]) -> str:
    """Render a non-interactive lo-fi SVG wireframe for a PBIR page."""
    w = page["width"]
    h = page["height"]
    elems: List[str] = [
        f'<rect x="0" y="0" width="{w:.0f}" height="{h:.0f}" fill="#ffffff"/>',
        # Subtle wireframe dot/grid frame
        f'<rect x="1" y="1" width="{w - 2:.0f}" height="{h - 2:.0f}" fill="none" stroke="#e2e8f0" stroke-width="3"/>',
    ]

    for vis in page["visuals"]:
        vx, vy, vw, vh = vis["x"], vis["y"], vis["w"], vis["h"]
        if vw <= 1 or vh <= 1:
            continue
        cat, fill, stroke = _visual_category(vis["type"])
        if cat == "group":
            elems.append(
                f'<rect x="{vx:.1f}" y="{vy:.1f}" width="{vw:.1f}" height="{vh:.1f}" '
                f'rx="8" fill="none" stroke="{stroke}" stroke-width="2.5" stroke-dasharray="10 8"/>'
            )
            continue

        elems.append(
            f'<rect x="{vx:.1f}" y="{vy:.1f}" width="{vw:.1f}" height="{vh:.1f}" '
            f'rx="8" fill="{fill}" stroke="{stroke}" stroke-width="2.5"/>'
        )
        elems.append(_glyph_svg(cat, vx, vy, vw, vh, stroke))

        # Lo-fi type tag when box has room
        if vw >= 140 and vh >= 55 and cat != "chrome":
            label = vis["title"] or vis["type"]
            if len(label) > 22:
                label = label[:20] + "…"
            font_sz = max(16, min(26, int(w / 72)))
            elems.append(
                f'<text x="{vx + 12:.1f}" y="{vy + font_sz + 8:.1f}" '
                f'font-family="ui-monospace, SFMono-Regular, Menlo, monospace" '
                f'font-size="{font_sz}" font-weight="600" fill="#334155" fill-opacity="0.82">'
                f'{html.escape(label)}</text>'
            )

    if not page["visuals"]:
        elems.append(
            f'<text x="{w / 2:.1f}" y="{h / 2:.1f}" text-anchor="middle" '
            f'font-family="system-ui, sans-serif" font-size="38" fill="#94a3b8">'
            f'Blank Page Canvas</text>'
        )

    return (
        f'<svg class="wireframe-svg" viewBox="0 0 {w:.0f} {h:.0f}" '
        f'preserveAspectRatio="xMidYMid meet" aria-hidden="true">'
        + "".join(elems)
        + "</svg>"
    )


# ---------------------------------------------------------------------------
# Splash Page HTML Builder (3-Up Carousel + Slider)
# ---------------------------------------------------------------------------

def build_gallery_html(pages: List[Dict[str, Any]], title: str, semantic_model_count: int = 0) -> str:
    report_names = sorted({p["report_name"] for p in pages})
    active_report_names = sorted({p["report_name"] for p in pages if not p["is_legacy"]})
    legacy_count = sum(1 for p in pages if p["is_legacy"])
    total_semantic_models = semantic_model_count
    total_pages = len(pages)
    total_visuals = sum(p["visual_count"] for p in pages)
    all_tables = sorted({t for p in pages for t in p["tables"]})
    all_measures = sorted({m for p in pages for m in p["measures"]})

    filter_pills = [
        f'<button class="pill active" data-filter="all">All Reports ({total_pages})</button>'
    ]
    if legacy_count > 0:
        filter_pills.append(
            f'<button class="pill pill-legacy" data-filter="__legacy__">Legacy Reports ({legacy_count})</button>'
        )
    for rname in active_report_names:
        rcount = sum(1 for p in pages if p["report_name"] == rname)
        filter_pills.append(
            f'<button class="pill" data-filter="{html.escape(rname)}">'
            f'{html.escape(rname)} ({rcount})</button>'
        )

    cards_html: List[str] = []
    for p in pages:
        svg = render_page_wireframe_svg(p)
        legacy_badge = '<span class="badge legacy">legacy • before</span>' if p["is_legacy"] else '<span class="badge active-src">active</span>'
        dims = f'{int(round(p["width"]))}×{int(round(p["height"]))}'
        display_name = p.get("display_report_name") or p["report_name"]
        cards_html.append(
            f"""
            <article class="tpl-card" data-report="{html.escape(p['report_name'])}" data-legacy="{'true' if p['is_legacy'] else 'false'}">
              <div class="thumb-frame">
                {svg}
                <div class="thumb-corner">Page {p['page_index']}/{p['page_total']}</div>
              </div>
              <div class="card-body">
                <div class="card-top">
                  <span class="report-name" title="{html.escape(display_name)}">{html.escape(display_name)}</span>
                  {legacy_badge}
                </div>
                <h3 class="page-title">{html.escape(p['page_name'])}</h3>
                <div class="meta-row">
                  <span>{dims}</span>
                  <span>•</span>
                  <span>{p['visual_count']} visual{'s' if p['visual_count'] != 1 else ''}</span>
                </div>
                <div class="slot-pills" title="Template parameters detected on this page">
                  <span class="slot-pill t">T: {len(p['tables'])}</span>
                  <span class="slot-pill c">C: {len(p['columns'])}</span>
                  <span class="slot-pill m">M: {len(p['measures'])}</span>
                </div>
                <div class="source-path" title="{html.escape(p['report_rel'])}">{html.escape(p['report_rel'])}</div>
              </div>
            </article>
            """
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{html.escape(title)}</title>
<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%230f172a'/%3E%3Crect x='10' y='12' width='20' height='16' rx='3' fill='%2338bdf8'/%3E%3Crect x='34' y='12' width='20' height='16' rx='3' fill='%23818cf8'/%3E%3Crect x='10' y='32' width='44' height='20' rx='4' fill='%231e293b' stroke='%2334d399' stroke-width='3'/%3E%3Crect x='17' y='41' width='6' height='7' rx='1.5' fill='%2334d399'/%3E%3Crect x='27' y='37' width='6' height='11' rx='1.5' fill='%2338bdf8'/%3E%3Crect x='37' y='39' width='6' height='9' rx='1.5' fill='%23818cf8'/%3E%3C/svg%3E" />
<style>
  :root {{
    --bg: #0f172a;
    --surface: #1e293b;
    --surface-2: #263348;
    --border: #334155;
    --text: #f1f5f9;
    --muted: #94a3b8;
    --accent: #38bdf8;
    --accent-2: #818cf8;
    --radius: 14px;
    --gap: 20px;
  }}

  * {{ box-sizing: border-box; }}

  body {{
    margin: 0;
    font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: radial-gradient(circle at top right, #1e293b 0%, var(--bg) 60%);
    color: var(--text);
    min-height: 100vh;
    padding: 36px 28px 56px;
  }}

  .shell {{
    max-width: 1380px;
    margin: 0 auto;
  }}

  /* Splash Header */
  .hero {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: flex-end;
    gap: 20px;
    margin-bottom: 28px;
    padding-bottom: 22px;
    border-bottom: 1px solid var(--border);
  }}

  .eyebrow {{
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--accent);
    margin-bottom: 6px;
  }}

  h1 {{
    margin: 0 0 8px;
    font-size: clamp(24px, 3vw, 34px);
    font-weight: 800;
    letter-spacing: -0.02em;
  }}

  .subtitle {{
    margin: 0;
    color: var(--muted);
    font-size: 14px;
    max-width: 680px;
    line-height: 1.5;
  }}

  .kpis {{
    display: flex;
    gap: 12px;
    flex-wrap: wrap;
  }}

  .kpi {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 10px 16px;
    min-width: 96px;
  }}

  .kpi-val {{
    font-size: 20px;
    font-weight: 800;
    color: var(--text);
    line-height: 1.1;
  }}

  .kpi-lbl {{
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--muted);
    margin-top: 3px;
  }}

  /* Filter Pills */
  .toolbar {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    margin-bottom: 20px;
  }}

  .pills {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }}

  .pill {{
    background: var(--surface);
    color: var(--muted);
    border: 1px solid var(--border);
    border-radius: 999px;
    padding: 6px 14px;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.15s ease;
  }}

  .pill:hover {{
    color: var(--text);
    border-color: var(--accent);
  }}

  .pill.active {{
    background: var(--accent);
    color: #0f172a;
    border-color: var(--accent);
  }}

  .legend {{
    display: flex;
    gap: 10px;
    align-items: center;
    font-size: 12px;
    color: var(--muted);
  }}

  /* 3-Up Carousel Container */
  .carousel-wrap {{
    position: relative;
  }}

  .carousel-viewport {{
    display: flex;
    gap: var(--gap);
    overflow-x: auto;
    scroll-snap-type: x mandatory;
    scroll-behavior: smooth;
    padding: 4px 2px 14px;
    scrollbar-width: none;
  }}

  .carousel-viewport::-webkit-scrollbar {{
    display: none;
  }}

  /* Exactly 3 templates per row on desktop */
  .tpl-card {{
    flex: 0 0 calc((100% - (var(--gap) * 2)) / 3);
    scroll-snap-align: start;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    overflow: hidden;
    display: flex;
    flex-direction: column;
    transition: transform 0.16s ease, border-color 0.16s ease, box-shadow 0.16s ease;
  }}

  .tpl-card:hover {{
    transform: translateY(-2px);
    border-color: var(--accent);
    box-shadow: 0 12px 28px rgba(0, 0, 0, 0.35);
  }}

  .tpl-card.hidden {{
    display: none;
  }}

  .thumb-frame {{
    position: relative;
    background: #f8fafc;
    aspect-ratio: 16 / 9;
    padding: 10px;
    border-bottom: 1px solid var(--border);
    display: flex;
    align-items: center;
    justify-content: center;
    pointer-events: none;
    user-select: none;
  }}

  .wireframe-svg {{
    width: 100%;
    height: 100%;
    display: block;
    border-radius: 6px;
    box-shadow: 0 1px 4px rgba(15, 23, 42, 0.08);
  }}

  .thumb-corner {{
    position: absolute;
    bottom: 14px;
    right: 14px;
    background: rgba(15, 23, 42, 0.78);
    color: #f8fafc;
    font-size: 10px;
    font-weight: 700;
    padding: 3px 7px;
    border-radius: 999px;
    letter-spacing: 0.04em;
  }}

  .card-body {{
    padding: 14px 16px 16px;
    display: flex;
    flex-direction: column;
    gap: 8px;
    flex: 1;
  }}

  .card-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
  }}

  .report-name {{
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--accent);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}

  .badge {{
    font-size: 10px;
    font-weight: 700;
    text-transform: uppercase;
    padding: 2px 7px;
    border-radius: 999px;
    flex-shrink: 0;
  }}

  .badge.active-src {{
    background: rgba(52, 211, 153, 0.16);
    color: #34d399;
    border: 1px solid rgba(52, 211, 153, 0.35);
  }}

  .badge.legacy {{
    background: rgba(148, 163, 184, 0.14);
    color: #cbd5e1;
    border: 1px solid rgba(148, 163, 184, 0.28);
  }}

  .page-title {{
    margin: 0;
    font-size: 16px;
    font-weight: 700;
    color: var(--text);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}

  .meta-row {{
    display: flex;
    gap: 8px;
    font-size: 12px;
    color: var(--muted);
  }}

  .slot-pills {{
    display: flex;
    gap: 6px;
    margin-top: 2px;
  }}

  .slot-pill {{
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 11px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 6px;
    background: var(--surface-2);
    border: 1px solid var(--border);
  }}

  .slot-pill.t {{ color: #93c5fd; }}
  .slot-pill.c {{ color: #fcd34d; }}
  .slot-pill.m {{ color: #6ee7b7; }}

  .source-path {{
    margin-top: auto;
    padding-top: 6px;
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 11px;
    color: #64748b;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}

  /* Carousel Controls + Slider Scrubber */
  .carousel-controls {{
    margin-top: 18px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 12px 16px;
    display: flex;
    align-items: center;
    gap: 16px;
  }}

  .nav-btn {{
    width: 38px;
    height: 38px;
    border-radius: 10px;
    border: 1px solid var(--border);
    background: var(--surface-2);
    color: var(--text);
    font-size: 18px;
    font-weight: 700;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    transition: all 0.15s ease;
  }}

  .nav-btn:hover:not(:disabled) {{
    border-color: var(--accent);
    color: var(--accent);
  }}

  .nav-btn:disabled {{
    opacity: 0.35;
    cursor: not-allowed;
  }}

  .slider-box {{
    flex: 1;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }}

  .slider-meta {{
    display: flex;
    justify-content: space-between;
    font-size: 12px;
    color: var(--muted);
  }}

  input[type="range"].carousel-slider {{
    -webkit-appearance: none;
    appearance: none;
    width: 100%;
    height: 8px;
    border-radius: 999px;
    background: #0f172a;
    border: 1px solid var(--border);
    outline: none;
    cursor: pointer;
  }}

  input[type="range"].carousel-slider::-webkit-slider-thumb {{
    -webkit-appearance: none;
    appearance: none;
    width: 56px;
    height: 16px;
    border-radius: 999px;
    background: linear-gradient(90deg, var(--accent), var(--accent-2));
    box-shadow: 0 0 12px rgba(56, 189, 248, 0.45);
    cursor: grab;
  }}

  input[type="range"].carousel-slider::-moz-range-thumb {{
    width: 56px;
    height: 16px;
    border: none;
    border-radius: 999px;
    background: linear-gradient(90deg, var(--accent), var(--accent-2));
    box-shadow: 0 0 12px rgba(56, 189, 248, 0.45);
    cursor: grab;
  }}

  input[type="range"].carousel-slider:disabled {{
    opacity: 0.35;
    cursor: default;
  }}

  @media (max-width: 1024px) {{
    .tpl-card {{
      flex: 0 0 calc((100% - var(--gap)) / 2);
    }}
  }}

  @media (max-width: 680px) {{
    .tpl-card {{
      flex: 0 0 100%;
    }}
  }}
</style>
</head>
<body>
  <div class="shell">
    <header class="hero">
      <div>
        <div class="eyebrow">PBIP Template Gallery • Lo-Fi Wireframe Splash</div>
        <h1>{html.escape(title)}</h1>
        <p class="subtitle">
          Non-interactive lo-fi mockups extracted directly from PBIR report definitions.
          Browse templates 3-up in the carousel below; slot badges show detected
          <strong>T</strong>ables, <strong>C</strong>olumns, and <strong>M</strong>easures ready for parameterization.
        </p>
      </div>
      <div class="kpis">
        <div class="kpi"><div class="kpi-val">{total_semantic_models}</div><div class="kpi-lbl">Semantic Models</div></div>
        <div class="kpi"><div class="kpi-val">{total_pages}</div><div class="kpi-lbl">Pages</div></div>
        <div class="kpi"><div class="kpi-val">{total_visuals}</div><div class="kpi-lbl">Visuals</div></div>
        <div class="kpi"><div class="kpi-val">{len(all_tables)}</div><div class="kpi-lbl">Tables</div></div>
        <div class="kpi"><div class="kpi-val">{len(all_measures)}</div><div class="kpi-lbl">Measures</div></div>
      </div>
    </header>

    <section class="toolbar">
      <div class="pills" id="filterPills">
        {"".join(filter_pills)}
      </div>
      <div class="legend">
        <span>Drag slider or use <strong>← / →</strong> to scroll</span>
      </div>
    </section>

    <section class="carousel-wrap" aria-label="Report Template Carousel">
      <div class="carousel-viewport" id="carouselViewport">
        {"".join(cards_html)}
      </div>

      <div class="carousel-controls">
        <button class="nav-btn" id="prevBtn" type="button" aria-label="Scroll left">←</button>
        <div class="slider-box">
          <div class="slider-meta">
            <span id="windowLabel">Showing 1–3</span>
            <span id="totalLabel">{total_pages} templates</span>
          </div>
          <input
            type="range"
            id="carouselSlider"
            class="carousel-slider"
            min="0"
            max="1000"
            value="0"
            aria-label="Scroll template carousel"
          />
        </div>
        <button class="nav-btn" id="nextBtn" type="button" aria-label="Scroll right">→</button>
      </div>
    </section>
  </div>

<script>
(() => {{
  const viewport = document.getElementById("carouselViewport");
  const slider = document.getElementById("carouselSlider");
  const prevBtn = document.getElementById("prevBtn");
  const nextBtn = document.getElementById("nextBtn");
  const windowLabel = document.getElementById("windowLabel");
  const totalLabel = document.getElementById("totalLabel");
  const pills = Array.from(document.querySelectorAll("#filterPills .pill"));
  const cards = Array.from(document.querySelectorAll(".tpl-card"));

  let syncingFromSlider = false;

  function visibleCards() {{
    return cards.filter(c => !c.classList.contains("hidden"));
  }}

  function stepSize() {{
    const vis = visibleCards();
    if (!vis.length) return 300;
    const style = getComputedStyle(viewport);
    const gap = parseFloat(style.columnGap || style.gap || "20");
    return vis[0].getBoundingClientRect().width + gap;
  }}

  function updateControls() {{
    const vis = visibleCards();
    const total = vis.length;
    const maxScroll = Math.max(0, viewport.scrollWidth - viewport.clientWidth);

    totalLabel.textContent = `${{total}} template${{total === 1 ? "" : "s"}}`;
    slider.disabled = maxScroll <= 2;

    if (!syncingFromSlider) {{
      slider.value = maxScroll > 2 ? Math.round((viewport.scrollLeft / maxScroll) * 1000) : 0;
    }}

    prevBtn.disabled = viewport.scrollLeft <= 2;
    nextBtn.disabled = maxScroll <= 2 || viewport.scrollLeft >= maxScroll - 2;

    if (total === 0) {{
      windowLabel.textContent = "No templates";
      return;
    }}
    const step = stepSize();
    const perView = Math.max(1, Math.round((viewport.clientWidth + 20) / step));
    const startIdx = Math.min(total, Math.max(1, Math.round(viewport.scrollLeft / step) + 1));
    const endIdx = Math.min(total, startIdx + perView - 1);
    windowLabel.textContent = `Showing ${{startIdx}}–${{endIdx}} of ${{total}}`;
  }}

  slider.addEventListener("input", () => {{
    const maxScroll = Math.max(0, viewport.scrollWidth - viewport.clientWidth);
    syncingFromSlider = true;
    viewport.scrollTo({{ left: (Number(slider.value) / 1000) * maxScroll, behavior: "auto" }});
    updateControls();
    syncingFromSlider = false;
  }});

  viewport.addEventListener("scroll", () => {{
    if (!syncingFromSlider) updateControls();
  }}, {{ passive: true }});

  prevBtn.addEventListener("click", () => {{
    viewport.scrollBy({{ left: -stepSize(), behavior: "smooth" }});
  }});

  nextBtn.addEventListener("click", () => {{
    viewport.scrollBy({{ left: stepSize(), behavior: "smooth" }});
  }});

  window.addEventListener("keydown", (e) => {{
    if (e.key === "ArrowLeft") viewport.scrollBy({{ left: -stepSize(), behavior: "smooth" }});
    if (e.key === "ArrowRight") viewport.scrollBy({{ left: stepSize(), behavior: "smooth" }});
  }});

  pills.forEach(pill => {{
    pill.addEventListener("click", () => {{
      pills.forEach(p => p.classList.remove("active"));
      pill.classList.add("active");
      const target = pill.dataset.filter;
      cards.forEach(c => {{
        const match =
          target === "all" ||
          (target === "__legacy__" ? c.dataset.legacy === "true" : c.dataset.report === target);
        c.classList.toggle("hidden", !match);
      }});
      viewport.scrollTo({{ left: 0, behavior: "auto" }});
      requestAnimationFrame(updateControls);
    }});
  }});

  window.addEventListener("resize", updateControls);
  updateControls();
}})();
</script>
</body>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a standalone lo-fi PBIP report template thumbnail gallery HTML splash page."
    )
    parser.add_argument(
        "--root",
        type=pathlib.Path,
        default=DEFAULT_ROOT,
        help=f"Root directory to scan for *.Report folders (default: {DEFAULT_ROOT}).",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=pathlib.Path,
        default=DEFAULT_OUTPUT,
        help=f"Output HTML file path (default: {DEFAULT_OUTPUT}).",
    )
    parser.add_argument(
        "--title",
        type=str,
        default="PBIP Report Template Gallery",
        help="Splash page title.",
    )
    parser.add_argument(
        "--exclude-legacy",
        action="store_true",
        help="Skip any *.Report and *.SemanticModel folders located under a legacy/ directory.",
    )
    parser.add_argument(
        "--open",
        action="store_true",
        help="Open the generated gallery in the default browser.",
    )
    args = parser.parse_args()

    root = args.root.resolve()
    reports = _discover_reports(root, exclude_legacy=args.exclude_legacy)
    semantic_models = _discover_semantic_models(root, exclude_legacy=args.exclude_legacy)
    if not reports:
        raise SystemExit(f"No PBIR *.Report folders found under: {root}")

    all_pages: List[Dict[str, Any]] = []
    for rdir in reports:
        all_pages.extend(parse_report_pages(rdir, root))

    out_path = args.output.resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        build_gallery_html(all_pages, title=args.title, semantic_model_count=len(semantic_models)),
        encoding="utf-8",
    )

    print(f"Scanned {len(semantic_models)} semantic model(s) / {len(reports)} report(s) / {len(all_pages)} page(s).")
    print(f"Generated gallery: {out_path}")
    if args.open:
        webbrowser.open(out_path.as_uri())


if __name__ == "__main__":
    main()
