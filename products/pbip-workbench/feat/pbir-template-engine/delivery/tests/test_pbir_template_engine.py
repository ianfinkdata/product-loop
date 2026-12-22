"""Unit tests for pbir_template_engine fixture overwrite guards."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

DELIVERY_DIR = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(DELIVERY_DIR))

import pbir_template_engine as engine  # noqa: E402


class TestFixtureGuards(unittest.TestCase):
    def test_protected_dirs_point_to_existing_shared_fixtures(self) -> None:
        self.assertTrue(engine.PROTECTED_FIXTURES_DIR.is_dir(), engine.PROTECTED_FIXTURES_DIR)
        self.assertTrue(engine.PROTECTED_DATA_DIR.is_dir(), engine.PROTECTED_DATA_DIR)

    def test_blocks_writes_inside_shared_pbip_and_data(self) -> None:
        targets = [
            engine.PROTECTED_FIXTURES_DIR / "crossfilter_demo" / "crossfilter_sales.Report",
            engine.PROTECTED_DATA_DIR / "cross_filter_sample.db",
            engine.PRODUCT_ROOT / "shared",
            engine.PRODUCT_ROOT,
            engine.REPO_ROOT,
        ]
        for target in targets:
            with self.subTest(target=target):
                with self.assertRaises(PermissionError):
                    engine._guard_fixture_write(target, allow_fixture_overwrite=False)

    def test_blocks_root_even_with_override(self) -> None:
        for root_target in (engine.REPO_ROOT, engine.PRODUCT_ROOT):
            with self.subTest(root_target=root_target):
                with self.assertRaises(PermissionError):
                    engine._guard_fixture_write(root_target, allow_fixture_overwrite=True)

    def test_allows_temp_directory_and_explicit_fixture_override(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            engine._guard_fixture_write(pathlib.Path(tmp) / "out_report")
        engine._guard_fixture_write(
            engine.PROTECTED_FIXTURES_DIR / "tmp_override_test",
            allow_fixture_overwrite=True,
        )


if __name__ == "__main__":
    unittest.main()
