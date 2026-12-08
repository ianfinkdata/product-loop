# PRD / BRD: `hw-loop` Controller Hub

- **Status:** Approved
- **Owner:** Hardware Loop Maintainer
- **Date:** 2026-12-07
- **Related Issue / Link:** [#4 — hw-loop: Controller Hub — local tester, profiles, and button/chord shortcut binder](https://github.com/ianfinkdata/product-loop/issues/4)
- **Usage Cadence & Reusability *(Mandatory)*:** Daily local CLI tester & user-space input daemon across multiple Ubuntu 26.04 Wayland machines; consumes `hw-loop/feat/device-registry` logical aliases so profiles stay portable across wired/wireless controllers and hosts.

---

## 1. Problem Statement
- **Who is impacted:** An Ubuntu 26.04 GNOME Wayland user who uses wired/wireless gaming controllers (default: Xbox One) both for gaming (across Xbox, PlayStation, and Nintendo/Switch button conventions) and for couch/desk navigation + terminal workflows.
- **Current pain / gap:** GNOME Settings provides no native game controller configuration UI, and third-party tools either break on Wayland (`QJoyPad`, parts of `AntiMicroX`), cannot execute direct OS actions like toggling GNOME's On-Screen Keyboard (`gsettings`) or PipeWire mic mute (`wpctl`) without awkward hotkey indirection (`input-remapper`), or tie presets to machine-specific device names instead of portable aliases.
- **Status quo (cost of doing nothing):** Switching between gaming layouts (e.g., Xbox vs. Nintendo swapped A/B & X/Y) and desktop/terminal mouse+keyboard control requires juggling multiple apps or manually reaching for a mouse/keyboard.

## 2. Expected Value & ROI
| Value Dimension | Baseline (Today) | Target (Post-Delivery) | Estimated Savings / Impact | Confidence / Assumptions |
|---|---|---|---|---|
| **Time** | Manual layout edits per emulator/game + switching back to keyboard/mouse for desktop/terminal nav | Instant on-the-fly 2D mode switching (`Guide + D-Pad Up/Down/Left/Right`) | Seamless 1-second context switching across gaming & desktop/terminal workflows | `[ASSUMPTION]` Daily desktop/terminal + gaming usage on Ubuntu 26.04 Wayland |
| **Cost** | $0 (native Python 3.9+ stdlib + Linux `evdev`/`uinput`) | $0 | Zero external Python packages, APT dependencies, or Flatpak sandboxes | Verified `/dev/input/event*` readable and `/dev/uinput` writable |
| **Quality / Risk** | X11-only mappers fail on Wayland; arbitrary shell hooks in third-party configs widen attack surface | Pure Wayland-native `evdev` → `uinput` daemon with strict allowlisted OS actions & local-only `0600` profile overrides | Portable across Cavebox & ProBook; zero MACs/serials/hostnames in git | Enforced via Red → Yellow → Blue audit & offline unit tests |

## 3. Unit of Work & Progress Tracking
- **Primary Unit of Work:** 1 controller profile mode / sub-config lifecycle (`resolve device → grab evdev → switch profile/config on the fly → emit virtual uinput / OS action`).
- **Total Scope / Target:** 2 top-level profiles (`navigation`, `gamepad`), 5 built-in sub-configs (`default-terminal`, `media-couch`, `xbox`, `playstation`, `nintendo`), 1 live CLI tester, 1 pure-Python `evdev`/`uinput` daemon, and 1 offline unit test suite.
- **Progress Formula / Cadence:** Verified per milestone via offline unit tests + live smoke test with the plugged-in Xbox One controller (`20d6:a01a`).

| Milestone | Unit-of-Work Target | Verification / Done Signal |
|---|---|---|
| M1 — Schema & Default Profiles | Anonymized `products/hw-loop/shared/controller_profiles.example.json` + local override loader (`~/.config/hw-loop/controller_profiles.local.json`, `0600`) | Unit tests verify schema loading, local override precedence, and `0600` permissions |
| M2 — 2D Mode/Config Engine & Live Tester | Pure-Python `evdev` reader, 2D D-Pad switcher (`Up`=Navigation, `Down`=Gamepad, `Left`/`Right`=cycle sub-configs), Xbox/PS/Nintendo face-button remapping, Desktop Nav mouse/keyboard/OSK/mic-mute bindings | Unit tests verify all mode switches, Nintendo A↔B / X↔Y swaps, Desktop Nav mappings, and allowlisted OS actions |
| M3 — Live Verification & RYB Audit | Live smoke test against plugged-in Xbox One controller + Red → Yellow → Blue audit | Live device detection + `uinput` setup verified; unit tests 100% green; zero Red Team blockers |

## 4. Scope
### In Scope (v1)
- **Pure Python 3.9+ standard library** (`fcntl`, `struct`, `select`, `subprocess`, `json`, `pathlib`) — no `python3-evdev`, `ydotool`, or HTML/browser UI.
- **Device Resolution:** Integrates directly with `products/hw-loop/feat/device-registry/delivery/device_registry.py` (`--alias`, `--device`, or auto-detect first gamepad).
- **2D On-the-Fly Profile Switching (D-Pad Matrix):**
  - Default modifier: `Guide` (`BTN_MODE`, configurable per profile so controllers without a Guide button can use another chord).
  - **`Guide + D-Pad Up`:** Switch to **`navigation`** (Desktop Navigation) main profile.
  - **`Guide + D-Pad Down`:** Switch to **`gamepad`** (Gaming Controller) main profile.
  - **`Guide + D-Pad Left / Right`:** Cycle endlessly through the active main profile's sub-config list (with `notify-send` desktop toast feedback).
- **Built-in `gamepad` Sub-Configs:**
  - `xbox` (default 1:1 pass-through)
  - `playstation` (Sony physical layout parity & labeling)
  - `nintendo` (swaps `A ↔ B` / `BTN_SOUTH ↔ BTN_EAST` and `X ↔ Y` / `BTN_X ↔ BTN_Y` at the virtual `uinput` gamepad level)
- **Built-in `navigation` Sub-Configs (Default Xbox One Mapping):**
  - `default-terminal`:
    - Right Stick → Mouse movement (deadzone + acceleration curve)
    - `LT` / `RT` → Mouse Left / Right Click (threshold `0.35`)
    - Left Stick → Arrow Keys (`Up`/`Down`/`Left`/`Right` with repeat)
    - `LB` → `F5`, `R3` & `L3 + R3` → Toggle Mic Mute (`wpctl`)
    - `RB` → Instant native GTK4/Libadwaita On-Screen Keyboard popup (`controller_hub_ui.py --mode osk`, injects text via `/dev/uinput`)
    - `Select` (View) → `Alt+Tab` (window switcher)
    - `Start` (Menu) → Native GTK4/Libadwaita Settings & Live Visual Input Tester HUD (`controller_hub_ui.py --mode hud`)
    - `Guide` → Tap = `Super`, Hold + D-Pad = 2D mode/config switcher
    - `X` → `Enter`, `Y` → `Backspace`, `A` → `Tab`, `B` → `Esc`, `L3` → Middle Click, `D-Pad Up/Down` → Scroll Up/Down, `D-Pad Left/Right` → Browser Back/Forward (`Alt+Left`/`Alt+Right`)
  - `media-couch`: Second nav sub-config demonstrating horizontal Left/Right cycling (media play/pause & volume on A/D-Pad).
- **Live CLI Tester (`test`):** Prints real-time button presses, triggers, D-Pad, and thumbstick axes without grabbing the device.

### Out of Scope (Non-Goals)
- Browser/HTML GUI or tray applet (CLI + `notify-send` toasts only in v1).
- Arbitrary user-supplied shell command execution from JSON profiles (strict allowlist only).
- Windows/macOS backends (v1 targets Ubuntu 26.04 Linux Wayland).

## 5. Functional & Non-Functional Requirements
- **FR-1 (Live Tester):** `controller_hub.py test` reads live `evdev` events and displays human-readable Xbox/evdev labels + axis values.
- **FR-2 (2D Switcher):** `Guide + D-Pad Up/Down` switches main profile (`navigation` / `gamepad`); `Guide + D-Pad Left/Right` cycles sub-configs within the active main profile and remembers each profile's last active sub-config.
- **FR-3 (Virtual Gamepad & Desktop Nav):** Uses `EVIOCGRAB` + dual `uinput` virtual devices (virtual gamepad + virtual mouse/keyboard) so physical inputs never double-fire alongside remapped outputs.
- **FR-4 (Customizable Profiles):** Users run `controller_hub.py profiles --init-local` to materialize `~/.config/hw-loop/controller_profiles.local.json` (`0600`) and customize any button, axis, sensitivity, or add new sub-configs.
- **NFR-1 (Red Team Security & Safety):** Strict allowlist of OS actions (`toggle_osk`, `toggle_mic_mute`, `notify`) invoked via `subprocess.run(..., shell=False, timeout=...)`; `try/finally` guarantees `EVIOCGRAB` release and `uinput` teardown on exit; zero hardware serials/MACs/hostnames in tracked files.
- **NFR-2 (Zero External Dependencies):** Pure Python 3.9+ stdlib only.

## 6. Acceptance Criteria (Definition of Done)
- [x] `products/hw-loop/shared/controller_profiles.example.json` documents the full 2D profile schema (`navigation` + `gamepad` presets) with zero personal/machine data.
- [x] `products/hw-loop/feat/controller-hub/delivery/controller_hub.py` supports `list-devices`, `test`, `profiles`, and `run` subcommands using pure Python stdlib.
- [x] On-the-fly 2D D-Pad switching (`Up`=navigation, `Down`=gamepad, `Left`/`Right`=cycle configs) works cleanly with `notify-send` feedback.
- [x] `gamepad/nintendo` swaps A↔B and X↔Y cleanly; `navigation/default-terminal` implements the playtested mouse (`LT`/`RT`), stick-arrow, `LB`=`F5`, `RB`=GTK4 OSK popup, `Select`=`Alt+Tab`, `Start`=GTK4 Visual Tester HUD, `Guide`=`Super`, and `X`=`Enter` bindings.
- [x] Offline unit tests (`delivery/tests/test_controller_hub.py`) pass 100% (9/9), and live smoke test verifies detection & `/dev/uinput` creation/teardown on the plugged-in Xbox One controller.
- [x] Red → Yellow → Blue audit passes with zero blocking findings.

## 7. Red → Yellow → Blue Audit Gate
| Lane | Status | Notes |
|---|---|---|
| **Red (Security & Hardening — Blocking)** | PASS | Strict allowlist of OS actions (`toggle_osk`, `toggle_hud`, `toggle_mic_mute`, `notify`) with `shell=False` & timeouts; stdin/stdout IPC only (no sockets/ports); atomic `0600` local profile writes; `try/finally` guarantees `EVIOCGRAB` release & `uinput` teardown; zero personal paths/MACs/serials in tracked files. |
| **Yellow (Product & Simplicity — Gate)** | PASS | Pure Python 3.9+ stdlib + native Ubuntu GTK4/Libadwaita (`gi`), clean 2D D-Pad mode/config switcher, reuses `device_registry.py` aliases, and verified live on Ubuntu 26.04 Wayland `/dev/uinput`. |
| **Blue (Learn & Improve — Non-Blocking)** | NOTE | Next iteration items: (1) reduce/tune right-stick mouse speed (lower default `max_speed` + live sensitivity slider in Start HUD / slow-mode toggle), (2) short haptic rumble pulse on mode switch, (3) per-controller normalization tables & optional `systemd --user` service. |

## 8. Open Questions & Assumptions
- `[DECISION]` Default mode-switch modifier is `BTN_MODE` (Xbox Guide button) + D-Pad so bare D-Pad stays usable for scrolling in Desktop Nav and gameplay in Gamepad mode; configurable via `"mode_switch_modifier"` in profile JSON.
- `[DECISION]` GNOME's built-in Wayland OSK (`gsettings set org.gnome.desktop.a11y.applications screen-keyboard-enabled`) is the default OSK target for both `Y` and `View/Select` (`BTN_SELECT`).
