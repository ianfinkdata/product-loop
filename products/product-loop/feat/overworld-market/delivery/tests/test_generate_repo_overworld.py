#!/usr/bin/env python3
"""Unit tests for scripts/generate_repo_overworld.py."""

from __future__ import annotations

import json
import pathlib
import re
import sys
import tempfile
import unittest

THIS_FILE = pathlib.Path(__file__).resolve()
SCRIPTS_DIR = (
    THIS_FILE.parents[1]
    if (THIS_FILE.parents[1] / "generate_repo_overworld.py").is_file()
    else THIS_FILE.parents[2] / "scripts"
)
REPO_ROOT = next(
    (p for p in THIS_FILE.parents if (p / "README.md").is_file()),
    THIS_FILE.parents[2],
)
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import generate_repo_overworld as gro  # noqa: E402


def _extract_snapshot_json(html_text: str) -> dict:
    match = re.search(
        r"const REPO_DATA = (\{.*?\});\s*\n\s*\(function\(\)",
        html_text,
        re.DOTALL,
    )
    if not match:
        raise AssertionError("Could not locate embedded REPO_DATA JSON in HTML output.")
    raw = match.group(1).replace("<\\/", "</")
    return json.loads(raw)


class TestGenerateRepoOverworld(unittest.TestCase):
    def test_js_esc_escapes_single_quotes_and_html_chars(self) -> None:
        esc_match = re.search(
            r"function esc\(str\)\s*\{.*?\n  \}",
            gro.HTML_TEMPLATE,
            re.DOTALL,
        )
        self.assertIsNotNone(esc_match, "esc() function not found in HTML_TEMPLATE")
        esc_body = esc_match.group(0)
        self.assertIn('.replace(/&/g, "&amp;")', esc_body)
        self.assertIn('.replace(/</g, "&lt;")', esc_body)
        self.assertIn('.replace(/>/g, "&gt;")', esc_body)
        self.assertIn('.replace(/"/g, "&quot;")', esc_body)
        self.assertIn(".replace(/'/g, \"&#39;\")", esc_body)

    def test_render_html_escapes_script_closing_tag_and_title(self) -> None:
        snapshot = {
            "meta": {"title": "Test 'Title' </script><img onerror=1>"},
            "doors": [],
            "skills": [],
            "pbip_tools": {"tools": [], "templates": []},
        }
        rendered = gro.render_html(snapshot)
        self.assertNotIn("Test 'Title' </script>", rendered)
        self.assertIn("Test &#x27;Title&#x27; &lt;/script&gt;", rendered)
        # Embedded JSON must escape "</" as "<\/"
        self.assertIn("<\\/script>", rendered)

    def test_pbip_mode_cli_and_structure(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            out_path = pathlib.Path(tmpdir) / "overworld_pbip.html"
            rc = gro.main(["--mode", "pbip", "--output", str(out_path)])
            self.assertEqual(rc, 0)
            self.assertTrue(out_path.is_file())

            html_text = out_path.read_text(encoding="utf-8")
            self.assertIn('id="btn-jump-products"', html_text)
            self.assertIn("Jump Straight to Products", html_text)
            self._assert_no_external_cdns(html_text)

            snap = _extract_snapshot_json(html_text)
            self.assertEqual(snap["meta"]["mode"], "pbip")
            self.assertEqual(len(snap["doors"]), 6)
            self.assertEqual(snap["meta"]["open_doors_count"], 2)
            self.assertEqual(snap["doors"][0]["code"], "A0")
            self.assertEqual(snap["doors"][0]["title"], "Tutorial Hall (Store Directory)")
            self.assertEqual(snap["doors"][1]["title"], "PBIP Tools Shelf")
            self.assertIn("aisle 1", snap["doors"][1]["aliases"])
            self.assertIn("door 1", snap["doors"][1]["aliases"])

    def test_product_loop_mode_cli_and_structure(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            out_path = pathlib.Path(tmpdir) / "overworld_product_loop.html"
            rc = gro.main(["--mode", "product-loop", "--output", str(out_path)])
            self.assertEqual(rc, 0)
            self.assertTrue(out_path.is_file())

            html_text = out_path.read_text(encoding="utf-8")
            self.assertIn('id="btn-jump-products"', html_text)
            self.assertIn("Jump Straight to Products", html_text)
            self._assert_no_external_cdns(html_text)

            snap = _extract_snapshot_json(html_text)
            self.assertEqual(snap["meta"]["mode"], "product-loop")
            self.assertEqual(len(snap["doors"]), 6)
            self.assertEqual(snap["meta"]["open_doors_count"], 6)

            door_titles = [d["title"] for d in snap["doors"]]
            self.assertEqual(
                door_titles,
                [
                    "The Product Loop (Store Directory)",
                    "PBIP Workbench Shelf",
                    "Itsy-Bitsy Bites Shelf",
                    "Rocks @ Trains Shelf",
                    "UT2004 Mod2004 Partner Aisle",
                    "Agent Skills",
                ],
            )
            self.assertEqual([d["code"] for d in snap["doors"]], ["A0", "A1", "A2", "A3", "A4", "A5"])

            # Aisle 0 core composable skills + Red -> Yellow -> Blue enforcement
            ordered_skill_ids = [s["id"] for s in snap["skills"]]
            self.assertEqual(
                ordered_skill_ids[:7],
                [
                    "prd-brd-requirements",
                    "product-prototype-loop",
                    "red-yellow-blue-audit",
                    "pbir-template-engine",
                    "pbip-summary",
                    "tmdl-model-expander",
                    "pbir-mockup-generator",
                ],
            )
            self.assertEqual(ordered_skill_ids[-1], "chat-to-query")
            self.assertNotIn("red-blue-yellow", html_text.lower())
            self.assertNotIn("blue (hardening)", html_text.lower())
            self.assertNotIn("blue (defensive hardening)", html_text.lower())

            # Non-UI CLI/agent skills are Coming Soon; 6 v1 skills are unlockable (100% = 6/6)
            coming_soon_ids = {s["id"] for s in snap["skills"] if s.get("coming_soon")}
            self.assertEqual(
                coming_soon_ids,
                {"chat-to-query", "db-lofi-eda", "github-issues", "pbip-summary", "tmdl-model-expander"},
            )
            unlockable_v1 = [s for s in snap["skills"] if s.get("v1_unlockable")]
            self.assertEqual(len(unlockable_v1), 6)
            for s in snap["skills"]:
                if s["id"] in coming_soon_ids:
                    self.assertFalse(s["v1_unlockable"])
            self.assertIn("COMING SOON (BLUE TEAM", html_text)

            # Grocery reskin: '#' shopping cart + shelf racks on canvas
            self.assertIn("Lo-fi '#' Shopping Cart", html_text)
            self.assertIn("AISLE ${d.number}", html_text)
            self.assertIn("cartLeft + cartW * 0.34", html_text)

            # Fix #1: Unlock All Skills button copy (no leftover "Door 1" button label)
            self.assertIn(">Unlock All Skills</button>", html_text)
            self.assertNotIn("Unlock All Door 1 Skills", html_text)

            # Enhance #2: Store Floor Plan Mind-Map + live "You Are Here" indicator
            self.assertIn("mm-floorplan", html_text)
            self.assertIn("mm-zone-entrance", html_text)
            self.assertIn("mm-zone-main", html_text)
            self.assertIn("mm-zone-back", html_text)
            self.assertIn("mm-corridor", html_text)
            self.assertIn("findClosestAisle", html_text)
            self.assertIn('data-you-are-here="true"', html_text)
            self.assertIn("@media (max-width: 720px)", html_text)

            # Aisle 1 relative links to PBIP_Tools
            self.assertGreater(len(snap["pbip_tools"]["tools"]), 0)
            for tool in snap["pbip_tools"]["tools"]:
                self.assertFalse(tool["href"].startswith("http"))

            # Aisle 3 Rocks @ Trains playable showcase
            rocks = snap["product_loop"]["rocks_at_trains"]
            self.assertTrue(rocks["playable"])
            self.assertEqual(
                rocks["repo_path"],
                "products/rocks-at-trains/feat/v1-holiday-arcade/delivery/index.html",
            )
            self.assertIn("Play Rocks @ Trains", html_text)

            # Aisle 4 external link to ianfinkdata/unreal
            self.assertEqual(
                snap["product_loop"]["ut2004_mod"]["external_url"],
                "https://github.com/ianfinkdata/unreal",
            )

            # Aisle 5 dynamically discovered .agents/skills/
            discovered = [s for s in snap["skills"] if s.get("discovered_in_repo")]
            self.assertGreater(len(discovered), 0)

            # Command bar aliases for 3-way parity (aisle + backward-compatible door aliases)
            self.assertIn("aisle 0", snap["doors"][0]["aliases"])
            self.assertIn("a0", snap["doors"][0]["aliases"])
            self.assertIn("open product loop", snap["doors"][0]["aliases"])
            self.assertIn("aisle 1", snap["doors"][1]["aliases"])
            self.assertIn("a1", snap["doors"][1]["aliases"])
            self.assertIn("door 1", snap["doors"][1]["aliases"])
            self.assertIn("open pbip workbench", snap["doors"][1]["aliases"])
            self.assertIn("aisle 2", snap["doors"][2]["aliases"])
            self.assertIn("aisle 3", snap["doors"][3]["aliases"])
            self.assertIn("rocks @ trains", snap["doors"][3]["aliases"])
            self.assertIn("aisle 4", snap["doors"][4]["aliases"])
            self.assertIn("aisle 5", snap["doors"][5]["aliases"])
            self.assertIn("open skills", snap["doors"][5]["aliases"])

    def test_product_loop_detects_nested_spinout_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            fake_repo = pathlib.Path(tmpdir) / "public-repo"
            pbip_dir = fake_repo / "products" / "pbip-workbench" / "PBIP_Tools"
            bites_dir = fake_repo / "products" / "itsy-bitsy-bites"
            skill_dir = fake_repo / ".agents" / "skills" / "prd-brd-requirements"
            pbip_dir.mkdir(parents=True)
            bites_dir.mkdir(parents=True)
            skill_dir.mkdir(parents=True)

            (pbip_dir / "pbir_layout_editor.html").write_text(
                "<html><head><title>Layout Editor</title></head></html>",
                encoding="utf-8",
            )
            (bites_dir / "index.html").write_text(
                "<html><head><title>Itsy-Bitsy Bites</title></head></html>",
                encoding="utf-8",
            )
            (skill_dir / "SKILL.md").write_text(
                "---\nname: prd-brd-requirements\ndescription: Define requirements.\n---\n",
                encoding="utf-8",
            )

            snap = gro.build_snapshot(fake_repo, fake_repo, mode="product-loop")
            self.assertEqual(
                snap["pbip_tools"]["repo_rel_dir"],
                "products/pbip-workbench/PBIP_Tools",
            )
            self.assertEqual(
                snap["pbip_tools"]["tools"][0]["href"],
                "products/pbip-workbench/PBIP_Tools/pbir_layout_editor.html",
            )
            bites = snap["product_loop"]["itsy_bitsy_bites"]
            self.assertTrue(bites["playable"])
            self.assertEqual(bites["href"], "products/itsy-bitsy-bites/index.html")
            # Core skill discovered in repo should not be duplicated
            prd_entries = [s for s in snap["skills"] if s["id"] == "prd-brd-requirements"]
            self.assertEqual(len(prd_entries), 1)
            self.assertTrue(prd_entries[0]["discovered_in_repo"])

    def _assert_no_external_cdns(self, html_text: str) -> None:
        forbidden_patterns = [
            r"<script[^>]+src=['\"]https?://",
            r"<link[^>]+href=['\"]https?://",
            r"@import\s+url\(['\"]?https?://",
            r"fonts\.googleapis\.com",
            r"cdn\.jsdelivr\.net",
            r"unpkg\.com",
            r"cdnjs\.cloudflare\.com",
            r"googletagmanager\.com",
            r"google-analytics\.com",
        ]
        for pat in forbidden_patterns:
            self.assertIsNone(
                re.search(pat, html_text, re.IGNORECASE),
                f"Found forbidden external CDN/tracker pattern: {pat}",
            )


if __name__ == "__main__":
    unittest.main()
