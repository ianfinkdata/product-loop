#!/usr/bin/env python3
"""hw-loop Controller Hub — pure-Python Ubuntu 26.04 Wayland controller tester,
2D profile switcher, virtual gamepad remapper, and desktop/terminal nav daemon.

Zero external dependencies (Python 3.9+ standard library only).
Reads Linux evdev events directly from /dev/input/event* and injects virtual
mouse/keyboard or remapped gamepad events via /dev/uinput.
"""

from __future__ import annotations

import argparse
import fcntl
import json
import math
import os
import pathlib
import select
import signal
import struct
import subprocess
import sys
import tempfile
import time
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Set, Tuple

# ---------------------------------------------------------------------------
# Import shared hw-loop Device Registry (sibling feature)
# ---------------------------------------------------------------------------

_THIS_DIR = pathlib.Path(__file__).resolve().parent
_HW_LOOP_ROOT = _THIS_DIR.parent.parent.parent
_DEVICE_REGISTRY_DIR = _HW_LOOP_ROOT / "feat" / "device-registry" / "delivery"
_DEFAULT_TEMPLATE_PATH = _HW_LOOP_ROOT / "shared" / "controller_profiles.example.json"

if str(_DEVICE_REGISTRY_DIR) not in sys.path:
    sys.path.insert(0, str(_DEVICE_REGISTRY_DIR))

try:
    import device_registry  # type: ignore
except ImportError:  # pragma: no cover - fallback if run standalone
    device_registry = None  # type: ignore

# ---------------------------------------------------------------------------
# Linux evdev & uinput ABI constants (64-bit Linux / Ubuntu 26.04)
# ---------------------------------------------------------------------------

INPUT_EVENT_STRUCT = struct.Struct("llHHi")  # tv_sec, tv_usec, type, code, value
INPUT_ABSINFO_STRUCT = struct.Struct("6i")  # value, min, max, fuzz, flat, resolution
UINPUT_SETUP_STRUCT = struct.Struct("HHHH80sI")  # bustype, vendor, product, version, name, ff_max
UINPUT_ABS_SETUP_STRUCT = struct.Struct("H2x6i")  # code, pad(2), input_absinfo

EVIOCGRAB = 0x40044590
EVIOCGABS_BASE = 0x80184540

UI_SET_EVBIT = 0x40045564
UI_SET_KEYBIT = 0x40045565
UI_SET_RELBIT = 0x40045566
UI_SET_ABSBIT = 0x40045567
UI_DEV_CREATE = 0x5501
UI_DEV_DESTROY = 0x5502
UI_DEV_SETUP = 0x405C5503
UI_ABS_SETUP = 0x401C5504

BUS_VIRTUAL = 0x06
BUS_USB = 0x03

EV_SYN = 0x00
EV_KEY = 0x01
EV_REL = 0x02
EV_ABS = 0x03
SYN_REPORT = 0

REL_X = 0x00
REL_Y = 0x01
REL_WHEEL = 0x08

ABS_X = 0x00
ABS_Y = 0x01
ABS_Z = 0x02
ABS_RX = 0x03
ABS_RY = 0x04
ABS_RZ = 0x05
ABS_HAT0X = 0x10
ABS_HAT0Y = 0x11

# Standard Xbox One / xpad logical button names -> Linux evdev key codes
GAMEPAD_BUTTON_TO_CODE: Dict[str, int] = {
    "A": 304,          # BTN_SOUTH / BTN_A
    "B": 305,          # BTN_EAST / BTN_B
    "X": 307,          # BTN_NORTH / BTN_X (xpad physical X)
    "Y": 308,          # BTN_WEST / BTN_Y (xpad physical Y)
    "LB": 310,         # BTN_TL
    "RB": 311,         # BTN_TR
    "SELECT": 314,     # BTN_SELECT (View)
    "START": 315,      # BTN_START (Menu)
    "GUIDE": 316,      # BTN_MODE (Xbox button)
    "L3": 317,         # BTN_THUMBL
    "R3": 318,         # BTN_THUMBR
    # Also accept raw evdev aliases
    "BTN_SOUTH": 304,
    "BTN_A": 304,
    "BTN_EAST": 305,
    "BTN_B": 305,
    "BTN_NORTH": 307,
    "BTN_X": 307,
    "BTN_WEST": 308,
    "BTN_Y": 308,
    "BTN_TL": 310,
    "BTN_TR": 311,
    "BTN_SELECT": 314,
    "BTN_START": 315,
    "BTN_MODE": 316,
    "BTN_THUMBL": 317,
    "BTN_THUMBR": 318,
}

CODE_TO_GAMEPAD_BUTTON: Dict[int, str] = {
    304: "A",
    305: "B",
    307: "X",
    308: "Y",
    310: "LB",
    311: "RB",
    314: "SELECT",
    315: "START",
    316: "GUIDE",
    317: "L3",
    318: "R3",
}

CODE_TO_AXIS_NAME: Dict[int, str] = {
    ABS_X: "LX",
    ABS_Y: "LY",
    ABS_Z: "LT",
    ABS_RX: "RX",
    ABS_RY: "RY",
    ABS_RZ: "RT",
    ABS_HAT0X: "DPAD_X",
    ABS_HAT0Y: "DPAD_Y",
}

MOUSE_BUTTON_CODES: Dict[str, int] = {
    "BTN_LEFT": 0x110,
    "BTN_RIGHT": 0x111,
    "BTN_MIDDLE": 0x112,
}

KEY_NAME_TO_CODE: Dict[str, int] = {
    "KEY_ESC": 1,
    "KEY_1": 2,
    "KEY_2": 3,
    "KEY_3": 4,
    "KEY_4": 5,
    "KEY_5": 6,
    "KEY_6": 7,
    "KEY_7": 8,
    "KEY_8": 9,
    "KEY_9": 10,
    "KEY_0": 11,
    "KEY_MINUS": 12,
    "KEY_EQUAL": 13,
    "KEY_BACKSPACE": 14,
    "KEY_TAB": 15,
    "KEY_Q": 16,
    "KEY_W": 17,
    "KEY_E": 18,
    "KEY_R": 19,
    "KEY_T": 20,
    "KEY_Y": 21,
    "KEY_U": 22,
    "KEY_I": 23,
    "KEY_O": 24,
    "KEY_P": 25,
    "KEY_LEFTBRACE": 26,
    "KEY_RIGHTBRACE": 27,
    "KEY_ENTER": 28,
    "KEY_LEFTCTRL": 29,
    "KEY_A": 30,
    "KEY_S": 31,
    "KEY_D": 32,
    "KEY_F": 33,
    "KEY_G": 34,
    "KEY_H": 35,
    "KEY_J": 36,
    "KEY_K": 37,
    "KEY_L": 38,
    "KEY_SEMICOLON": 39,
    "KEY_APOSTROPHE": 40,
    "KEY_GRAVE": 41,
    "KEY_LEFTSHIFT": 42,
    "KEY_BACKSLASH": 43,
    "KEY_Z": 44,
    "KEY_X": 45,
    "KEY_C": 46,
    "KEY_V": 47,
    "KEY_B": 48,
    "KEY_N": 49,
    "KEY_M": 50,
    "KEY_COMMA": 51,
    "KEY_DOT": 52,
    "KEY_SLASH": 53,
    "KEY_RIGHTSHIFT": 54,
    "KEY_LEFTALT": 56,
    "KEY_SPACE": 57,
    "KEY_CAPSLOCK": 58,
    "KEY_F1": 59,
    "KEY_F2": 60,
    "KEY_F3": 61,
    "KEY_F4": 62,
    "KEY_F5": 63,
    "KEY_F6": 64,
    "KEY_F7": 65,
    "KEY_F8": 66,
    "KEY_F9": 67,
    "KEY_F10": 68,
    "KEY_F11": 87,
    "KEY_F12": 88,
    "KEY_RIGHTCTRL": 97,
    "KEY_RIGHTALT": 100,
    "KEY_HOME": 102,
    "KEY_UP": 103,
    "KEY_PAGEUP": 104,
    "KEY_LEFT": 105,
    "KEY_RIGHT": 106,
    "KEY_END": 107,
    "KEY_DOWN": 108,
    "KEY_PAGEDOWN": 109,
    "KEY_INSERT": 110,
    "KEY_DELETE": 111,
    "KEY_MUTE": 113,
    "KEY_VOLUMEDOWN": 114,
    "KEY_VOLUMEUP": 115,
    "KEY_LEFTMETA": 125,
    "KEY_RIGHTMETA": 126,
    "KEY_NEXTSONG": 163,
    "KEY_PLAYPAUSE": 164,
    "KEY_PREVIOUSSONG": 165,
    "KEY_MICMUTE": 248,
}

