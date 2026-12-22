"""Unit tests for db_lofi_eda.py (read-only profiling, escaping, PBIP matching, fixture guard)."""

from __future__ import annotations

import json
import pathlib
import sqlite3
import sys
import tempfile
import unittest

DELIVERY_DIR = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(DELIVERY_DIR))

import db_lofi_eda as eda  # noqa: E402


class TestDbLofiEda(unittest.TestCase):
    def test_discover_shared_dbs(self) -> None:
        names = {p.name for p in eda.discover_dbs()}
        self.assertIn("calendar.db", names)
        self.assertIn("cross_filter_sample.db", names)

    def test_generate_cross_filter_and_calendar_edas(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = pathlib.Path(tmp)
            cf_out = eda.generate_eda(
                eda.DEFAULT_DATA_DIR / "cross_filter_sample.db",
                out_dir / "cross_filter_sample_lofi_eda.md",
            )
            cf_md = cf_out.read_text(encoding="utf-8")
            self.assertIn("Part 1: Deterministic Summary", cf_md)
            self.assertIn("Part 2: Non-Deterministic Dictionary & Domain Ontology", cf_md)
            self.assertIn("Part 3: Lo-Fi Visual Prototype", cf_md)
            self.assertIn("1,000", cf_md)
            self.assertIn("erDiagram", cf_md)
            self.assertIn("xychart-beta", cf_md)
            self.assertIn("Revenue by Date", cf_md)

            cal_out = eda.generate_eda(
                eda.DEFAULT_DATA_DIR / "calendar.db",
                out_dir / "calendar_lofi_eda.md",
            )
            cal_md = cal_out.read_text(encoding="utf-8")
            self.assertIn("calendar_dim", cal_md)
            self.assertIn("7,671", cal_md)
            self.assertIn("dynamic_calendar", cal_md)

        # Ensure zero WAL/SHM artifacts leaked into shared/data
        wal_shm = list(eda.DEFAULT_DATA_DIR.glob("*-wal")) + list(eda.DEFAULT_DATA_DIR.glob("*-shm"))
        self.assertEqual(wal_shm, [])

    def test_handles_quoted_identifiers_and_ontology_override(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            db_file = root / "weird.db"
            conn = sqlite3.connect(str(db_file))
            conn.execute('CREATE TABLE "odd""table" (id INTEGER PRIMARY KEY, "col name" TEXT)')
            conn.execute('INSERT INTO "odd""table" (id, "col name") VALUES (1, "alpha"), (2, NULL)')
            conn.commit()
            conn.close()

            ont_file = root / "ont.json"
            ont_file.write_text(
                json.dumps({
                    "entities": {'odd"table': "Custom Test Role"},
                    "columns": {'odd"table.col name': "Custom business label"},
                }),
                encoding="utf-8",
            )
            out_md = eda.generate_eda(db_file, root / "out.md", ontology_json=ont_file)
            text = out_md.read_text(encoding="utf-8")
            self.assertIn("Custom Test Role", text)
            self.assertIn("Custom business label", text)
            self.assertIn("50.0%", text)

    def test_blocks_writes_inside_shared_fixtures(self) -> None:
        with self.assertRaises(PermissionError):
            eda.guard_output_path(eda.DEFAULT_DATA_DIR / "bad.md")
        with self.assertRaises(PermissionError):
            eda.guard_output_path(eda.DEFAULT_PBIP_ROOT / "bad.md")


if __name__ == "__main__":
    unittest.main()
