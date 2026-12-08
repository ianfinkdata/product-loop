#!/usr/bin/env python3
"""Native GTK4 / Libadwaita UI windows for hw-loop Controller Hub:
  --mode osk : Instant On-Screen Keyboard popup (sends text back over stdout JSON-lines)
  --mode hud : Settings Menu + Live Visual Controller Input Tester (reads live state over stdin)

Communicates strictly with parent controller_hub.py over stdin/stdout JSON-lines
(no sockets, no network ports, zero browser/HTML).
"""

from __future__ import annotations

import argparse
import json
import sys
import threading
from typing import Any, Dict, List, Optional, Set

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, GLib, Gtk  # noqa: E402


CSS = b"""
window {
    background-color: #16181d;
    color: #eef2f7;
}
.hud-card {
    background-color: #20242c;
    border-radius: 10px;
    padding: 12px;
}
.btn-pill {
    min-width: 58px;
    min-height: 34px;
    border-radius: 8px;
    background-color: #2a303c;
    color: #b7c2d0;
    font-weight: 700;
    font-size: 12px;
}
.btn-pill-active {
    background-color: #2dd4bf;
    color: #0b1316;
}
.osk-key {
    min-width: 44px;
    min-height: 44px;
    font-weight: 600;
    font-size: 14px;
    border-radius: 8px;
}
.osk-key-wide {
    min-width: 90px;
    min-height: 44px;
    font-weight: 700;
    border-radius: 8px;
}
.osk-key-accent {
    background-color: #2563eb;
    color: #ffffff;
}
.cfg-btn-active {
    background-color: #2563eb;
    color: #ffffff;
}
"""


def _emit_ipc(payload: Dict[str, Any]) -> None:
    try:
        sys.stdout.write(json.dumps(payload) + "\n")
        sys.stdout.flush()
    except OSError:
        pass


def _install_css() -> None:
    provider = Gtk.CssProvider()
    provider.load_from_data(CSS)
    display = Gdk.Display.get_default()
    if display is not None:
        Gtk.StyleContext.add_provider_for_display(
            display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )


def _start_stdin_reader(on_message) -> None:
    def _loop() -> None:
        try:
            for line in sys.stdin:
                line = line.strip()
                if not line:
                    continue
                try:
                    msg = json.loads(line)
                except json.JSONDecodeError:
                    continue
                GLib.idle_add(on_message, msg)
        except OSError:
            pass
        GLib.idle_add(on_message, {"cmd": "eof"})

    t = threading.Thread(target=_loop, daemon=True)
    t.start()


# ---------------------------------------------------------------------------
# Mode 1: Instant On-Screen Keyboard Popup (--mode osk)
# ---------------------------------------------------------------------------

OSK_ROWS_LOWER = [
    ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "-", "="],
    ["q", "w", "e", "r", "t", "y", "u", "i", "o", "p", "/", "\\"],
    ["a", "s", "d", "f", "g", "h", "j", "k", "l", ";", "'", "."],
    ["z", "x", "c", "v", "b", "n", "m", ",", "_", ":", "~", "|"],
]

OSK_ROWS_UPPER = [
    ["!", "@", "#", "$", "%", "^", "&", "*", "(", ")", "_", "+"],
    ["Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P", "?", "|"],
    ["A", "S", "D", "F", "G", "H", "J", "K", "L", ":", '"', ">"],
    ["Z", "X", "C", "V", "B", "N", "M", "<", "-", ";", "`", "/"],
]