ALLOWLISTED_ACTIONS = frozenset({"toggle_osk", "toggle_hud", "toggle_mic_mute", "notify"})
DEFAULT_SUBPROCESS_TIMEOUT = 3.0
_UI_HELPER_PATH = _THIS_DIR / "controller_hub_ui.py"

# US-QWERTY ASCII -> (KEY_NAME, needs_shift) for uinput OSK text injection
CHAR_TO_KEY: Dict[str, Tuple[str, bool]] = {
    "a": ("KEY_A", False), "b": ("KEY_B", False), "c": ("KEY_C", False), "d": ("KEY_D", False),
    "e": ("KEY_E", False), "f": ("KEY_F", False), "g": ("KEY_G", False), "h": ("KEY_H", False),
    "i": ("KEY_I", False), "j": ("KEY_J", False), "k": ("KEY_K", False), "l": ("KEY_L", False),
    "m": ("KEY_M", False), "n": ("KEY_N", False), "o": ("KEY_O", False), "p": ("KEY_P", False),
    "q": ("KEY_Q", False), "r": ("KEY_R", False), "s": ("KEY_S", False), "t": ("KEY_T", False),
    "u": ("KEY_U", False), "v": ("KEY_V", False), "w": ("KEY_W", False), "x": ("KEY_X", False),
    "y": ("KEY_Y", False), "z": ("KEY_Z", False),
    "A": ("KEY_A", True), "B": ("KEY_B", True), "C": ("KEY_C", True), "D": ("KEY_D", True),
    "E": ("KEY_E", True), "F": ("KEY_F", True), "G": ("KEY_G", True), "H": ("KEY_H", True),
    "I": ("KEY_I", True), "J": ("KEY_J", True), "K": ("KEY_K", True), "L": ("KEY_L", True),
    "M": ("KEY_M", True), "N": ("KEY_N", True), "O": ("KEY_O", True), "P": ("KEY_P", True),
    "Q": ("KEY_Q", True), "R": ("KEY_R", True), "S": ("KEY_S", True), "T": ("KEY_T", True),
    "U": ("KEY_U", True), "V": ("KEY_V", True), "W": ("KEY_W", True), "X": ("KEY_X", True),
    "Y": ("KEY_Y", True), "Z": ("KEY_Z", True),
    "0": ("KEY_0", False), "1": ("KEY_1", False), "2": ("KEY_2", False), "3": ("KEY_3", False),
    "4": ("KEY_4", False), "5": ("KEY_5", False), "6": ("KEY_6", False), "7": ("KEY_7", False),
    "8": ("KEY_8", False), "9": ("KEY_9", False),
    ")": ("KEY_0", True), "!": ("KEY_1", True), "@": ("KEY_2", True), "#": ("KEY_3", True),
    "$": ("KEY_4", True), "%": ("KEY_5", True), "^": ("KEY_6", True), "&": ("KEY_7", True),
    "*": ("KEY_8", True), "(": ("KEY_9", True),
    " ": ("KEY_SPACE", False), "-": ("KEY_MINUS", False), "_": ("KEY_MINUS", True),
    "=": ("KEY_EQUAL", False), "+": ("KEY_EQUAL", True), "[": ("KEY_LEFTBRACE", False),
    "{": ("KEY_LEFTBRACE", True), "]": ("KEY_RIGHTBRACE", False), "}": ("KEY_RIGHTBRACE", True),
    "\\": ("KEY_BACKSLASH", False), "|": ("KEY_BACKSLASH", True), ";": ("KEY_SEMICOLON", False),
    ":": ("KEY_SEMICOLON", True), "'": ("KEY_APOSTROPHE", False), '"': ("KEY_APOSTROPHE", True),
    "`": ("KEY_GRAVE", False), "~": ("KEY_GRAVE", True), ",": ("KEY_COMMA", False),
    "<": ("KEY_COMMA", True), ".": ("KEY_DOT", False), ">": ("KEY_DOT", True),
    "/": ("KEY_SLASH", False), "?": ("KEY_SLASH", True), "\n": ("KEY_ENTER", False),
    "\t": ("KEY_TAB", False),
}


def type_text_via_emitter(
    nav_emitter: Any,
    text: str,
    *,
    press_enter: bool = False,
    char_delay: float = 0.004,
) -> None:
    """Inject an ASCII string cleanly through the virtual uinput keyboard."""
    shift_code = KEY_NAME_TO_CODE["KEY_LEFTSHIFT"]
    for ch in text:
        spec = CHAR_TO_KEY.get(ch)
        if not spec:
            continue
        key_name, needs_shift = spec
        kcode = KEY_NAME_TO_CODE[key_name]
        if needs_shift:
            nav_emitter.emit(EV_KEY, shift_code, 1, sync=True)
        nav_emitter.emit(EV_KEY, kcode, 1, sync=True)
        nav_emitter.emit(EV_KEY, kcode, 0, sync=True)
        if needs_shift:
            nav_emitter.emit(EV_KEY, shift_code, 0, sync=True)
        if char_delay > 0:
            time.sleep(char_delay)
    if press_enter:
        enter_code = KEY_NAME_TO_CODE["KEY_ENTER"]
        nav_emitter.emit(EV_KEY, enter_code, 1, sync=True)
        nav_emitter.emit(EV_KEY, enter_code, 0, sync=True)


# ---------------------------------------------------------------------------
# Profile Storage Helpers (Local-only 0600 overrides + shared template)
# ---------------------------------------------------------------------------


def default_local_profiles_path() -> pathlib.Path:
    env_override = os.environ.get("HW_LOOP_CONTROLLER_PROFILES", "").strip()
    if env_override:
        return pathlib.Path(env_override).expanduser()
    xdg = os.environ.get("XDG_CONFIG_HOME", "").strip()
    base = pathlib.Path(xdg).expanduser() if xdg else (pathlib.Path.home() / ".config")
    return base / "hw-loop" / "controller_profiles.local.json"


def load_profiles(path: Optional[pathlib.Path] = None) -> Tuple[Dict[str, Any], pathlib.Path]:
    """Load controller profiles from explicit path, local override, or shared template."""
    if path is not None:
        source = path
    else:
        local = default_local_profiles_path()
        source = local if local.is_file() else _DEFAULT_TEMPLATE_PATH

    data = json.loads(source.read_text(encoding="utf-8"))
    validate_profiles_schema(data)
    return data, source


def save_local_profiles(data: Dict[str, Any], path: Optional[pathlib.Path] = None) -> pathlib.Path:
    """Atomically save personal controller profiles with strict 0600 permissions."""
    validate_profiles_schema(data)
    target = path or default_local_profiles_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(target.parent, 0o700)
    except OSError:
        pass

    encoded = json.dumps(data, indent=2) + "\n"
    fd, tmp_name = tempfile.mkstemp(prefix=".controller_profiles.", suffix=".tmp", dir=str(target.parent))
    tmp_path = pathlib.Path(tmp_name)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(encoded)
        os.replace(tmp_path, target)
        os.chmod(target, 0o600)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise
    return target


