#!/usr/bin/env python3
"""Encode an image as a base64 data URI, save a .base64.txt file, and embed it into JSON templates."""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import sys
from pathlib import Path

MIME_FALLBACKS = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".svg": "image/svg+xml",
    ".webp": "image/webp",
    ".gif": "image/gif",
}


def detect_mime_type(image_path: Path) -> str:
    """Return the MIME type for an image path."""
    ext = image_path.suffix.lower()
    if ext in MIME_FALLBACKS:
        return MIME_FALLBACKS[ext]
    guessed, _ = mimetypes.guess_type(str(image_path))
    return guessed or "image/png"


def embed_into_json(
    json_path: Path,
    image_name: str,
    data_uri: str,
    scaling: str,
    transparency: int,
    dry_run: bool,
) -> str:
    """Embed the base64 data URI into a Power BI theme or PBIR layout template JSON."""
    raw_text = json_path.read_text(encoding="utf-8-sig")
    data = json.loads(raw_text)

    if isinstance(data, dict) and "canvas" in data and isinstance(data["canvas"], dict):
        kind = "PBIR layout template (canvas.backgroundImage)"
        data["canvas"]["backgroundImage"] = {
            "name": image_name,
            "scaling": scaling,
            "url": data_uri,
        }
    elif isinstance(data, dict):
        kind = 'Power BI theme (visualStyles.page."*".background)'
        visual_styles = data.setdefault("visualStyles", {})
        page_styles = visual_styles.setdefault("page", {})
        wildcard_page = page_styles.setdefault("*", {})
        wildcard_page["background"] = [
            {
                "image": {
                    "name": image_name,
                    "scaling": scaling,
                    "url": data_uri,
                },
                "transparency": transparency,
            }
        ]
    else:
        raise ValueError(f"Unsupported JSON root type in {json_path}: {type(data).__name__}")

    if not dry_run:
        formatted = json.dumps(data, indent=2) + "\n"
        json.loads(formatted)  # Verify valid JSON before/after write
        json_path.write_text(formatted, encoding="utf-8")

    return kind


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Convert an image to a base64 data URI, save <name>.base64.txt, and embed into JSON templates."
    )
    parser.add_argument("-i", "--image", required=True, help="Path to source image file.")
    parser.add_argument(
        "-j",
        "--json",
        dest="json_files",
        nargs="+",
        default=[],
        help="One or more target .json template/theme files.",
    )
    parser.add_argument(
        "--scaling",
        default="Fit",
        choices=["Fit", "Fill", "Normal"],
        help="Image scaling mode (default: Fit).",
    )
    parser.add_argument(
        "--transparency",
        type=int,
        default=0,
        help="Background transparency 0-100 for Power BI theme JSONs (default: 0).",
    )
    parser.add_argument(
        "--text-out",
        help="Custom output path for the base64 text file (defaults to <image_dir>/<image_stem>.base64.txt).",
    )
    parser.add_argument(
        "--no-text",
        action="store_true",
        help="Skip writing the standalone .base64.txt file.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview actions without writing files.",
    )
    args = parser.parse_args()

    image_path = Path(args.image)
    if not image_path.is_file():
        print(f"Error: image file not found: {image_path}", file=sys.stderr)
        return 1

    mime = detect_mime_type(image_path)
    b64 = base64.b64encode(image_path.read_bytes()).decode("ascii")
    data_uri = f"data:{mime};base64,{b64}"

    prefix = "[DRY RUN] " if args.dry_run else ""
    print(f"{prefix}Encoded {image_path} ({mime}, {len(b64)} base64 chars)")

    if not args.no_text:
        text_path = Path(args.text_out) if args.text_out else image_path.with_name(f"{image_path.stem}.base64.txt")
        if not args.dry_run:
            text_path.write_text(data_uri + "\n", encoding="utf-8")
        print(f"{prefix}Saved base64 text -> {text_path}")

    for json_arg in args.json_files:
        json_path = Path(json_arg)
        if not json_path.is_file():
            print(f"Error: JSON file not found: {json_path}", file=sys.stderr)
            return 1
        kind = embed_into_json(
            json_path=json_path,
            image_name=image_path.name,
            data_uri=data_uri,
            scaling=args.scaling,
            transparency=args.transparency,
            dry_run=args.dry_run,
        )
        print(f"{prefix}Embedded into {json_path} [{kind}]")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
