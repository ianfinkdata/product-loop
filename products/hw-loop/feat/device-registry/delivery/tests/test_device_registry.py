#!/usr/bin/env python3
"""Offline unit tests for products/hw-loop/feat/device-registry/delivery/device_registry.py."""

from __future__ import annotations

import json
import os
import pathlib
import stat
import sys
import tempfile
import unittest
from unittest import mock

THIS_FILE = pathlib.Path(__file__).resolve()
DELIVERY_DIR = THIS_FILE.parents[1]
if str(DELIVERY_DIR) not in sys.path:
    sys.path.insert(0, str(DELIVERY_DIR))

import device_registry as dr  # noqa: E402


SAMPLE_BT_DEVICES = """\
Device AA:BB:CC:DD:EE:01 Mock BT Headset
Device AA:BB:CC:DD:EE:02 Mock Wireless Controller
"""

SAMPLE_BT_CONNECTED = """\
Device AA:BB:CC:DD:EE:01 Mock BT Headset
"""

SAMPLE_PACTL_CARDS = """\
42\tbluez_card.AA_BB_CC_DD_EE_01\tmodule-bluez5-device.c
43\talsa_card.pci-0000_00_1f.3\tmodule-alsa-card.c
"""

SAMPLE_PROC_INPUT = """\
I: Bus=0003 Vendor=045e Product=02ea Version=0301
N: Name="Mock Xbox Gamepad"
P: Phys=usb-0000:00:14.0-1/input0
H: Handlers=event7 js0

I: Bus=0011 Vendor=0001 Product=0001 Version=ab83
N: Name="AT Translated Set 2 keyboard"
H: Handlers=sysrq kbd event2
"""

SAMPLE_LSUSB = """\
Bus 001 Device 004: ID 045e:02ea Microsoft Corp. Mock Xbox Gamepad
Bus 002 Device 001: ID 1d6b:0003 Linux Foundation 3.0 root hub
"""