def validate_profiles_schema(data: Dict[str, Any]) -> None:
    if not isinstance(data, dict):
        raise ValueError("Controller profiles root must be a JSON object.")
    profiles = data.get("profiles")
    if not isinstance(profiles, dict) or not profiles:
        raise ValueError("Controller profiles must define a non-empty 'profiles' object.")
    for pname, pdef in profiles.items():
        if not isinstance(pdef, dict):
            raise ValueError(f"Profile {pname!r} must be an object.")
        if pdef.get("kind") not in ("desktop_nav", "gamepad"):
            raise ValueError(f"Profile {pname!r} has invalid kind {pdef.get('kind')!r}.")
        configs = pdef.get("configs")
        if not isinstance(configs, list) or not configs:
            raise ValueError(f"Profile {pname!r} must have a non-empty 'configs' list.")
        for cfg in configs:
            if not isinstance(cfg, dict) or not cfg.get("name"):
                raise ValueError(f"Every config in profile {pname!r} must have a 'name'.")
            _validate_bindings_allowlist(cfg)


def _validate_bindings_allowlist(cfg: Dict[str, Any]) -> None:
    def check_binding(binding: Any) -> None:
        if not isinstance(binding, dict):
            return
        if binding.get("type") == "action":
            action_name = binding.get("name")
            if action_name not in ALLOWLISTED_ACTIONS:
                raise ValueError(
                    f"Action {action_name!r} is not allowlisted. Allowed: {sorted(ALLOWLISTED_ACTIONS)}"
                )

    for section in ("buttons", "dpad"):
        for binding in (cfg.get(section) or {}).values():
            check_binding(binding)
    for trig in (cfg.get("triggers") or {}).values():
        if isinstance(trig, dict):
            check_binding(trig.get("binding"))
    for chord in cfg.get("chords") or []:
        if isinstance(chord, dict):
            check_binding(chord.get("binding"))


# ---------------------------------------------------------------------------
# Strict Allowlisted OS Actions (shell=False, timeouts enforced)
# ---------------------------------------------------------------------------


def run_os_action(
    action_name: str,
    *,
    message: str = "",
    runner: Optional[Callable[[Sequence[str]], Tuple[int, str]]] = None,
) -> str:
    """Execute one of the strictly allowlisted OS actions without shell=True."""
    if action_name not in ALLOWLISTED_ACTIONS:
        raise ValueError(f"Refused non-allowlisted OS action: {action_name!r}")

    def _exec(cmd: Sequence[str]) -> Tuple[int, str]:
        if runner is not None:
            return runner(cmd)
        try:
            proc = subprocess.run(
                list(cmd),
                capture_output=True,
                text=True,
                timeout=DEFAULT_SUBPROCESS_TIMEOUT,
                check=False,
                shell=False,
            )
            return proc.returncode, (proc.stdout or proc.stderr or "").strip()
        except (OSError, subprocess.SubprocessError) as exc:
            return 1, str(exc)

    if action_name == "toggle_osk":
        rc, out = _exec(
            ["gsettings", "get", "org.gnome.desktop.a11y.applications", "screen-keyboard-enabled"]
        )
        currently_on = rc == 0 and out.strip().lower() == "true"
        new_state = "false" if currently_on else "true"
        _exec(
            ["gsettings", "set", "org.gnome.desktop.a11y.applications", "screen-keyboard-enabled", new_state]
        )
        return f"osk:{new_state}"

    if action_name == "toggle_mic_mute":
        rc, out = _exec(["wpctl", "set-mute", "@DEFAULT_AUDIO_SOURCE@", "toggle"])
        if rc != 0:
            _exec(["pactl", "set-source-mute", "@DEFAULT_SOURCE@", "toggle"])
        return "mic_mute:toggled"

    if action_name == "toggle_hud":
        return "hud:handled_by_ui_manager"

    if action_name == "notify":
        text = message.strip() or "Controller Hub mode updated"
        _exec(
            [
                "notify-send",
                "-a",
                "Controller Hub",
                "-t",
                "1600",
                "Controller Hub",
                text,
            ]
        )
        return f"notify:{text}"

    return "noop"  # pragma: no cover


# ---------------------------------------------------------------------------
# Virtual uinput Devices (Pure Python stdlib ioctl)
# ---------------------------------------------------------------------------


class VirtualUInputDevice:
    """Minimal Linux /dev/uinput writer using pure Python stdlib."""

    def __init__(
        self,
        name: str,
        *,
        keys: Iterable[int] = (),
        rels: Iterable[int] = (),
        abs_axes: Optional[Dict[int, Tuple[int, int, int, int]]] = None,
        bustype: int = BUS_VIRTUAL,
        vendor: int = 0x1D6B,
        product: int = 0x0104,
        version: int = 1,
    ) -> None:
        self.name = name
        self._fd: Optional[int] = None
        fd = os.open("/dev/uinput", os.O_WRONLY | os.O_NONBLOCK)
        try:
            key_list = sorted(set(keys))
            rel_list = sorted(set(rels))
            abs_map = abs_axes or {}

            if key_list:
                fcntl.ioctl(fd, UI_SET_EVBIT, EV_KEY)
                for code in key_list:
                    fcntl.ioctl(fd, UI_SET_KEYBIT, code)
            if rel_list:
                fcntl.ioctl(fd, UI_SET_EVBIT, EV_REL)
                for code in rel_list:
                    fcntl.ioctl(fd, UI_SET_RELBIT, code)
            if abs_map:
                fcntl.ioctl(fd, UI_SET_EVBIT, EV_ABS)
                for code, (amin, amax, fuzz, flat) in abs_map.items():
                    fcntl.ioctl(fd, UI_SET_ABSBIT, code)
                    setup_abs = UINPUT_ABS_SETUP_STRUCT.pack(code, 0, amin, amax, fuzz, flat, 0)
                    fcntl.ioctl(fd, UI_ABS_SETUP, setup_abs)

            raw_name = name.encode("utf-8")[:79]
            setup_dev = UINPUT_SETUP_STRUCT.pack(bustype, vendor, product, version, raw_name, 0)
            fcntl.ioctl(fd, UI_DEV_SETUP, setup_dev)
            fcntl.ioctl(fd, UI_DEV_CREATE)
            self._fd = fd
        except Exception:
            os.close(fd)
            raise

    def emit(self, ev_type: int, code: int, value: int, sync: bool = True) -> None:
        if self._fd is None:
            return
        payload = INPUT_EVENT_STRUCT.pack(0, 0, ev_type, code, int(value))
        if sync:
            payload += INPUT_EVENT_STRUCT.pack(0, 0, EV_SYN, SYN_REPORT, 0)
        os.write(self._fd, payload)

    def sync(self) -> None:
        if self._fd is None:
            return
        os.write(self._fd, INPUT_EVENT_STRUCT.pack(0, 0, EV_SYN, SYN_REPORT, 0))

    def close(self) -> None:
        if self._fd is not None:
            try:
                fcntl.ioctl(self._fd, UI_DEV_DESTROY)
            except OSError:
                pass
            try:
                os.close(self._fd)
            except OSError:
                pass
            self._fd = None


class NullEmitter:
    """Recording emitter for --dry-run mode and offline unit tests."""

    def __init__(self, label: str = "null") -> None:
        self.label = label
        self.events: List[Tuple[int, int, int]] = []

    def emit(self, ev_type: int, code: int, value: int, sync: bool = True) -> None:
        self.events.append((ev_type, code, int(value)))

    def sync(self) -> None:
        pass

    def close(self) -> None:
        pass


