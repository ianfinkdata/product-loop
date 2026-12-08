#!/usr/bin/env python3
"""Offline unit tests for hw-loop Controller Hub."""

from __future__ import annotations

import copy
import os
import pathlib
import stat
import sys
import tempfile
import unittest

DELIVERY_DIR = pathlib.Path(__file__).resolve().parent.parent
if str(DELIVERY_DIR) not in sys.path:
    sys.path.insert(0, str(DELIVERY_DIR))

import controller_hub as ch  # noqa: E402


class TestControllerHub(unittest.TestCase):
    def setUp(self) -> None:
        self.profiles, _ = ch.load_profiles(ch._DEFAULT_TEMPLATE_PATH)
        self.nav = ch.NullEmitter("nav")
        self.gp = ch.NullEmitter("gamepad")
        self.actions: list[tuple[str, str]] = []
        self.clock = [100.0]

        def record_action(name: str, msg: str) -> str:
            self.actions.append((name, msg))
            return f"ok:{name}"

        self.engine = ch.ControllerHubEngine(
            copy.deepcopy(self.profiles),
            self.nav,
            self.gp,
            action_handler=record_action,
            now_fn=lambda: self.clock[0],
        )

    def _press_dpad(self, axis: int, val: int) -> None:
        self.engine.handle_event(ch.EV_ABS, axis, val)
        self.engine.handle_event(ch.EV_ABS, axis, 0)

    def test_2d_dpad_mode_and_config_switching(self) -> None:
        self.assertEqual(self.engine.active_profile, "navigation")
        self.assertEqual(self.engine.current_config["name"], "default-terminal")

        # Hold Guide + D-Pad Right -> cycles navigation sub-configs
        self.engine.handle_event(ch.EV_KEY, ch.GAMEPAD_BUTTON_TO_CODE["GUIDE"], 1)
        self._press_dpad(ch.ABS_HAT0X, 1)
        self.assertEqual(self.engine.current_config["name"], "media-couch")

        # D-Pad Down -> switches main profile to gamepad (default: xbox)
        self._press_dpad(ch.ABS_HAT0Y, 1)
        self.assertEqual(self.engine.active_profile, "gamepad")
        self.assertEqual(self.engine.current_config["name"], "xbox")

        # D-Pad Right twice -> playstation -> nintendo, then wraps to xbox
        self._press_dpad(ch.ABS_HAT0X, 1)
        self.assertEqual(self.engine.current_config["name"], "playstation")
        self._press_dpad(ch.ABS_HAT0X, 1)
        self.assertEqual(self.engine.current_config["name"], "nintendo")
        self._press_dpad(ch.ABS_HAT0X, 1)
        self.assertEqual(self.engine.current_config["name"], "xbox")

        # D-Pad Left -> wraps backwards to nintendo
        self._press_dpad(ch.ABS_HAT0X, -1)
        self.assertEqual(self.engine.current_config["name"], "nintendo")

        # D-Pad Up -> returns to navigation and remembers 'media-couch'
        self._press_dpad(ch.ABS_HAT0Y, -1)
        self.assertEqual(self.engine.active_profile, "navigation")
        self.assertEqual(self.engine.current_config["name"], "media-couch")

        self.engine.handle_event(ch.EV_KEY, ch.GAMEPAD_BUTTON_TO_CODE["GUIDE"], 0)
        self.assertTrue(any(a[0] == "notify" for a in self.actions))

    def test_nintendo_gamepad_swaps_ab_and_xy(self) -> None:
        self.engine.switch_profile("gamepad")
        self.engine.select_config("gamepad", "nintendo")
        self.gp.events.clear()

        # Physical Xbox A (304) -> Nintendo B (305)
        self.engine.handle_event(ch.EV_KEY, 304, 1)
        self.engine.handle_event(ch.EV_KEY, 304, 0)
        # Physical Xbox B (305) -> Nintendo A (304)
        self.engine.handle_event(ch.EV_KEY, 305, 1)
        self.engine.handle_event(ch.EV_KEY, 305, 0)
        # Physical Xbox X (307) -> Nintendo Y (308)
        self.engine.handle_event(ch.EV_KEY, 307, 1)
        self.engine.handle_event(ch.EV_KEY, 307, 0)
        # Physical Xbox Y (308) -> Nintendo X (307)
        self.engine.handle_event(ch.EV_KEY, 308, 1)
        self.engine.handle_event(ch.EV_KEY, 308, 0)

        self.assertEqual(
            self.gp.events,
            [
                (ch.EV_KEY, 305, 1),
                (ch.EV_KEY, 305, 0),
                (ch.EV_KEY, 304, 1),
                (ch.EV_KEY, 304, 0),
                (ch.EV_KEY, 308, 1),
                (ch.EV_KEY, 308, 0),
                (ch.EV_KEY, 307, 1),
                (ch.EV_KEY, 307, 0),
            ],
        )

    def test_desktop_nav_buttons_and_osk_shortcuts(self) -> None:
        # LT -> Mouse Left, RT -> Mouse Right, LB -> F5, X -> Enter, Select -> Alt+Tab
        self.engine.handle_event(ch.EV_ABS, ch.ABS_Z, 800)
        self.engine.handle_event(ch.EV_ABS, ch.ABS_Z, 0)
        self.engine.handle_event(ch.EV_ABS, ch.ABS_RZ, 800)
        self.engine.handle_event(ch.EV_ABS, ch.ABS_RZ, 0)
        self.engine.handle_event(ch.EV_KEY, ch.GAMEPAD_BUTTON_TO_CODE["LB"], 1)
        self.engine.handle_event(ch.EV_KEY, ch.GAMEPAD_BUTTON_TO_CODE["LB"], 0)
        self.engine.handle_event(ch.EV_KEY, ch.GAMEPAD_BUTTON_TO_CODE["X"], 1)
        self.engine.handle_event(ch.EV_KEY, ch.GAMEPAD_BUTTON_TO_CODE["X"], 0)
        self.engine.handle_event(ch.EV_KEY, ch.GAMEPAD_BUTTON_TO_CODE["SELECT"], 1)
        self.engine.handle_event(ch.EV_KEY, ch.GAMEPAD_BUTTON_TO_CODE["SELECT"], 0)

        self.assertEqual(
            self.nav.events,
            [
                (ch.EV_KEY, ch.MOUSE_BUTTON_CODES["BTN_LEFT"], 1),
                (ch.EV_KEY, ch.MOUSE_BUTTON_CODES["BTN_LEFT"], 0),
                (ch.EV_KEY, ch.MOUSE_BUTTON_CODES["BTN_RIGHT"], 1),
                (ch.EV_KEY, ch.MOUSE_BUTTON_CODES["BTN_RIGHT"], 0),
                (ch.EV_KEY, ch.KEY_NAME_TO_CODE["KEY_F5"], 1),
                (ch.EV_KEY, ch.KEY_NAME_TO_CODE["KEY_F5"], 0),
                (ch.EV_KEY, ch.KEY_NAME_TO_CODE["KEY_ENTER"], 1),
                (ch.EV_KEY, ch.KEY_NAME_TO_CODE["KEY_ENTER"], 0),
                (ch.EV_KEY, ch.KEY_NAME_TO_CODE["KEY_LEFTALT"], 1),
                (ch.EV_KEY, ch.KEY_NAME_TO_CODE["KEY_TAB"], 1),
                (ch.EV_KEY, ch.KEY_NAME_TO_CODE["KEY_TAB"], 0),
                (ch.EV_KEY, ch.KEY_NAME_TO_CODE["KEY_LEFTALT"], 0),
            ],
        )

        # RB -> toggle_osk, Start -> toggle_hud, R3 -> toggle_mic_mute
        self.actions.clear()
        self.engine.handle_event(ch.EV_KEY, ch.GAMEPAD_BUTTON_TO_CODE["RB"], 1)
        self.engine.handle_event(ch.EV_KEY, ch.GAMEPAD_BUTTON_TO_CODE["RB"], 0)
        self.engine.handle_event(ch.EV_KEY, ch.GAMEPAD_BUTTON_TO_CODE["START"], 1)
        self.engine.handle_event(ch.EV_KEY, ch.GAMEPAD_BUTTON_TO_CODE["START"], 0)
        self.engine.handle_event(ch.EV_KEY, ch.GAMEPAD_BUTTON_TO_CODE["R3"], 1)
        self.engine.handle_event(ch.EV_KEY, ch.GAMEPAD_BUTTON_TO_CODE["R3"], 0)
        self.assertEqual(
            [a[0] for a in self.actions],
            ["toggle_osk", "toggle_hud", "toggle_mic_mute"],
        )

    def test_desktop_nav_mouse_and_left_stick_arrows(self) -> None:
        # Push Right Stick full right -> emits positive REL_X
        self.engine.handle_event(ch.EV_ABS, ch.ABS_RX, 32767)
        self.engine.tick()
        rel_x_full = [v for (t, c, v) in self.nav.events if t == ch.EV_REL and c == ch.REL_X]
        self.assertTrue(rel_x_full and rel_x_full[-1] >= 18)

        # Left Stick Up -> KEY_UP pressed + repeats after initial delay
        self.nav.events.clear()
        self.engine.handle_event(ch.EV_ABS, ch.ABS_RX, 0)
        self.engine.handle_event(ch.EV_ABS, ch.ABS_Y, -30000)
        self.engine.tick()
        self.assertIn((ch.EV_KEY, ch.KEY_NAME_TO_CODE["KEY_UP"], 1), self.nav.events)

        self.nav.events.clear()
        self.clock[0] += 0.35
        self.engine.tick()
        self.assertEqual(
            self.nav.events,
            [
                (ch.EV_KEY, ch.KEY_NAME_TO_CODE["KEY_UP"], 0),
                (ch.EV_KEY, ch.KEY_NAME_TO_CODE["KEY_UP"], 1),
            ],
        )

    def test_type_text_via_emitter_handles_shift_and_enter(self) -> None:
        em = ch.NullEmitter("kb")
        ch.type_text_via_emitter(em, "Hi!", press_enter=True, char_delay=0.0)
        self.assertEqual(
            em.events,
            [
                (ch.EV_KEY, ch.KEY_NAME_TO_CODE["KEY_LEFTSHIFT"], 1),
                (ch.EV_KEY, ch.KEY_NAME_TO_CODE["KEY_H"], 1),
                (ch.EV_KEY, ch.KEY_NAME_TO_CODE["KEY_H"], 0),
                (ch.EV_KEY, ch.KEY_NAME_TO_CODE["KEY_LEFTSHIFT"], 0),
                (ch.EV_KEY, ch.KEY_NAME_TO_CODE["KEY_I"], 1),
                (ch.EV_KEY, ch.KEY_NAME_TO_CODE["KEY_I"], 0),
                (ch.EV_KEY, ch.KEY_NAME_TO_CODE["KEY_LEFTSHIFT"], 1),
                (ch.EV_KEY, ch.KEY_NAME_TO_CODE["KEY_1"], 1),
                (ch.EV_KEY, ch.KEY_NAME_TO_CODE["KEY_1"], 0),
                (ch.EV_KEY, ch.KEY_NAME_TO_CODE["KEY_LEFTSHIFT"], 0),
                (ch.EV_KEY, ch.KEY_NAME_TO_CODE["KEY_ENTER"], 1),
                (ch.EV_KEY, ch.KEY_NAME_TO_CODE["KEY_ENTER"], 0),
            ],
        )

    def test_chord_mic_mute_and_allowlist_guard(self) -> None:
        self.actions.clear()
        self.engine.handle_event(ch.EV_KEY, ch.GAMEPAD_BUTTON_TO_CODE["L3"], 1)
        self.engine.handle_event(ch.EV_KEY, ch.GAMEPAD_BUTTON_TO_CODE["R3"], 1)
        self.assertIn("toggle_mic_mute", [a[0] for a in self.actions])

        # Non-allowlisted action in JSON must be rejected
        bad = copy.deepcopy(self.profiles)
        bad["profiles"]["navigation"]["configs"][0]["buttons"]["A"] = {
            "type": "action",
            "name": "rm_rf_everything",
        }
        with self.assertRaises(ValueError):
            ch.validate_profiles_schema(bad)

    def test_local_profiles_atomic_0600_save_and_os_actions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp) / "controller_profiles.local.json"
            ch.save_local_profiles(self.profiles, path=target)
            mode = stat.S_IMODE(os.stat(target).st_mode)
            self.assertEqual(mode, 0o600)

        calls: list[list[str]] = []

        def fake_runner(cmd: list[str]) -> tuple[int, str]:
            calls.append(list(cmd))
            if cmd[:2] == ["gsettings", "get"]:
                return 0, "false"
            return 0, ""

        res = ch.run_os_action("toggle_osk", runner=fake_runner)
        self.assertEqual(res, "osk:true")
        self.assertEqual(calls[-1][-1], "true")

        with self.assertRaises(ValueError):
            ch.run_os_action("arbitrary_shell", runner=fake_runner)

    def test_guide_tap_emits_super_and_hold_dpad_suppresses_super(self) -> None:
        # Tap Guide alone in Desktop Nav -> emits KEY_LEFTMETA (Super) down + up
        self.nav.events.clear()
        self.engine.handle_event(ch.EV_KEY, ch.GAMEPAD_BUTTON_TO_CODE["GUIDE"], 1)
        self.engine.handle_event(ch.EV_KEY, ch.GAMEPAD_BUTTON_TO_CODE["GUIDE"], 0)
        self.assertEqual(
            self.nav.events,
            [
                (ch.EV_KEY, ch.KEY_NAME_TO_CODE["KEY_LEFTMETA"], 1),
                (ch.EV_KEY, ch.KEY_NAME_TO_CODE["KEY_LEFTMETA"], 0),
            ],
        )

        # Hold Guide + D-Pad Right -> switches config WITHOUT emitting Super
        self.nav.events.clear()
        self.engine.handle_event(ch.EV_KEY, ch.GAMEPAD_BUTTON_TO_CODE["GUIDE"], 1)
        self._press_dpad(ch.ABS_HAT0X, 1)
        self.engine.handle_event(ch.EV_KEY, ch.GAMEPAD_BUTTON_TO_CODE["GUIDE"], 0)
        self.assertEqual(self.nav.events, [])
        self.assertEqual(self.engine.current_config["name"], "media-couch")

    def test_nav_emitter_group_routes_mouse_and_keyboard_separately(self) -> None:
        kb = ch.NullEmitter("kb")
        mouse = ch.NullEmitter("mouse")
        group = ch.NavEmitterGroup(kb, mouse)
        group.emit(ch.EV_KEY, ch.MOUSE_BUTTON_CODES["BTN_LEFT"], 1)
        group.emit(ch.EV_REL, ch.REL_X, 12)
        group.emit(ch.EV_KEY, ch.KEY_NAME_TO_CODE["KEY_ENTER"], 1)
        self.assertEqual(
            mouse.events,
            [
                (ch.EV_KEY, ch.MOUSE_BUTTON_CODES["BTN_LEFT"], 1),
                (ch.EV_REL, ch.REL_X, 12),
            ],
        )
        self.assertEqual(kb.events, [(ch.EV_KEY, ch.KEY_NAME_TO_CODE["KEY_ENTER"], 1)])


if __name__ == "__main__":
    unittest.main()