class OSKApp(Adw.Application):
    def __init__(self) -> None:
        super().__init__(application_id="com.hwloop.ControllerHubOSK")
        self.shift_on = False
        self.key_buttons: List[List[Gtk.Button]] = []
        self.entry: Optional[Gtk.Entry] = None
        self.win: Optional[Gtk.ApplicationWindow] = None

    def do_activate(self) -> None:
        Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_DARK)
        _install_css()

        win = Gtk.ApplicationWindow(application=self)
        win.set_title("Controller Hub — On-Screen Keyboard")
        win.set_default_size(780, 340)
        win.set_resizable(False)
        self.win = win

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        root.set_margin_top(12)
        root.set_margin_bottom(12)
        root.set_margin_start(12)
        root.set_margin_end(12)
        win.set_child(root)

        # Top preview bar + Send buttons
        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        entry = Gtk.Entry()
        entry.set_hexpand(True)
        entry.set_placeholder_text("Click keys with Right Stick + LT, then hit Send or X (Enter)...")
        entry.connect("activate", lambda _e: self._send_and_close(press_enter=True))
        self.entry = entry
        top.append(entry)

        btn_send = Gtk.Button(label="Send")
        btn_send.add_css_class("osk-key-wide")
        btn_send.connect("clicked", lambda _b: self._send_and_close(press_enter=False))
        top.append(btn_send)

        btn_send_enter = Gtk.Button(label="Send + Enter")
        btn_send_enter.add_css_class("osk-key-wide")
        btn_send_enter.add_css_class("osk-key-accent")
        btn_send_enter.connect("clicked", lambda _b: self._send_and_close(press_enter=True))
        top.append(btn_send_enter)

        root.append(top)

        # Quick terminal / action keys row
        quick = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        quick_specs = [
            ("Shift", self._toggle_shift),
            ("Bksp", self._backspace),
            ("Clear", self._clear),
            ("Tab", lambda: self._send_special("KEY_TAB")),
            ("Esc", lambda: self._send_special("KEY_ESC")),
            ("Ctrl+C", lambda: self._send_special("CTRL_C")),
            ("Space", lambda: self._append_char(" ")),
            ("Close", lambda: self.quit()),
        ]
        for label, cb in quick_specs:
            b = Gtk.Button(label=label)
            b.add_css_class("osk-key")
            b.set_hexpand(label == "Space")
            b.connect("clicked", lambda _btn, fn=cb: fn())
            quick.append(b)
        root.append(quick)

        # Main QWERTY grid
        self.key_buttons = []
        for r_idx, row in enumerate(OSK_ROWS_LOWER):
            hbox = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            btn_row: List[Gtk.Button] = []
            for c_idx, ch in enumerate(row):
                b = Gtk.Button(label=ch)
                b.add_css_class("osk-key")
                b.set_hexpand(True)
                b.connect("clicked", lambda _btn, r=r_idx, c=c_idx: self._press_grid_key(r, c))
                hbox.append(b)
                btn_row.append(b)
            self.key_buttons.append(btn_row)
            root.append(hbox)

        # Esc key closes cleanly
        key_ctrl = Gtk.EventControllerKey()
        key_ctrl.connect("key-pressed", self._on_key_pressed)
        win.add_controller(key_ctrl)

        _start_stdin_reader(self._on_ipc_message)
        win.present()

    def _on_key_pressed(self, _ctrl, keyval: int, _keycode: int, _state) -> bool:
        if keyval == Gdk.KEY_Escape:
            self.quit()
            return True
        return False

    def _on_ipc_message(self, msg: Dict[str, Any]) -> bool:
        if msg.get("cmd") in ("close", "eof"):
            self.quit()
        return False

    def _press_grid_key(self, row: int, col: int) -> None:
        table = OSK_ROWS_UPPER if self.shift_on else OSK_ROWS_LOWER
        self._append_char(table[row][col])
        if self.shift_on:
            self._toggle_shift()

    def _append_char(self, ch: str) -> None:
        if self.entry is None:
            return
        cur = self.entry.get_text()
        self.entry.set_text(cur + ch)
        self.entry.set_position(-1)

    def _backspace(self) -> None:
        if self.entry is None:
            return
        cur = self.entry.get_text()
        self.entry.set_text(cur[:-1])
        self.entry.set_position(-1)

    def _clear(self) -> None:
        if self.entry is not None:
            self.entry.set_text("")

    def _toggle_shift(self) -> None:
        self.shift_on = not self.shift_on
        table = OSK_ROWS_UPPER if self.shift_on else OSK_ROWS_LOWER
        for r_idx, btn_row in enumerate(self.key_buttons):
            for c_idx, btn in enumerate(btn_row):
                btn.set_label(table[r_idx][c_idx])

    def _send_special(self, token: str) -> None:
        _emit_ipc({"cmd": "special_key", "key": token})
        self.quit()

    def _send_and_close(self, *, press_enter: bool) -> None:
        text = self.entry.get_text() if self.entry is not None else ""
        if self.win is not None:
            self.win.set_visible(False)
        _emit_ipc({"cmd": "type_text", "text": text, "enter": press_enter})
        self.quit()


# ---------------------------------------------------------------------------
# Mode 2: Settings Menu & Live Visual Controller Input Tester (--mode hud)
# ---------------------------------------------------------------------------