class NavEmitterGroup:
    """Routes mouse events to a dedicated uinput mouse and keys to a dedicated uinput keyboard.

    Splitting mouse and keyboard into separate uinput devices avoids libinput
    misclassification quirks on GNOME Wayland.
    """

    def __init__(self, keyboard_dev: Any, mouse_dev: Any) -> None:
        self.keyboard = keyboard_dev
        self.mouse = mouse_dev
        self._mouse_codes = frozenset(MOUSE_BUTTON_CODES.values())
        self._dirty_kb = False
        self._dirty_mouse = False

    def emit(self, ev_type: int, code: int, value: int, sync: bool = True) -> None:
        is_mouse = ev_type == EV_REL or (ev_type == EV_KEY and code in self._mouse_codes)
        if is_mouse:
            self.mouse.emit(ev_type, code, value, sync=sync)
            self._dirty_mouse = not sync
        else:
            self.keyboard.emit(ev_type, code, value, sync=sync)
            self._dirty_kb = not sync

    def sync(self) -> None:
        if self._dirty_mouse:
            self.mouse.sync()
            self._dirty_mouse = False
        if self._dirty_kb:
            self.keyboard.sync()
            self._dirty_kb = False

    def close(self) -> None:
        self.mouse.close()
        self.keyboard.close()


def create_virtual_devices(
    abs_ranges: Dict[int, Tuple[int, int, int, int]],
    *,
    dry_run: bool = False,
) -> Tuple[Any, Any]:
    """Create (nav_emitter, gamepad_emitter) virtual uinput devices."""
    if dry_run:
        return NullEmitter("nav"), NullEmitter("gamepad")

    kb_dev = VirtualUInputDevice(
        "Controller Hub Virtual Keyboard",
        keys=list(KEY_NAME_TO_CODE.values()),
    )
    mouse_dev = VirtualUInputDevice(
        "Controller Hub Virtual Mouse",
        keys=list(MOUSE_BUTTON_CODES.values()),
        rels=(REL_X, REL_Y, REL_WHEEL),
    )
    nav_dev = NavEmitterGroup(kb_dev, mouse_dev)

    gp_keys = sorted(set(CODE_TO_GAMEPAD_BUTTON.keys()))
    gp_dev = VirtualUInputDevice(
        "Controller Hub Virtual Gamepad",
        keys=gp_keys,
        abs_axes=abs_ranges,
        bustype=BUS_USB,
        vendor=0x045E,
        product=0x028E,
        version=0x0110,
    )
    return nav_dev, gp_dev


# ---------------------------------------------------------------------------
# 2D Mode/Config Engine (Pure State Machine — 100% Unit-Testable)
# ---------------------------------------------------------------------------


