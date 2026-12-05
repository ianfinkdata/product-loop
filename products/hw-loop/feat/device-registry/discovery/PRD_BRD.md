# PRD / BRD: `hw-loop` Local Device Registry

- **Status:** Approved
- **Owner:** Hardware Loop Maintainer
- **Date:** 2026-12-05
- **Related Issue / Link:** [#3 — hw-loop: Local Device Registry for cross-machine hardware aliases](https://github.com/ianfinkdata/product-loop/issues/3)
- **Usage Cadence & Reusability *(Mandatory)*:** Recurring local CLI & Python library across multiple Ubuntu 26.04 machines (can be wrapped as an Agent Skill once `controller-hub` and `headset-config` stabilize; no GitHub Action needed for local hardware).

---

## 1. Problem Statement
- **Who is impacted:** A Linux (Ubuntu 26.04) user running the same Bluetooth headsets, gaming controllers, and USB peripherals across multiple personal machines.
- **Current pain / gap:** Hardware scripts typically hardcode MAC addresses, USB vendor/product IDs, `/dev/input/event*` paths, or PipeWire/BlueZ node names. Those identifiers differ per machine, break across reconnects, and risk leaking private hardware/host metadata if committed to a public git repository.
- **Status quo (cost of doing nothing):** Every new `hw-loop` script (`controller-hub`, `headset-config`, etc.) has to reinvent device discovery, require manual ID editing per machine, or risk accidental credential/MAC/hostname leaks in git history.

## 2. Expected Value & ROI
| Value Dimension | Baseline (Today) | Target (Post-Delivery) | Estimated Savings / Impact | Confidence / Assumptions |
|---|---|---|---|---|
| **Time** | ~5–10 min manual `bluetoothctl`/`lsusb`/`wpctl` lookup per script or machine switch `[ASSUMPTION]` | <10 sec via `hw-registry scan` + alias lookup | ~2–4 hrs/year across multi-machine setup & future `hw-loop` features | `[ASSUMPTION]` 2+ Ubuntu 26.04 machines, 3+ hardware features |
| **Cost** | $0 (first-party Python stdlib + Ubuntu CLI tools) | $0 | $0 external dependency cost | Standard Linux tools (`bluetoothctl`, `wpctl`/`pactl`, `lsusb`, `/dev/input`) |
| **Quality / Risk** | High risk of committing real MACs, serials, or hostnames; brittle hardcoded paths | Strict local-only registry (`~/.config/hw-loop/devices.local.json`) + sanitized export + logical aliases | Zero sensitive hardware metadata in git; portable scripts across all Ubuntu 26.04 hosts | Enforced via `.gitignore` + Red Team unit test checks |

## 3. Unit of Work & Progress Tracking
- **Primary Unit of Work:** 1 hardware device type / alias lifecycle supported end-to-end (`scan → register → resolve → sanitized export`).
- **Total Scope / Target:** 3 device classes (`bluetooth_audio`, `controller_input`, `usb_generic`) + 1 shared Python import API + 1 CLI entrypoint + 1 unit test suite.
- **Progress Formula / Cadence:** Verified per milestone via offline unit tests (mocked Linux CLI outputs) and live smoke test on Ubuntu 26.04.

| Milestone | Unit-of-Work Target | Verification / Done Signal |
|---|---|---|
| M1 — Schema & Local Store | JSON schema + anonymized example in `products/hw-loop/shared/` + local store reader/writer (`~/.config/hw-loop/devices.local.json`) | Unit tests verify load/save/resolve, atomic writes, and `0600` file permissions |
| M2 — Device Scanners | Parsers for `bluetoothctl devices`, `wpctl`/`pactl` audio nodes, and `/dev/input/by-id` + `lsusb` | Unit tests pass on mocked Ubuntu 26.04 command outputs; graceful fallback when a tool is absent |
| M3 — CLI & Redaction | CLI subcommands (`scan`, `register`, `list`, `resolve`, `remove`, `export-sanitized`) | Sanitized export redacts MACs (`XX:XX:XX:XX:XX:XX`), serials, and hostnames; `unittest` 100% green |

## 4. Scope
### In Scope (v1)
- Pure Python 3.9+ standard library CLI and importable module (`device_registry.py`) — **local-only, no HTML/browser UI**.
- Default local storage at `~/.config/hw-loop/devices.local.json` (overridable via `HW_LOOP_REGISTRY` env var or `--registry` flag; never committed to git).
- Cross-device / multi-host support: each device entry supports logical aliases (e.g. `primary-headset`, `main-controller`) and device matchers (`mac`, `usb_vid_pid`, `input_name_pattern`, `audio_name_pattern`) so scripts resolve the live OS handle dynamically on any Ubuntu 26.04 host.
- Built-in `export-sanitized` command that strips MAC addresses, serial numbers, and host-specific paths before sharing/debugging.
- Anonymized template file checked into `products/hw-loop/shared/devices.example.json`.

### Out of Scope (Non-Goals)
- Browser/HTML UI or cloud sync.
- Controller input remapping or hotkey injection (owned by `#4 controller-hub`).
- Bluetooth audio profile switching or mic control (owned by `#5 headset-config`).
- Windows/macOS backends (v1 targets Ubuntu 26.04 Linux only).

## 5. Functional & Non-Functional Requirements
- **FR-1 (Scan):** `scan` discovers paired/connected Bluetooth devices, PipeWire/PulseAudio sinks/sources, and `/dev/input` controllers without modifying system state (read-only).
- **FR-2 (Register & Resolve):** `register <alias> ...` saves a logical alias locally; `resolve <alias>` returns the current machine's live device metadata (or clear error if disconnected/unregistered) for downstream scripts.
- **FR-3 (Python API):** Downstream tools (`controller-hub`, `headset-config`) can `import device_registry` to resolve aliases cleanly without shelling out.
- **FR-4 (Sanitized Export):** `export-sanitized` masks all MAC addresses (`XX:XX:XX:XX:XX:XX`), serial numbers (`REDACTED`), and `/home/<user>` paths.
- **NFR-1 (Red Team Privacy & Hardening):** Local registry file written with `0600` permissions; `.gitignore` blocks `*.local.json` and `products/hw-loop/local/`; subprocess calls use argument lists (`shell=False`) with timeouts; zero secrets/hostnames/MACs in tracked files.
- **NFR-2 (Zero External Dependencies):** Python 3.9+ stdlib only (`pathlib`, `json`, `subprocess`, `argparse`, `os`, `re`).

## 6. Acceptance Criteria (Definition of Done)
- [x] `device_registry.py` supports `scan`, `register`, `list`, `resolve`, `remove`, and `export-sanitized` on Ubuntu 26.04.
- [x] `products/hw-loop/shared/devices.example.json` documents the schema with 100% anonymized placeholders.
- [x] Local registry defaults to `~/.config/hw-loop/devices.local.json` with `0600` permissions and never writes inside the git working tree unless explicitly pointed there.
- [x] Unit tests (`test_device_registry.py`) pass offline using mocked Linux command outputs, including redaction/sanitization assertions (6/6 passing).
- [x] Red → Yellow → Blue audit passes with zero blocking findings.

## 7. Red → Yellow → Blue Audit Gate
| Lane | Status | Notes |
|---|---|---|
| **Red (Security & Hardening — Blocking)** | PASS | Verified `shell=False` with timeouts, atomic `0600` writes on local registry, alias validation, `.gitignore` rules for `*.local.json` and `products/hw-loop/local/`, and zero real MACs/serials/hostnames in tracked files. |
| **Yellow (Product & Simplicity — Gate)** | PASS | Pure Python 3.9+ stdlib, minimal logical-alias API (`resolve_device`, `register_device`, `scan_all_devices`) directly importable by `#4 controller-hub` and `#5 headset-config`. |
| **Blue (Learn & Improve — Non-Blocking)** | NOTE | Future idea: optional encrypted/dotfiles sync helper for multi-machine registry portability. |

## 8. Open Questions & Assumptions
- `[ASSUMPTION]` Both Ubuntu 26.04 machines use PipeWire/WirePlumber (`wpctl` / `pactl`) and BlueZ (`bluetoothctl`), with controllers exposed under `/dev/input/`.
- `[DECISION]` Default local registry path locked to `~/.config/hw-loop/devices.local.json` across all Ubuntu 26.04 machines (overridable via `HW_LOOP_REGISTRY` or `--registry`).