class TestDeviceRegistry(unittest.TestCase):
    def test_default_registry_path_respects_env_and_xdg(self) -> None:
        with mock.patch.dict(os.environ, {"HW_LOOP_REGISTRY": "/tmp/custom-reg.local.json"}, clear=False):
            self.assertEqual(dr.default_registry_path(), pathlib.Path("/tmp/custom-reg.local.json"))

        env_no_override = {k: v for k, v in os.environ.items() if k != "HW_LOOP_REGISTRY"}
        env_no_override["XDG_CONFIG_HOME"] = "/tmp/xdg-test"
        with mock.patch.dict(os.environ, env_no_override, clear=True):
            self.assertEqual(
                dr.default_registry_path(),
                pathlib.Path("/tmp/xdg-test/hw-loop/devices.local.json"),
            )

    def test_register_list_remove_and_0600_permissions(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            reg_path = pathlib.Path(tmpdir) / "hw-loop" / "devices.local.json"
            entry = dr.register_device(
                alias="primary-headset",
                kind="bluetooth_audio",
                match={"mac": "AA:BB:CC:DD:EE:01", "audio_name_pattern": "Mock BT Headset"},
                description="Daily headset",
                tags=["Audio", "Mic"],
                path=reg_path,
            )
            self.assertEqual(entry["kind"], "bluetooth_audio")
            self.assertTrue(reg_path.is_file())

            mode = stat.S_IMODE(reg_path.stat().st_mode)
            self.assertEqual(mode, 0o600, f"Expected 0600 permissions, got {oct(mode)}")

            listed = dr.list_devices(path=reg_path, kind="bluetooth_audio")
            self.assertIn("primary-headset", listed["devices"])
            self.assertEqual(listed["devices"]["primary-headset"]["tags"], ["audio", "mic"])

            self.assertTrue(dr.remove_device("primary-headset", path=reg_path))
            self.assertFalse(dr.remove_device("primary-headset", path=reg_path))
            self.assertEqual(dr.list_devices(path=reg_path)["devices"], {})

    def test_invalid_alias_or_kind_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            reg_path = pathlib.Path(tmpdir) / "devices.local.json"
            with self.assertRaises(ValueError):
                dr.register_device(
                    alias="../bad-alias",
                    kind="bluetooth_audio",
                    match={"mac": "AA:BB:CC:DD:EE:01"},
                    path=reg_path,
                )
            with self.assertRaises(ValueError):
                dr.register_device(
                    alias="ok-alias",
                    kind="invalid_kind",
                    match={"mac": "AA:BB:CC:DD:EE:01"},
                    path=reg_path,
                )

    def test_sanitize_data_redacts_macs_serials_hostnames_and_home_paths(self) -> None:
        raw = {
            "hostname": "secret-box",
            "serial_number": "SN-999888",
            "devices": {
                "primary-headset": {
                    "match": {"mac": "AA:BB:CC:DD:EE:01"},
                    "note": "Stored at /home/alice/.config/hw-loop/devices.local.json",
                }
            },
        }
        clean = dr.sanitize_data(raw)
        self.assertEqual(clean["hostname"], "REDACTED")
        self.assertEqual(clean["serial_number"], "REDACTED")
        self.assertEqual(clean["devices"]["primary-headset"]["match"]["mac"], "XX:XX:XX:XX:XX:XX")
        self.assertNotIn("/home/alice", clean["devices"]["primary-headset"]["note"])
        self.assertIn("~/.config/hw-loop/devices.local.json", clean["devices"]["primary-headset"]["note"])

    def test_parsers_and_live_resolution(self) -> None:
        def fake_runner(args, _timeout):
            cmd = tuple(args)
            if cmd == ("bluetoothctl", "devices"):
                return SAMPLE_BT_DEVICES
            if cmd == ("bluetoothctl", "devices", "Connected"):
                return SAMPLE_BT_CONNECTED
            if cmd == ("pactl", "list", "short", "cards"):
                return SAMPLE_PACTL_CARDS
            if cmd == ("lsusb",):
                return SAMPLE_LSUSB
            return None

        with tempfile.TemporaryDirectory() as tmpdir:
            proc_input = pathlib.Path(tmpdir) / "input_devices"
            proc_input.write_text(SAMPLE_PROC_INPUT, encoding="utf-8")
            scan = dr.scan_all_devices(runner=fake_runner, proc_input_path=proc_input)

            self.assertEqual(len(scan["bluetooth"]), 2)
            self.assertTrue(scan["bluetooth"][0]["connected"])
            self.assertFalse(scan["bluetooth"][1]["connected"])
            self.assertEqual(len(scan["input"]), 2)
            self.assertTrue(scan["input"][0]["is_gamepad"])
            self.assertEqual(scan["input"][0]["event_path"], "/dev/input/event7")
            self.assertEqual(len(scan["usb"]), 2)

            reg_path = pathlib.Path(tmpdir) / "devices.local.json"
            dr.register_device(
                alias="primary-headset",
                kind="bluetooth_audio",
                match={"mac": "AA:BB:CC:DD:EE:01"},
                path=reg_path,
            )
            dr.register_device(
                alias="main-controller",
                kind="controller_input",
                match={"usb_vid_pid": "045e:02ea", "input_name_pattern": "Xbox Gamepad"},
                path=reg_path,
            )

            hs = dr.resolve_device("primary-headset", path=reg_path, scan_data=scan)
            self.assertTrue(hs["connected"])
            self.assertEqual(hs["live_mac"], "AA:BB:CC:DD:EE:01")
            self.assertEqual(hs["live_audio_card"], "bluez_card.AA_BB_CC_DD_EE_01")

            ctrl = dr.resolve_device("main-controller", path=reg_path, scan_data=scan)
            self.assertTrue(ctrl["connected"])
            self.assertEqual(ctrl["live_event_path"], "/dev/input/event7")

    def test_cli_register_and_export_sanitized(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            reg_path = pathlib.Path(tmpdir) / "devices.local.json"
            out_path = pathlib.Path(tmpdir) / "sanitized.json"

            rc = dr.main(
                [
                    "--registry",
                    str(reg_path),
                    "register",
                    "main-controller",
                    "--kind",
                    "controller_input",
                    "--mac",
                    "11:22:33:44:55:66",
                    "--usb-vid-pid",
                    "045e:02ea",
                    "--description",
                    "Primary gamepad",
                ]
            )
            self.assertEqual(rc, 0)

            rc = dr.main(
                [
                    "--registry",
                    str(reg_path),
                    "export-sanitized",
                    "--output",
                    str(out_path),
                ]
            )
            self.assertEqual(rc, 0)
            exported = json.loads(out_path.read_text(encoding="utf-8"))
            self.assertEqual(
                exported["devices"]["main-controller"]["match"]["mac"],
                "XX:XX:XX:XX:XX:XX",
            )


if __name__ == "__main__":
    unittest.main()