class ControllerHubEngine:
    """Processes raw evdev events and routes them via the 2D profile matrix."""

    def __init__(
        self,
        profiles_data: Dict[str, Any],
        nav_emitter: Any,
        gamepad_emitter: Any,
        *,
        action_handler: Optional[Callable[[str, str], str]] = None,
        abs_ranges: Optional[Dict[int, Tuple[int, int]]] = None,
        initial_profile: Optional[str] = None,
        initial_config: Optional[str] = None,
        now_fn: Callable[[], float] = time.monotonic,
    ) -> None:
        validate_profiles_schema(profiles_data)
        self.data = profiles_data
        self.nav = nav_emitter
        self.gamepad = gamepad_emitter
        self.action_handler = action_handler or (lambda name, msg: run_os_action(name, message=msg))
        self.now_fn = now_fn

        self.abs_ranges: Dict[int, Tuple[int, int]] = {
            ABS_X: (-32768, 32767),
            ABS_Y: (-32768, 32767),
            ABS_RX: (-32768, 32767),
            ABS_RY: (-32768, 32767),
            ABS_Z: (0, 1023),
            ABS_RZ: (0, 1023),
            ABS_HAT0X: (-1, 1),
            ABS_HAT0Y: (-1, 1),
        }
        if abs_ranges:
            self.abs_ranges.update(abs_ranges)

        ms = profiles_data.get("mode_switch") or {}
        mod_name = ms.get("modifier", "BTN_MODE")
        self.modifier_code: Optional[int] = (
            GAMEPAD_BUTTON_TO_CODE.get(str(mod_name).upper()) if mod_name else None
        )
        self.up_profile: str = str(ms.get("up_profile", "navigation"))
        self.down_profile: str = str(ms.get("down_profile", "gamepad"))
        self.notify_enabled: bool = bool(ms.get("notify", True))

        # Remember active sub-config index per main profile
        self.config_indices: Dict[str, int] = {}
        for pname, pdef in self.data["profiles"].items():
            default_cfg = pdef.get("default_config")
            idx = 0
            for i, cfg in enumerate(pdef["configs"]):
                if cfg["name"] == default_cfg:
                    idx = i
                    break
            self.config_indices[pname] = idx

        default_prof = initial_profile or self.data.get("default_profile") or next(iter(self.data["profiles"]))
        if default_prof not in self.data["profiles"]:
            raise ValueError(f"Unknown initial profile: {default_prof!r}")
        self.active_profile: str = default_prof

        if initial_config:
            self.select_config(self.active_profile, initial_config)

        # Live hardware state
        self.pressed_buttons: Set[str] = set()
        self.axis_values: Dict[int, int] = {}
        self.modifier_held: bool = False
        self.modifier_used_for_switch: bool = False

        # Active outputs (tracked for clean release on mode switch)
        self._held_nav_keys: Set[int] = set()
        self._held_gamepad_buttons: Set[int] = set()
        self._trigger_pressed: Dict[str, bool] = {"LT": False, "RT": False}
        self._active_chords: Set[Tuple[str, ...]] = set()

        # Left-stick -> arrow key repeat state
        self._arrow_held: Dict[int, float] = {}  # key_code -> next_repeat_time
        self._mouse_remainder_x: float = 0.0
        self._mouse_remainder_y: float = 0.0

    # --- Profile / Config Management ---

    @property
    def current_profile_def(self) -> Dict[str, Any]:
        return self.data["profiles"][self.active_profile]

    @property
    def current_config(self) -> Dict[str, Any]:
        pdef = self.current_profile_def
        return pdef["configs"][self.config_indices[self.active_profile]]

    @property
    def active_kind(self) -> str:
        return str(self.current_profile_def["kind"])

    def status_line(self) -> str:
        pdef = self.current_profile_def
        cfg = self.current_config
        return f"{self.active_profile}/{cfg['name']} ({pdef.get('label', self.active_profile)} — {cfg.get('label', cfg['name'])})"

    def select_config(self, profile_name: str, config_name: str) -> None:
        pdef = self.data["profiles"][profile_name]
        for i, cfg in enumerate(pdef["configs"]):
            if cfg["name"] == config_name:
                self.config_indices[profile_name] = i
                return
        raise ValueError(f"Unknown config {config_name!r} in profile {profile_name!r}")

    def switch_profile(self, profile_name: str) -> bool:
        if profile_name not in self.data["profiles"]:
            return False
        if profile_name == self.active_profile:
            self._notify_mode()
            return False
        self.release_all_outputs()
        self.active_profile = profile_name
        self._notify_mode()
        return True

    def cycle_config(self, delta: int) -> None:
        configs = self.current_profile_def["configs"]
        if not configs:
            return
        self.release_all_outputs()
        cur = self.config_indices[self.active_profile]
        self.config_indices[self.active_profile] = (cur + delta) % len(configs)
        self._notify_mode()

    def _notify_mode(self) -> None:
        if self.notify_enabled:
            self.action_handler("notify", self.status_line())

    def release_all_outputs(self) -> None:
        for code in list(self._held_nav_keys):
            self.nav.emit(EV_KEY, code, 0, sync=False)
        if self._held_nav_keys:
            self.nav.sync()
        self._held_nav_keys.clear()
        self._arrow_held.clear()
        self._trigger_pressed = {"LT": False, "RT": False}

        for code in list(self._held_gamepad_buttons):
            self.gamepad.emit(EV_KEY, code, 0, sync=False)
        if self._held_gamepad_buttons:
            self.gamepad.sync()
        self._held_gamepad_buttons.clear()
        self._mouse_remainder_x = 0.0
        self._mouse_remainder_y = 0.0

    # --- Event Ingestion ---

    def handle_event(self, ev_type: int, code: int, value: int) -> None:
        if ev_type == EV_KEY:
            self._handle_key_event(code, value)
        elif ev_type == EV_ABS:
            self._handle_abs_event(code, value)

    def _handle_key_event(self, code: int, value: int) -> None:
        if value == 2:
            # Ignore kernel key auto-repeat on gamepad buttons
            return

        # Track mode-switch modifier (e.g. Guide / BTN_MODE)
        if self.modifier_code is not None and code == self.modifier_code:
            if value == 1:
                self.modifier_held = True
                self.modifier_used_for_switch = False
            else:
                was_used = self.modifier_used_for_switch
                self.modifier_held = False
                self.modifier_used_for_switch = False
                # If Guide was tapped alone without switching modes:
                if not was_used:
                    if self.active_kind == "gamepad":
                        self.gamepad.emit(EV_KEY, code, 1, sync=True)
                        self.gamepad.emit(EV_KEY, code, 0, sync=True)
                    else:
                        btn_label = CODE_TO_GAMEPAD_BUTTON.get(code, "GUIDE")
                        binding = (self.current_config.get("buttons") or {}).get(btn_label)
                        if binding:
                            self._apply_nav_binding(binding, pressed=True)
                            self._apply_nav_binding(binding, pressed=False)
            return

        btn_name = CODE_TO_GAMEPAD_BUTTON.get(code)
        if btn_name:
            if value == 1:
                self.pressed_buttons.add(btn_name)
            else:
                self.pressed_buttons.discard(btn_name)

        # Check chords first (e.g. L3 + R3 -> toggle_mic_mute)
        if self._check_chords(value):
            return

        if self.active_kind == "gamepad":
            self._route_gamepad_button(code, btn_name, value)
        else:
            if btn_name:
                binding = (self.current_config.get("buttons") or {}).get(btn_name)
                if binding:
                    self._apply_nav_binding(binding, pressed=(value == 1))

    def _handle_abs_event(self, code: int, value: int) -> None:
        prev = self.axis_values.get(code, 0)
        self.axis_values[code] = value

        # 2D D-Pad Mode Switcher when modifier is held (or when modifier is None)
        if code in (ABS_HAT0X, ABS_HAT0Y) and (self.modifier_held or self.modifier_code is None):
            if value != 0 and prev == 0:
                self.modifier_used_for_switch = True
                if code == ABS_HAT0Y and value < 0:
                    self.switch_profile(self.up_profile)
                elif code == ABS_HAT0Y and value > 0:
                    self.switch_profile(self.down_profile)
                elif code == ABS_HAT0X and value < 0:
                    self.cycle_config(-1)
                elif code == ABS_HAT0X and value > 0:
                    self.cycle_config(+1)
            return

        if self.active_kind == "gamepad":
            self.gamepad.emit(EV_ABS, code, value, sync=True)
            return

        # Desktop Navigation mode
        if code == ABS_HAT0Y:
            self._handle_nav_dpad("UP" if value < 0 else "DOWN" if value > 0 else None, prev_dir="UP" if prev < 0 else "DOWN" if prev > 0 else None)
        elif code == ABS_HAT0X:
            self._handle_nav_dpad("LEFT" if value < 0 else "RIGHT" if value > 0 else None, prev_dir="LEFT" if prev < 0 else "RIGHT" if prev > 0 else None)
        elif code in (ABS_Z, ABS_RZ):
            trig_name = "LT" if code == ABS_Z else "RT"
            self._handle_nav_trigger(trig_name, value)

    def _handle_nav_dpad(self, cur_dir: Optional[str], prev_dir: Optional[str]) -> None:
        dpad_cfg = self.current_config.get("dpad") or {}
        if prev_dir and prev_dir != cur_dir:
            prev_binding = dpad_cfg.get(prev_dir)
            if prev_binding:
                self._apply_nav_binding(prev_binding, pressed=False)
        if cur_dir and cur_dir != prev_dir:
            cur_binding = dpad_cfg.get(cur_dir)
            if cur_binding:
                self._apply_nav_binding(cur_binding, pressed=True)

    def _handle_nav_trigger(self, trig_name: str, raw_value: int) -> None:
        trig_cfg = (self.current_config.get("triggers") or {}).get(trig_name)
        if not trig_cfg:
            return
        norm = self._normalize_trigger(ABS_Z if trig_name == "LT" else ABS_RZ, raw_value)
        threshold = float(trig_cfg.get("threshold", 0.5))
        is_down = norm >= threshold
        was_down = self._trigger_pressed.get(trig_name, False)
        if is_down != was_down:
            self._trigger_pressed[trig_name] = is_down
            binding = trig_cfg.get("binding")
            if binding:
                self._apply_nav_binding(binding, pressed=is_down)

    def _check_chords(self, value: int) -> bool:
        chords = self.current_config.get("chords") or []
        matched_any = False
        for chord in chords:
            req = tuple(sorted(str(b).upper() for b in chord.get("buttons") or []))
            if not req:
                continue
            is_active = all(b in self.pressed_buttons for b in req)
            was_active = req in self._active_chords
            if is_active and not was_active:
                self._active_chords.add(req)
                binding = chord.get("binding")
                if binding:
                    self._apply_nav_binding(binding, pressed=True)
                matched_any = True
            elif not is_active and was_active:
                self._active_chords.discard(req)
                binding = chord.get("binding")
                if binding:
                    self._apply_nav_binding(binding, pressed=False)
        return matched_any and value == 1

    def _route_gamepad_button(self, code: int, btn_name: Optional[str], value: int) -> None:
        remap = self.current_config.get("button_remap") or {}
        out_code = code
        if btn_name and btn_name in remap:
            target_name = str(remap[btn_name]).upper()
            out_code = GAMEPAD_BUTTON_TO_CODE.get(target_name, code)
        if value == 1:
            self._held_gamepad_buttons.add(out_code)
        else:
            self._held_gamepad_buttons.discard(out_code)
        self.gamepad.emit(EV_KEY, out_code, value, sync=True)

    def _apply_nav_binding(self, binding: Dict[str, Any], *, pressed: bool) -> None:
        btype = binding.get("type")
        if btype == "mouse_button":
            code = MOUSE_BUTTON_CODES.get(str(binding.get("code", "")).upper())
            if code is not None:
                self._emit_nav_key(code, pressed)
        elif btype == "mouse_wheel":
            if pressed:
                delta = int(binding.get("delta", 1))
                self.nav.emit(EV_REL, REL_WHEEL, delta, sync=True)
        elif btype == "key":
            keys = binding.get("keys") or []
            codes = [KEY_NAME_TO_CODE[k.upper()] for k in keys if k.upper() in KEY_NAME_TO_CODE]
            if not codes:
                return
            if pressed:
                for kcode in codes:
                    self._emit_nav_key(kcode, True, sync=False)
                self.nav.sync()
            else:
                for kcode in reversed(codes):
                    self._emit_nav_key(kcode, False, sync=False)
                self.nav.sync()
        elif btype == "action":
            if pressed:
                name = str(binding.get("name", ""))
                self.action_handler(name, "")

    def _emit_nav_key(self, code: int, pressed: bool, sync: bool = True) -> None:
        if pressed:
            self._held_nav_keys.add(code)
            self.nav.emit(EV_KEY, code, 1, sync=sync)
        else:
            self._held_nav_keys.discard(code)
            self.nav.emit(EV_KEY, code, 0, sync=sync)

    # --- Periodic Tick (Mouse movement + Left-stick arrow repeat) ---

    def tick(self) -> None:
        """Advance continuous Desktop Nav behaviors (call at ~60–100 Hz)."""
        if self.active_kind != "desktop_nav":
            return
        self._tick_mouse()
        self._tick_arrow_stick()

    def _normalize_stick(self, axis_code: int) -> float:
        raw = self.axis_values.get(axis_code, 0)
        amin, amax = self.abs_ranges.get(axis_code, (-32768, 32767))
        center = (amin + amax) / 2.0
        half = max((amax - amin) / 2.0, 1.0)
        val = (raw - center) / half
        return max(-1.0, min(1.0, val))

    def _normalize_trigger(self, axis_code: int, raw: Optional[int] = None) -> float:
        val = self.axis_values.get(axis_code, 0) if raw is None else raw
        amin, amax = self.abs_ranges.get(axis_code, (0, 1023))
        span = max(amax - amin, 1)
        return max(0.0, min(1.0, (val - amin) / span))

    def _tick_mouse(self) -> None:
        mcfg = self.current_config.get("mouse")
        if not mcfg:
            return
        stick = str(mcfg.get("stick", "right")).lower()
        ax_x, ax_y = (ABS_RX, ABS_RY) if stick == "right" else (ABS_X, ABS_Y)
        nx = self._normalize_stick(ax_x)
        ny = self._normalize_stick(ax_y)
        deadzone = float(mcfg.get("deadzone", 0.16))
        mag = math.hypot(nx, ny)
        if mag <= deadzone:
            self._mouse_remainder_x = 0.0
            self._mouse_remainder_y = 0.0
            return

        scaled = min(1.0, (mag - deadzone) / max(1.0 - deadzone, 1e-6))
        curve = float(mcfg.get("curve", 2.0))
        speed = float(mcfg.get("max_speed", 22.0))

        # Precision slow-down when holding configured trigger (default LT)
        prec_trig = str(mcfg.get("precision_trigger", "")).upper()
        if prec_trig in ("LT", "RT"):
            t_code = ABS_Z if prec_trig == "LT" else ABS_RZ
            if self._normalize_trigger(t_code) >= 0.35:
                speed *= float(mcfg.get("precision_scale", 0.35))

        factor = (scaled ** curve) * speed / mag
        dx_f = nx * factor + self._mouse_remainder_x
        dy_f = ny * factor + self._mouse_remainder_y
        dx = int(dx_f)
        dy = int(dy_f)
        self._mouse_remainder_x = dx_f - dx
        self._mouse_remainder_y = dy_f - dy

        if dx != 0:
            self.nav.emit(EV_REL, REL_X, dx, sync=False)
        if dy != 0:
            self.nav.emit(EV_REL, REL_Y, dy, sync=False)
        if dx != 0 or dy != 0:
            self.nav.sync()

    def _tick_arrow_stick(self) -> None:
        acfg = self.current_config.get("arrow_stick")
        if not acfg:
            return
        stick = str(acfg.get("stick", "left")).lower()
        ax_x, ax_y = (ABS_X, ABS_Y) if stick == "left" else (ABS_RX, ABS_RY)
        threshold = float(acfg.get("threshold", 0.45))
        initial_delay = float(acfg.get("initial_delay_ms", 280)) / 1000.0
        repeat_delay = float(acfg.get("repeat_ms", 65)) / 1000.0

        nx = self._normalize_stick(ax_x)
        ny = self._normalize_stick(ax_y)

        desired: Set[int] = set()
        if nx <= -threshold:
            desired.add(KEY_NAME_TO_CODE["KEY_LEFT"])
        elif nx >= threshold:
            desired.add(KEY_NAME_TO_CODE["KEY_RIGHT"])
        if ny <= -threshold:
            desired.add(KEY_NAME_TO_CODE["KEY_UP"])
        elif ny >= threshold:
            desired.add(KEY_NAME_TO_CODE["KEY_DOWN"])

        now = self.now_fn()
        # Release directions no longer pushed
        for kcode in list(self._arrow_held.keys()):
            if kcode not in desired:
                del self._arrow_held[kcode]
                self._emit_nav_key(kcode, False)

        # Press newly pushed directions or repeat held directions
        for kcode in desired:
            if kcode not in self._arrow_held:
                self._emit_nav_key(kcode, True)
                self._arrow_held[kcode] = now + initial_delay
            elif now >= self._arrow_held[kcode]:
                # Pulse release+press for crisp terminal repeat on Wayland
                self.nav.emit(EV_KEY, kcode, 0, sync=True)
                self.nav.emit(EV_KEY, kcode, 1, sync=True)
                self._arrow_held[kcode] = now + repeat_delay


