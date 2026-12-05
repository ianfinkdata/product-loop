#!/usr/bin/env python3
"""Local-only Device Registry for hw-loop (Ubuntu 26.04 / Linux).

Maps logical device aliases (e.g. ``primary-headset``, ``main-controller``) to
hardware matchers stored strictly in a local, owner-only (0600) JSON file at
``~/.config/hw-loop/devices.local.json`` so downstream scripts remain portable
across multiple machines without committing MAC addresses, USB serials, or
hostnames to git.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
from typing import Any, Callable, Dict, List, Optional, Sequence

SCHEMA_VERSION = 1
VALID_KINDS = ("bluetooth_audio", "controller_input", "usb_generic")
DEFAULT_TIMEOUT_SECONDS = 5.0

MAC_RE = re.compile(r"\b(?:[0-9A-Fa-f]{2}[:\-]){5}[0-9A-Fa-f]{2}\b")
HOME_PATH_RE = re.compile(r"(?:/home/[^/\s\"']+|/Users/[^/\s\"']+|[A-Za-z]:[/\\]Users[/\\][^/\\\s\"']+)")
SENSITIVE_KEYS = frozenset(
    {
        "serial",
        "serial_number",
        "device_serial",
        "hostname",
        "host",
        "machine_id",
        "uuid",
    }
)
ALIAS_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")

CommandRunner = Callable[[Sequence[str], float], Optional[str]]


# ---------------------------------------------------------------------------
# Path & Local Store Helpers
# ---------------------------------------------------------------------------


def default_registry_path() -> pathlib.Path:
    """Return the standard local registry path (~/.config/hw-loop/devices.local.json)."""
    env_override = os.environ.get("HW_LOOP_REGISTRY", "").strip()
    if env_override:
        return pathlib.Path(env_override).expanduser()
    xdg = os.environ.get("XDG_CONFIG_HOME", "").strip()
    base = pathlib.Path(xdg).expanduser() if xdg else (pathlib.Path.home() / ".config")
    return base / "hw-loop" / "devices.local.json"


def empty_registry() -> Dict[str, Any]:
    return {"schema_version": SCHEMA_VERSION, "devices": {}}


def validate_alias(alias: str) -> str:
    cleaned = alias.strip().lower()
    if not ALIAS_RE.match(cleaned):
        raise ValueError(
            f"Invalid alias {alias!r}: use 1-64 lowercase letters, digits, '-' or '_', starting with a letter/digit."
        )
    return cleaned


def load_registry(path: Optional[pathlib.Path] = None) -> Dict[str, Any]:
    target = path or default_registry_path()
    if not target.is_file():
        return empty_registry()
    raw = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Registry at {target} must be a JSON object.")
    devices = raw.get("devices")
    if not isinstance(devices, dict):
        devices = {}
    return {
        "schema_version": int(raw.get("schema_version", SCHEMA_VERSION)),
        "devices": devices,
    }


def save_registry(data: Dict[str, Any], path: Optional[pathlib.Path] = None) -> pathlib.Path:
    """Atomically write the local registry with strict 0600 permissions."""
    target = path or default_registry_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(target.parent, 0o700)
    except OSError:
        pass

    payload = {
        "schema_version": int(data.get("schema_version", SCHEMA_VERSION)),
        "devices": data.get("devices", {}),
    }
    encoded = json.dumps(payload, indent=2, sort_keys=True) + "\n"

    fd, tmp_name = tempfile.mkstemp(prefix=".devices.", suffix=".tmp", dir=str(target.parent))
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


def register_device(
    alias: str,
    kind: str,
    match: Dict[str, str],
    description: str = "",
    defaults: Optional[Dict[str, Any]] = None,
    tags: Optional[Sequence[str]] = None,
    path: Optional[pathlib.Path] = None,
) -> Dict[str, Any]:
    alias = validate_alias(alias)
    if kind not in VALID_KINDS:
        raise ValueError(f"Invalid kind {kind!r}. Must be one of: {', '.join(VALID_KINDS)}")
    cleaned_match = {k: v.strip() for k, v in match.items() if isinstance(v, str) and v.strip()}
    if not cleaned_match:
        raise ValueError("At least one matcher (e.g. mac, usb_vid_pid, input_name_pattern, audio_name_pattern) is required.")

    reg = load_registry(path)
    entry: Dict[str, Any] = {
        "kind": kind,
        "description": description.strip(),
        "match": cleaned_match,
    }
    if defaults:
        entry["defaults"] = dict(defaults)
    if tags:
        entry["tags"] = sorted({t.strip().lower() for t in tags if t.strip()})

    reg["devices"][alias] = entry
    save_registry(reg, path)
    return entry


def remove_device(alias: str, path: Optional[pathlib.Path] = None) -> bool:
    alias = validate_alias(alias)
    reg = load_registry(path)
    if alias not in reg["devices"]:
        return False
    del reg["devices"][alias]
    save_registry(reg, path)
    return True


def list_devices(
    path: Optional[pathlib.Path] = None,
    kind: Optional[str] = None,
) -> Dict[str, Any]:
    reg = load_registry(path)
    devices = reg["devices"]
    if kind:
        if kind not in VALID_KINDS:
            raise ValueError(f"Invalid kind {kind!r}. Must be one of: {', '.join(VALID_KINDS)}")
        devices = {k: v for k, v in devices.items() if v.get("kind") == kind}
    return {"schema_version": reg["schema_version"], "devices": devices}


# ---------------------------------------------------------------------------
# Red Team Sanitization / Redaction
# ---------------------------------------------------------------------------


def redact_string(text: str) -> str:
    redacted = MAC_RE.sub("XX:XX:XX:XX:XX:XX", text)
    redacted = HOME_PATH_RE.sub("~", redacted)
    return redacted


def sanitize_data(obj: Any) -> Any:
    """Recursively redact MAC addresses, serials, hostnames, and home paths."""
    if isinstance(obj, dict):
        out: Dict[str, Any] = {}
        for k, v in obj.items():
            if k.lower() in SENSITIVE_KEYS:
                out[k] = "REDACTED"
            else:
                out[k] = sanitize_data(v)
        return out
    if isinstance(obj, list):
        return [sanitize_data(item) for item in obj]
    if isinstance(obj, str):
        return redact_string(obj)
    return obj


# ---------------------------------------------------------------------------
# Read-Only Ubuntu 26.04 Device Scanners
# ---------------------------------------------------------------------------


def _run_cmd(args: Sequence[str], timeout: float = DEFAULT_TIMEOUT_SECONDS) -> Optional[str]:
    """Run a read-only command safely with shell=False and a bounded timeout."""
    try:
        proc = subprocess.run(
            list(args),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            shell=False,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout


def parse_bluetoothctl_devices(output: str) -> List[Dict[str, str]]:
    devices: List[Dict[str, str]] = []
    for line in output.splitlines():
        m = re.match(r"^\s*Device\s+((?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2})\s+(.+?)\s*$", line)
        if m:
            devices.append({"mac": m.group(1).upper(), "name": m.group(2).strip()})
    return devices


def scan_bluetooth_devices(runner: CommandRunner = _run_cmd) -> List[Dict[str, Any]]:
    all_out = runner(["bluetoothctl", "devices"], DEFAULT_TIMEOUT_SECONDS)
    if not all_out:
        return []
    conn_out = runner(["bluetoothctl", "devices", "Connected"], DEFAULT_TIMEOUT_SECONDS) or ""
    connected_macs = {d["mac"] for d in parse_bluetoothctl_devices(conn_out)}
    results: List[Dict[str, Any]] = []
    for d in parse_bluetoothctl_devices(all_out):
        results.append(
            {
                "mac": d["mac"],
                "name": d["name"],
                "connected": d["mac"] in connected_macs,
            }
        )
    return results


def parse_pactl_short_list(output: str, node_type: str) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    for line in output.splitlines():
        parts = line.strip().split("\t")
        if len(parts) < 2:
            continue
        node_id = parts[0].strip()
        name = parts[1].strip()
        state = parts[-1].strip() if len(parts) >= 5 else ""
        items.append(
            {
                "id": node_id,
                "name": name,
                "type": node_type,
                "state": state,
            }
        )
    return items


def scan_audio_devices(runner: CommandRunner = _run_cmd) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    for subcmd, node_type in (("cards", "card"), ("sinks", "sink"), ("sources", "source")):
        out = runner(["pactl", "list", "short", subcmd], DEFAULT_TIMEOUT_SECONDS)
        if out:
            results.extend(parse_pactl_short_list(out, node_type))
    return results


def parse_proc_bus_input_devices(text: str) -> List[Dict[str, Any]]:
    """Parse Linux /proc/bus/input/devices into structured input device entries."""
    devices: List[Dict[str, Any]] = []
    for block in re.split(r"\n\s*\n", text.strip()):
        if not block.strip():
            continue
        name = ""
        vendor = ""
        product = ""
        handlers: List[str] = []
        for line in block.splitlines():
            if line.startswith("I:"):
                vm = re.search(r"Vendor=([0-9A-Fa-f]{4})", line)
                pm = re.search(r"Product=([0-9A-Fa-f]{4})", line)
                if vm:
                    vendor = vm.group(1).lower()
                if pm:
                    product = pm.group(1).lower()
            elif line.startswith("N: Name="):
                name = line.split("=", 1)[1].strip().strip('"')
            elif line.startswith("H: Handlers="):
                handlers = line.split("=", 1)[1].strip().split()
        event_handlers = [h for h in handlers if h.startswith("event")]
        js_handlers = [h for h in handlers if h.startswith("js")]
        event_path = f"/dev/input/{event_handlers[0]}" if event_handlers else ""
        vid_pid = f"{vendor}:{product}" if (vendor and product) else ""
        if name or event_path:
            devices.append(
                {
                    "name": name,
                    "usb_vid_pid": vid_pid,
                    "event_path": event_path,
                    "handlers": handlers,
                    "is_gamepad": bool(js_handlers) or any(
                        tok in name.lower()
                        for tok in ("controller", "gamepad", "xbox", "dualshock", "dualsense", "8bitdo", "joystick")
                    ),
                }
            )
    return devices


def scan_input_devices(
    proc_path: pathlib.Path = pathlib.Path("/proc/bus/input/devices"),
) -> List[Dict[str, Any]]:
    if not proc_path.is_file():
        return []
    try:
        text = proc_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    return parse_proc_bus_input_devices(text)


def parse_lsusb(output: str) -> List[Dict[str, str]]:
    devices: List[Dict[str, str]] = []
    for line in output.splitlines():
        m = re.match(
            r"^\s*Bus\s+(\d+)\s+Device\s+(\d+):\s+ID\s+([0-9A-Fa-f]{4}:[0-9A-Fa-f]{4})\s*(.*)$",
            line,
        )
        if m:
            devices.append(
                {
                    "bus": m.group(1),
                    "device": m.group(2),
                    "usb_vid_pid": m.group(3).lower(),
                    "name": m.group(4).strip(),
                }
            )
    return devices


def scan_usb_devices(runner: CommandRunner = _run_cmd) -> List[Dict[str, str]]:
    out = runner(["lsusb"], DEFAULT_TIMEOUT_SECONDS)
    if not out:
        return []
    return parse_lsusb(out)


def scan_all_devices(
    runner: CommandRunner = _run_cmd,
    proc_input_path: pathlib.Path = pathlib.Path("/proc/bus/input/devices"),
) -> Dict[str, List[Dict[str, Any]]]:
    return {
        "bluetooth": scan_bluetooth_devices(runner=runner),
        "audio": scan_audio_devices(runner=runner),
        "input": scan_input_devices(proc_path=proc_input_path),
        "usb": scan_usb_devices(runner=runner),
    }


# ---------------------------------------------------------------------------
# Live Alias Resolution
# ---------------------------------------------------------------------------


def _matches_pattern(pattern: str, text: str) -> bool:
    if not pattern or not text:
        return False
    return pattern.lower() in text.lower()


def resolve_device(
    alias: str,
    path: Optional[pathlib.Path] = None,
    scan_data: Optional[Dict[str, List[Dict[str, Any]]]] = None,
    runner: CommandRunner = _run_cmd,
) -> Dict[str, Any]:
    """Resolve a registered alias against live devices on the current host."""
    alias = validate_alias(alias)
    reg = load_registry(path)
    if alias not in reg["devices"]:
        raise KeyError(f"Alias {alias!r} is not registered in {path or default_registry_path()}.")

    entry = reg["devices"][alias]
    match_cfg = entry.get("match", {})
    live = scan_data if scan_data is not None else scan_all_devices(runner=runner)

    target_mac = match_cfg.get("mac", "").upper()
    target_mac_underscored = target_mac.replace(":", "_")
    target_vid_pid = match_cfg.get("usb_vid_pid", "").lower()
    input_pat = match_cfg.get("input_name_pattern", "")
    audio_pat = match_cfg.get("audio_name_pattern", "")
    usb_pat = match_cfg.get("usb_name_pattern", "")

    bt_hits = [
        d for d in live.get("bluetooth", [])
        if (target_mac and d.get("mac", "").upper() == target_mac)
        or (audio_pat and _matches_pattern(audio_pat, d.get("name", "")))
    ]
    audio_hits = [
        d for d in live.get("audio", [])
        if (target_mac_underscored and target_mac_underscored in d.get("name", "").upper())
        or (audio_pat and _matches_pattern(audio_pat, d.get("name", "")))
    ]
    input_hits = [
        d for d in live.get("input", [])
        if (target_vid_pid and d.get("usb_vid_pid", "").lower() == target_vid_pid)
        or (input_pat and _matches_pattern(input_pat, d.get("name", "")))
    ]
    usb_hits = [
        d for d in live.get("usb", [])
        if (target_vid_pid and d.get("usb_vid_pid", "").lower() == target_vid_pid)
        or (usb_pat and _matches_pattern(usb_pat, d.get("name", "")))
    ]

    live_event_path = next((d.get("event_path", "") for d in input_hits if d.get("event_path")), "")
    live_mac = next((d.get("mac", "") for d in bt_hits if d.get("mac")), target_mac)
    live_audio_card = next((d.get("name", "") for d in audio_hits if d.get("type") == "card"), "")
    connected = any(d.get("connected") for d in bt_hits) or bool(input_hits or audio_hits or usb_hits)

    return {
        "alias": alias,
        "kind": entry.get("kind"),
        "entry": entry,
        "connected": connected,
        "live_event_path": live_event_path,
        "live_mac": live_mac,
        "live_audio_card": live_audio_card,
        "matched": {
            "bluetooth": bt_hits,
            "audio": audio_hits,
            "input": input_hits,
            "usb": usb_hits,
        },
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="device_registry.py",
        description="Local-only Device Registry for hw-loop (Ubuntu 26.04).",
    )
    parser.add_argument(
        "--registry",
        type=pathlib.Path,
        default=None,
        help="Override local registry path (default: ~/.config/hw-loop/devices.local.json).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_scan = sub.add_parser("scan", help="Scan connected Bluetooth, audio, input, and USB devices.")
    p_scan.add_argument("--kind", choices=VALID_KINDS, default=None)
    p_scan.add_argument("--json", action="store_true", help="Output raw JSON.")
    p_scan.add_argument("--sanitized", action="store_true", help="Redact MACs, serials, and home paths.")

    p_reg = sub.add_parser("register", help="Register or update a logical device alias locally.")
    p_reg.add_argument("alias", help="Logical alias (e.g. primary-headset, main-controller).")
    p_reg.add_argument("--kind", required=True, choices=VALID_KINDS)
    p_reg.add_argument("--mac", default="")
    p_reg.add_argument("--usb-vid-pid", default="")
    p_reg.add_argument("--input-name", default="")
    p_reg.add_argument("--audio-name", default="")
    p_reg.add_argument("--usb-name", default="")
    p_reg.add_argument("--description", default="")
    p_reg.add_argument("--tag", action="append", default=[])

    p_list = sub.add_parser("list", help="List locally registered device aliases.")
    p_list.add_argument("--kind", choices=VALID_KINDS, default=None)
    p_list.add_argument("--json", action="store_true")
    p_list.add_argument("--sanitized", action="store_true")

    p_res = sub.add_parser("resolve", help="Resolve an alias to live device handles on this host.")
    p_res.add_argument("alias")
    p_res.add_argument("--json", action="store_true")
    p_res.add_argument("--sanitized", action="store_true")

    p_rm = sub.add_parser("remove", help="Remove an alias from the local registry.")
    p_rm.add_argument("alias")

    p_exp = sub.add_parser("export-sanitized", help="Export a redacted copy of the registry safe for sharing.")
    p_exp.add_argument("--output", type=pathlib.Path, default=None)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    reg_path = args.registry

    if args.command == "scan":
        data = scan_all_devices()
        if args.kind == "bluetooth_audio":
            data = {"bluetooth": data["bluetooth"], "audio": data["audio"]}
        elif args.kind == "controller_input":
            data = {"input": [d for d in data["input"] if d.get("is_gamepad")], "bluetooth": data["bluetooth"]}
        elif args.kind == "usb_generic":
            data = {"usb": data["usb"]}
        if args.sanitized:
            data = sanitize_data(data)
        print(json.dumps(data, indent=2))
        return 0

    if args.command == "register":
        match = {
            "mac": args.mac,
            "usb_vid_pid": args.usb_vid_pid,
            "input_name_pattern": args.input_name,
            "audio_name_pattern": args.audio_name,
            "usb_name_pattern": args.usb_name,
        }
        entry = register_device(
            alias=args.alias,
            kind=args.kind,
            match=match,
            description=args.description,
            tags=args.tag,
            path=reg_path,
        )
        target = reg_path or default_registry_path()
        print(f"Registered alias {args.alias!r} ({entry['kind']}) in {redact_string(str(target))}")
        return 0

    if args.command == "list":
        data = list_devices(path=reg_path, kind=args.kind)
        if args.sanitized:
            data = sanitize_data(data)
        if args.json:
            print(json.dumps(data, indent=2))
        else:
            devices = data["devices"]
            if not devices:
                print("No devices registered yet. Run `device_registry.py scan` then `register`.")
                return 0
            for alias, entry in sorted(devices.items()):
                desc = f" — {entry['description']}" if entry.get("description") else ""
                print(f"{alias} [{entry.get('kind')}]{desc}")
        return 0

    if args.command == "resolve":
        try:
            result = resolve_device(args.alias, path=reg_path)
        except KeyError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        if args.sanitized:
            result = sanitize_data(result)
        print(json.dumps(result, indent=2))
        return 0 if result["connected"] else 2

    if args.command == "remove":
        removed = remove_device(args.alias, path=reg_path)
        if not removed:
            print(f"Alias {args.alias!r} not found.", file=sys.stderr)
            return 1
        print(f"Removed alias {args.alias!r}.")
        return 0

    if args.command == "export-sanitized":
        sanitized = sanitize_data(load_registry(reg_path))
        encoded = json.dumps(sanitized, indent=2, sort_keys=True) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(encoded, encoding="utf-8")
            print(f"Wrote sanitized registry to {args.output}")
        else:
            print(encoded, end="")
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