class StickCanvas(Gtk.DrawingArea):
    def __init__(self, title: str) -> None:
        super().__init__()
        self.title = title
        self.nx = 0.0
        self.ny = 0.0
        self.set_content_width(120)
        self.set_content_height(120)
        self.set_draw_func(self._draw)

    def set_xy(self, nx: float, ny: float) -> None:
        self.nx = max(-1.0, min(1.0, nx))
        self.ny = max(-1.0, min(1.0, ny))
        self.queue_draw()

    def _draw(self, _area, cr, width: int, height: int) -> None:
        cx, cy = width / 2.0, height / 2.0
        radius = min(width, height) / 2.0 - 8.0

        # Background circle
        cr.set_source_rgb(0.16, 0.19, 0.24)
        cr.arc(cx, cy, radius, 0, 6.283185)
        cr.fill()

        # Crosshair
        cr.set_source_rgb(0.32, 0.37, 0.45)
        cr.set_line_width(1.0)
        cr.move_to(cx - radius, cy)
        cr.line_to(cx + radius, cy)
        cr.move_to(cx, cy - radius)
        cr.line_to(cx, cy + radius)
        cr.stroke()

        # Stick dot
        px = cx + self.nx * (radius - 8.0)
        py = cy + self.ny * (radius - 8.0)
        cr.set_source_rgb(0.18, 0.83, 0.75)
        cr.arc(px, py, 8.0, 0, 6.283185)
        cr.fill()