# ---------------------------------------------------------------------------
# Hardware Discovery & evdev Helpers
# ---------------------------------------------------------------------------


def query_abs_ranges(fd: int) -> Dict[int, Tuple[int, int, int, int]]:
    """Query actual min/max/fuzz/flat for standard gamepad axes via EVIOCGABS."""
    defaults: Dict[int, Tuple[int, int, int, int]] = {
        ABS_X: (-32768, 32767, 16, 128),
        ABS_Y: (-32768, 32767, 16, 128),
        ABS_RX: (-32768, 32767, 16, 128),
        ABS_RY: (-32768, 32767, 16, 128),
        ABS_Z: (0, 1023, 0, 0),
        ABS_RZ: (0, 1023, 0, 0),
        ABS_HAT0X: (-1, 1, 0, 0),
        ABS_HAT0Y: (-1, 1, 0, 0),
    }
    result: Dict[int, Tuple[int, int, int, int]] = {}
    for axis, fallback in defaults.items():
        buf = bytearray(INPUT_ABSINFO_STRUCT.size)
        try:
            fcntl.ioctl(fd, EVIOCGABS_BASE + axis, buf)
            _, amin, amax, fuzz, flat, _ = INPUT_ABSINFO_STRUCT.unpack(buf)
            if amax > amin:
                result[axis] = (amin, amax, fuzz, flat)
            else:
                result[axis] = fallback
        except OSError:
            result[axis] = fallback
    return result


def resolve_controller_event_path(
    *,
    alias: Optional[str] = None,
    device: Optional[str] = None,
    registry_path: Optional[pathlib.Path] = None,
) -> Tuple[str, str]:
    """Resolve (event_path, display_name) from --device, --alias, or auto-detect."""
    if device:
        return device, device

    if alias:
        if device_registry is None:
            raise RuntimeError("device_registry module not available; pass --device /dev/input/eventX.")
        resolved = device_registry.resolve_device(alias, path=registry_path)
        if not resolved.get("connected"):
            raise RuntimeError(f"Alias {alias!r} is registered but not currently connected.")
        live = resolved.get("live") or {}
        ev_path = live.get("event_path")
        if not ev_path:
            raise RuntimeError(f"Alias {alias!r} did not resolve to an evdev event_path.")
        return str(ev_path), f"{alias} ({live.get('name', ev_path)})"

    # Auto-detect first connected gamepad
    if device_registry is not None:
        inputs = device_registry.scan_input_devices()
        for dev in inputs:
            if dev.get("is_gamepad") and dev.get("event_path"):
                return str(dev["event_path"]), f"{dev.get('name', 'Gamepad')} ({dev.get('usb_vid_pid', '')})"

    raise RuntimeError("No connected gamepad found. Plug in a controller or pass --device /dev/input/eventX.")


# ---------------------------------------------------------------------------
# CLI Commands
# ---------------------------------------------------------------------------


def cmd_list_devices(args: argparse.Namespace) -> int:
    if device_registry is None:
        print("device_registry module unavailable.", file=sys.stderr)
        return 1
    gamepads = [d for d in device_registry.scan_input_devices() if d.get("is_gamepad")]
    reg = device_registry.load_registry(path=args.registry)
    reg_controllers = {
        k: v for k, v in reg.get("devices", {}).items() if v.get("kind") == "controller_input"
    }
    print(json.dumps({"connected_gamepads": gamepads, "registered_aliases": list(reg_controllers.keys())}, indent=2))
    return 0


def cmd_profiles(args: argparse.Namespace) -> int:
    if args.init_local:
        template_data, _ = load_profiles(_DEFAULT_TEMPLATE_PATH)
        dest = save_local_profiles(template_data, path=args.profiles)
        print(f"Initialized local controller profiles at: {dest} (0600)")
        return 0

    data, source = load_profiles(args.profiles)
    ms = data.get("mode_switch") or {}
    print(f"Source: {source}")
    print(
        f"Mode Switcher: Hold {ms.get('modifier', 'BTN_MODE')} + "
        f"D-Pad Up={ms.get('up_profile')} | Down={ms.get('down_profile')} | Left/Right=cycle configs"
    )
    print("")
    for pname, pdef in data["profiles"].items():
        print(f"[{pname}] {pdef.get('label', pname)} (kind={pdef['kind']}, default={pdef.get('default_config')})")
        for cfg in pdef["configs"]:
            print(f"  - {cfg['name']}: {cfg.get('label', '')}")
    return 0


def cmd_test(args: argparse.Namespace) -> int:
    ev_path, label = resolve_controller_event_path(
        alias=args.alias, device=args.device, registry_path=args.registry
    )
    print(f"Testing {label} on {ev_path} (Ctrl+C to stop)...")
    fd = os.open(ev_path, os.O_RDONLY | os.O_NONBLOCK)
    abs_ranges = query_abs_ranges(fd)
    last_trigger_active: Dict[int, bool] = {ABS_Z: False, ABS_RZ: False}
    stop = False

    def _sig(_signum: int, _frame: Any) -> None:
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, _sig)
    signal.signal(signal.SIGTERM, _sig)
    start = time.monotonic()

    try:
        while not stop:
            if args.duration and (time.monotonic() - start) >= args.duration:
                break
            rlist, _, _ = select.select([fd], [], [], 0.1)
            if not rlist:
                continue
            chunk = os.read(fd, INPUT_EVENT_STRUCT.size * 32)
            for off in range(0, len(chunk), INPUT_EVENT_STRUCT.size):
                _, _, ev_type, code, value = INPUT_EVENT_STRUCT.unpack_from(chunk, off)
                if ev_type == EV_KEY:
                    name = CODE_TO_GAMEPAD_BUTTON.get(code, f"KEY_{code}")
                    state = "DOWN" if value == 1 else "UP" if value == 0 else f"REPEAT({value})"
                    print(f"  BTN  {name:<8} (code={code}) -> {state}")
                elif ev_type == EV_ABS:
                    name = CODE_TO_AXIS_NAME.get(code, f"ABS_{code}")
                    if code in (ABS_HAT0X, ABS_HAT0Y):
                        print(f"  AXIS {name:<8} (code={code}) -> {value}")
                    elif code in (ABS_Z, ABS_RZ):
                        amin, amax = abs_ranges.get(code, (0, 1023))[:2]
                        pct = int(100 * (value - amin) / max(amax - amin, 1))
                        if pct >= 5:
                            last_trigger_active[code] = True
                            print(f"  TRIG {name:<8} (code={code}) -> {value} ({pct}%)")
                        elif last_trigger_active.get(code):
                            last_trigger_active[code] = False
                            print(f"  TRIG {name:<8} (code={code}) -> {value} (0%)")
                    elif abs(value) > 4000:
                        print(f"  AXIS {name:<8} (code={code}) -> {value}")
    finally:
        os.close(fd)
    return 0