class HUDApp(Adw.Application):
    def __init__(self) -> None:
        super().__init__(application_id="com.hwloop.ControllerHubHUD")
        self.status_label: Optional[Gtk.Label] = None
        self.button_pills: Dict[str, Gtk.Label] = {}
        self.config_buttons: Dict[str, Gtk.Button] = {}
        self.lt_bar: Optional[Gtk.ProgressBar] = None
        self.rt_bar: Optional[Gtk.ProgressBar] = None
        self.left_stick: Optional[StickCanvas] = None
        self.right_stick: Optional[StickCanvas] = None
        self.profiles_box: Optional[Gtk.Box] = None
        self.win: Optional[Gtk.ApplicationWindow] = None

    def do_activate(self) -> None:
        Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_DARK)
        _install_css()

        win = Gtk.ApplicationWindow(application=self)
        win.set_title("Controller Hub — Settings & Live Input Tester")
        win.set_default_size(740, 500)
        self.win = win

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        root.set_margin_top(14)
        root.set_margin_bottom(14)
        root.set_margin_start(14)
        root.set_margin_end(14)
        win.set_child(root)

        # Header status
        status = Gtk.Label(label="Controller Hub — Connecting...")
        status.set_xalign(0.0)
        status.add_css_class("title-3")
        self.status_label = status
        root.append(status)

        # Profile / Config Switcher Card
        prof_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        prof_card.add_css_class("hud-card")
        prof_title = Gtk.Label(label="Profiles & Configs (or hold Guide + D-Pad)")
        prof_title.set_xalign(0.0)
        prof_title.add_css_class("heading")
        prof_card.append(prof_title)

        self.profiles_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        prof_card.append(self.profiles_box)
        root.append(prof_card)

        # Live Visual Input Tester Card
        tester_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        tester_card.add_css_class("hud-card")
        tester_title = Gtk.Label(label="Live Visual Input Tester")
        tester_title.set_xalign(0.0)
        tester_title.add_css_class("heading")
        tester_card.append(tester_title)

        # Triggers row
        trig_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        lt_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        lt_box.set_hexpand(True)
        lt_box.append(Gtk.Label(label="LT (Mouse Left)"))
        self.lt_bar = Gtk.ProgressBar()
        self.lt_bar.set_show_text(True)
        lt_box.append(self.lt_bar)
        trig_row.append(lt_box)

        rt_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        rt_box.set_hexpand(True)
        rt_box.append(Gtk.Label(label="RT (Mouse Right)"))
        self.rt_bar = Gtk.ProgressBar()
        self.rt_bar.set_show_text(True)
        rt_box.append(self.rt_bar)
        trig_row.append(rt_box)
        tester_card.append(trig_row)

        # Sticks + Buttons Grid
        mid_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        mid_row.set_halign(Gtk.Align.CENTER)

        l_wrap = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        l_wrap.append(Gtk.Label(label="Left Stick"))
        self.left_stick = StickCanvas("L")
        l_wrap.append(self.left_stick)
        mid_row.append(l_wrap)

        # Center button pills grid
        btn_grid = Gtk.Grid(row_spacing=6, column_spacing=6)
        pill_layout = [
            ("LB", 0, 0), ("SELECT", 0, 1), ("GUIDE", 0, 2), ("START", 0, 3), ("RB", 0, 4),
            ("DPAD_UP", 1, 0), ("L3", 1, 1), ("R3", 1, 3), ("Y", 1, 4),
            ("DPAD_LEFT", 2, 0), ("DPAD_RIGHT", 2, 1), ("X", 2, 3), ("B", 2, 4),
            ("DPAD_DOWN", 3, 0), ("A", 3, 4),
        ]
        for name, r, c in pill_layout:
            lbl = Gtk.Label(label=name.replace("DPAD_", "D-"))
            lbl.add_css_class("btn-pill")
            btn_grid.attach(lbl, c, r, 1, 1)
            self.button_pills[name] = lbl
        mid_row.append(btn_grid)

        r_wrap = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        r_wrap.append(Gtk.Label(label="Right Stick"))
        self.right_stick = StickCanvas("R")
        r_wrap.append(self.right_stick)
        mid_row.append(r_wrap)

        tester_card.append(mid_row)
        root.append(tester_card)

        # Footer quick actions
        footer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        for label, cmd in [
            ("Open On-Screen Keyboard", {"cmd": "action", "name": "toggle_osk"}),
            ("Toggle Mic Mute", {"cmd": "action", "name": "toggle_mic_mute"}),
            ("Close HUD", {"cmd": "close_self"}),
        ]:
            b = Gtk.Button(label=label)
            b.set_hexpand(True)
            if cmd["cmd"] == "close_self":
                b.connect("clicked", lambda _btn: self.quit())
            else:
                b.connect("clicked", lambda _btn, p=cmd: _emit_ipc(p))
            footer.append(b)
        root.append(footer)

        key_ctrl = Gtk.EventControllerKey()
        key_ctrl.connect("key-pressed", self._on_key_pressed)
        win.add_controller(key_ctrl)

        _start_stdin_reader(self._on_ipc_message)
        win.present()

    def _on_key_pressed(self, _ctrl, keyval: int, _keycode: int, _state) -> bool:
        if keyval == Gdk.KEY_Escape:
            self.quit()
            return True
        return False

    def _populate_profiles(self, catalog: Dict[str, List[str]], active_key: str) -> None:
        if self.profiles_box is None:
            return
        while True:
            child = self.profiles_box.get_first_child()
            if child is None:
                break
            self.profiles_box.remove(child)
        self.config_buttons.clear()

        for pname, cfg_names in catalog.items():
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            lbl = Gtk.Label(label=f"{pname}:")
            lbl.set_width_chars(12)
            lbl.set_xalign(0.0)
            row.append(lbl)
            for cname in cfg_names:
                key = f"{pname}/{cname}"
                b = Gtk.Button(label=cname)
                if key == active_key:
                    b.add_css_class("cfg-btn-active")
                b.connect(
                    "clicked",
                    lambda _btn, p=pname, c=cname: _emit_ipc(
                        {"cmd": "select", "profile": p, "config": c}
                    ),
                )
                row.append(b)
                self.config_buttons[key] = b
            self.profiles_box.append(row)

    def _on_ipc_message(self, msg: Dict[str, Any]) -> bool:
        cmd = msg.get("cmd")
        if cmd in ("close", "eof"):
            self.quit()
            return False

        if cmd == "init":
            catalog = msg.get("catalog") or {}
            active_key = f"{msg.get('profile', '')}/{msg.get('config', '')}"
            self._populate_profiles(catalog, active_key)
            if self.status_label is not None:
                self.status_label.set_text(f"Active: {msg.get('status', active_key)}")
            return False

        if cmd == "state":
            active_key = f"{msg.get('profile', '')}/{msg.get('config', '')}"
            if self.status_label is not None and msg.get("status"):
                self.status_label.set_text(f"Active: {msg['status']}")
            for key, btn in self.config_buttons.items():
                if key == active_key:
                    btn.add_css_class("cfg-btn-active")
                else:
                    btn.remove_css_class("cfg-btn-active")

            pressed: Set[str] = set(msg.get("buttons") or [])
            for name, lbl in self.button_pills.items():
                if name in pressed:
                    lbl.add_css_class("btn-pill-active")
                else:
                    lbl.remove_css_class("btn-pill-active")

            if self.lt_bar is not None:
                lt = float(msg.get("lt", 0.0))
                self.lt_bar.set_fraction(lt)
                self.lt_bar.set_text(f"{int(lt * 100)}%")
            if self.rt_bar is not None:
                rt = float(msg.get("rt", 0.0))
                self.rt_bar.set_fraction(rt)
                self.rt_bar.set_text(f"{int(rt * 100)}%")
            if self.left_stick is not None:
                self.left_stick.set_xy(float(msg.get("lx", 0.0)), float(msg.get("ly", 0.0)))
            if self.right_stick is not None:
                self.right_stick.set_xy(float(msg.get("rx", 0.0)), float(msg.get("ry", 0.0)))
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Controller Hub GTK4 UI helper")
    parser.add_argument("--mode", choices=("osk", "hud"), required=True)
    args = parser.parse_args()
    app = OSKApp() if args.mode == "osk" else HUDApp()
    return app.run(None)


if __name__ == "__main__":
    raise SystemExit(main())