class UIPopupManager:
    """Manages optional GTK4 child windows (OSK popup + Settings/Visual Tester HUD)."""

    def __init__(self, nav_emitter: Any) -> None:
        self.nav = nav_emitter
        self.osk_proc: Optional[subprocess.Popen[str]] = None
        self.hud_proc: Optional[subprocess.Popen[str]] = None
        self._last_hud_push: float = 0.0

    def _is_alive(self, proc: Optional[subprocess.Popen[str]]) -> bool:
        return proc is not None and proc.poll() is None

    def _close_proc(self, proc: Optional[subprocess.Popen[str]]) -> None:
        if proc is None:
            return
        try:
            if proc.stdin and not proc.stdin.closed:
                proc.stdin.write(json.dumps({"cmd": "close"}) + "\n")
                proc.stdin.flush()
        except OSError:
            pass
        try:
            proc.wait(timeout=0.5)
        except subprocess.TimeoutExpired:
            proc.terminate()

    def toggle_osk(self) -> str:
        if self._is_alive(self.osk_proc):
            self._close_proc(self.osk_proc)
            self.osk_proc = None
            return "osk:closed"
        self.osk_proc = subprocess.Popen(
            [sys.executable, str(_UI_HELPER_PATH), "--mode", "osk"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            bufsize=1,
            shell=False,
        )
        return "osk:opened"

    def toggle_hud(self, engine: ControllerHubEngine) -> str:
        if self._is_alive(self.hud_proc):
            self._close_proc(self.hud_proc)
            self.hud_proc = None
            return "hud:closed"
        proc = subprocess.Popen(
            [sys.executable, str(_UI_HELPER_PATH), "--mode", "hud"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            bufsize=1,
            shell=False,
        )
        self.hud_proc = proc
        catalog = {
            pname: [c["name"] for c in pdef["configs"]]
            for pname, pdef in engine.data["profiles"].items()
        }
        self._send_to_hud(
            {
                "cmd": "init",
                "catalog": catalog,
                "profile": engine.active_profile,
                "config": engine.current_config["name"],
                "status": engine.status_line(),
            }
        )
        return "hud:opened"

    def _send_to_hud(self, payload: Dict[str, Any]) -> None:
        if not self._is_alive(self.hud_proc) or self.hud_proc is None or self.hud_proc.stdin is None:
            return
        try:
            self.hud_proc.stdin.write(json.dumps(payload) + "\n")
            self.hud_proc.stdin.flush()
        except OSError:
            self.hud_proc = None

    def _drain_stdout(self, proc: Optional[subprocess.Popen[str]]) -> List[Dict[str, Any]]:
        if proc is None or proc.stdout is None:
            return []
        msgs: List[Dict[str, Any]] = []
        fd = proc.stdout.fileno()
        while True:
            rlist, _, _ = select.select([fd], [], [], 0.0)
            if not rlist:
                break
            line = proc.stdout.readline()
            if not line:
                break
            line = line.strip()
            if not line:
                continue
            try:
                msgs.append(json.loads(line))
            except json.JSONDecodeError:
                pass
        return msgs

    def poll(self, engine: ControllerHubEngine) -> None:
        # Handle OSK commands (e.g. Send text -> wait briefly for focus return -> type via uinput)
        if self.osk_proc is not None:
            for msg in self._drain_stdout(self.osk_proc):
                cmd = msg.get("cmd")
                if cmd == "type_text":
                    time.sleep(0.14)
                    type_text_via_emitter(
                        self.nav,
                        str(msg.get("text", "")),
                        press_enter=bool(msg.get("enter", False)),
                    )
                elif cmd == "special_key":
                    time.sleep(0.14)
                    key = str(msg.get("key", ""))
                    if key == "CTRL_C":
                        ctrl = KEY_NAME_TO_CODE["KEY_LEFTCTRL"]
                        kc = KEY_NAME_TO_CODE["KEY_C"]
                        self.nav.emit(EV_KEY, ctrl, 1, sync=True)
                        self.nav.emit(EV_KEY, kc, 1, sync=True)
                        self.nav.emit(EV_KEY, kc, 0, sync=True)
                        self.nav.emit(EV_KEY, ctrl, 0, sync=True)
                    elif key in KEY_NAME_TO_CODE:
                        kc = KEY_NAME_TO_CODE[key]
                        self.nav.emit(EV_KEY, kc, 1, sync=True)
                        self.nav.emit(EV_KEY, kc, 0, sync=True)
            if self.osk_proc.poll() is not None:
                self.osk_proc = None

        # Handle HUD commands & push live state snapshots (~25 Hz)
        if self.hud_proc is not None:
            for msg in self._drain_stdout(self.hud_proc):
                cmd = msg.get("cmd")
                if cmd == "select":
                    prof = str(msg.get("profile", ""))
                    cfg = str(msg.get("config", ""))
                    if prof in engine.data["profiles"]:
                        engine.switch_profile(prof)
                        try:
                            engine.select_config(prof, cfg)
                            engine._notify_mode()
                        except ValueError:
                            pass
                elif cmd == "action":
                    aname = str(msg.get("name", ""))
                    if aname in ALLOWLISTED_ACTIONS:
                        engine.action_handler(aname, "")
            if self.hud_proc.poll() is not None:
                self.hud_proc = None
            else:
                now = time.monotonic()
                if now - self._last_hud_push >= 0.04:
                    self._last_hud_push = now
                    pressed = sorted(engine.pressed_buttons)
                    if engine.modifier_held:
                        pressed.append("GUIDE")
                    hx = engine.axis_values.get(ABS_HAT0X, 0)
                    hy = engine.axis_values.get(ABS_HAT0Y, 0)
                    if hy < 0:
                        pressed.append("DPAD_UP")
                    elif hy > 0:
                        pressed.append("DPAD_DOWN")
                    if hx < 0:
                        pressed.append("DPAD_LEFT")
                    elif hx > 0:
                        pressed.append("DPAD_RIGHT")
                    self._send_to_hud(
                        {
                            "cmd": "state",
                            "profile": engine.active_profile,
                            "config": engine.current_config["name"],
                            "status": engine.status_line(),
                            "buttons": pressed,
                            "lt": round(engine._normalize_trigger(ABS_Z), 3),
                            "rt": round(engine._normalize_trigger(ABS_RZ), 3),
                            "lx": round(engine._normalize_stick(ABS_X), 3),
                            "ly": round(engine._normalize_stick(ABS_Y), 3),
                            "rx": round(engine._normalize_stick(ABS_RX), 3),
                            "ry": round(engine._normalize_stick(ABS_RY), 3),
                        }
                    )

    def close_all(self) -> None:
        self._close_proc(self.osk_proc)
        self._close_proc(self.hud_proc)
        self.osk_proc = None
        self.hud_proc = None


def cmd_run(args: argparse.Namespace) -> int:
    data, source = load_profiles(args.profiles)
    ev_path, label = resolve_controller_event_path(
        alias=args.alias, device=args.device, registry_path=args.registry
    )

    fd = os.open(ev_path, os.O_RDONLY | os.O_NONBLOCK)
    grabbed = False
    nav_dev = None
    gp_dev = None
    ui_mgr: Optional[UIPopupManager] = None

    try:
        abs_full = query_abs_ranges(fd)
        abs_minmax = {k: (v[0], v[1]) for k, v in abs_full.items()}
        nav_dev, gp_dev = create_virtual_devices(abs_full, dry_run=args.dry_run)
        ui_mgr = UIPopupManager(nav_dev)

        if not args.no_grab and not args.dry_run:
            fcntl.ioctl(fd, EVIOCGRAB, 1)
            grabbed = True

        engine_holder: List[ControllerHubEngine] = []

        def dispatch_action(name: str, msg: str) -> str:
            if name == "toggle_osk" and not args.dry_run and ui_mgr is not None:
                return ui_mgr.toggle_osk()
            if name == "toggle_hud" and not args.dry_run and ui_mgr is not None and engine_holder:
                return ui_mgr.toggle_hud(engine_holder[0])
            return run_os_action(name, message=msg)

        engine = ControllerHubEngine(
            data,
            nav_dev,
            gp_dev,
            action_handler=dispatch_action,
            abs_ranges=abs_minmax,
            initial_profile=args.profile,
            initial_config=args.config,
        )
        engine_holder.append(engine)

        print(f"Controller Hub running on {label} ({ev_path})")
        print(f"Profiles: {source}")
        print(f"Active:   {engine.status_line()}")
        print("Switch:   Hold Guide + D-Pad Up (navigation) / Down (gamepad) / Left & Right (configs)")
        print("Shortcuts: LT/RT=Mouse Click | LB=F5 | RB=On-Screen Keyboard | Select=Alt+Tab | Start=Settings/Tester HUD | Guide=Super")
        print("Press Ctrl+C to stop cleanly.")

        stop = False

        def _sig(_signum: int, _frame: Any) -> None:
            nonlocal stop
            stop = True

        signal.signal(signal.SIGINT, _sig)
        signal.signal(signal.SIGTERM, _sig)

        tick_interval = 1.0 / 60.0
        next_tick = time.monotonic() + tick_interval
        start = time.monotonic()

        while not stop:
            if args.duration and (time.monotonic() - start) >= args.duration:
                break
            timeout = max(0.001, next_tick - time.monotonic())
            rlist, _, _ = select.select([fd], [], [], timeout)
            if rlist:
                try:
                    chunk = os.read(fd, INPUT_EVENT_STRUCT.size * 64)
                except BlockingIOError:
                    chunk = b""
                for off in range(0, len(chunk), INPUT_EVENT_STRUCT.size):
                    _, _, ev_type, code, value = INPUT_EVENT_STRUCT.unpack_from(chunk, off)
                    engine.handle_event(ev_type, code, value)

            now = time.monotonic()
            if now >= next_tick:
                engine.tick()
                if ui_mgr is not None:
                    ui_mgr.poll(engine)
                next_tick = now + tick_interval

        engine.release_all_outputs()
    finally:
        if ui_mgr is not None:
            ui_mgr.close_all()
        if grabbed:
            try:
                fcntl.ioctl(fd, EVIOCGRAB, 0)
            except OSError:
                pass
        os.close(fd)
        if nav_dev is not None:
            nav_dev.close()
        if gp_dev is not None:
            gp_dev.close()

    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="controller-hub",
        description="hw-loop Controller Hub — live tester, 2D D-Pad profile switcher, and Wayland uinput daemon.",
    )
    parser.add_argument("--registry", type=pathlib.Path, default=None, help="Override device_registry path.")
    parser.add_argument("--profiles", type=pathlib.Path, default=None, help="Override controller profiles JSON path.")

    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list-devices", help="List connected gamepads and registered controller aliases.")

    p_prof = sub.add_parser("profiles", help="Inspect profiles or initialize local editable copy.")
    p_prof.add_argument("--init-local", action="store_true", help="Copy default template to ~/.config/hw-loop/controller_profiles.local.json (0600).")

    p_test = sub.add_parser("test", help="Live CLI controller tester (read-only, no grab).")
    p_test.add_argument("--alias", help="Logical alias from hw-loop device registry.")
    p_test.add_argument("--device", help="Explicit /dev/input/eventX path.")
    p_test.add_argument("--duration", type=float, default=0.0, help="Optional auto-exit duration in seconds.")

    p_run = sub.add_parser("run", help="Run the live Controller Hub daemon.")
    p_run.add_argument("--alias", help="Logical alias from hw-loop device registry.")
    p_run.add_argument("--device", help="Explicit /dev/input/eventX path.")
    p_run.add_argument("--profile", help="Starting main profile (e.g. navigation or gamepad).")
    p_run.add_argument("--config", help="Starting sub-config within the profile (e.g. default-terminal, xbox, nintendo).")
    p_run.add_argument("--no-grab", action="store_true", help="Do not EVIOCGRAB the physical controller.")
    p_run.add_argument("--dry-run", action="store_true", help="Do not open /dev/uinput or grab hardware (safe smoke test).")
    p_run.add_argument("--duration", type=float, default=0.0, help="Optional auto-exit duration in seconds.")

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "list-devices":
        return cmd_list_devices(args)
    if args.command == "profiles":
        return cmd_profiles(args)
    if args.command == "test":
        return cmd_test(args)
    if args.command == "run":
        return cmd_run(args)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
