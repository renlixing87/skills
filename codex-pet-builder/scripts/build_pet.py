#!/usr/bin/env python3
"""Build a pure-data Codex Pet v1 package from a single image or 8x9 sheet."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import tempfile
import zipfile
from pathlib import Path

from PIL import Image


ID_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MAX_PIXELS = 16_777_216
MAX_SHEET_BYTES = 10 * 1024 * 1024
MAX_PACKAGE_BYTES = 12 * 1024 * 1024


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--mode", choices=("single", "animated", "sheet"), default="single")
    parser.add_argument("--id", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--description", required=True)
    parser.add_argument("--creator")
    parser.add_argument("--source-page")
    parser.add_argument("--frame-width", type=int, default=96)
    parser.add_argument("--frame-height", type=int, default=96)
    parser.add_argument("--output", type=Path)
    return parser.parse_args()


def fail(message: str) -> "NoReturn":
    raise SystemExit(f"error: {message}")


def build_sheet(args: argparse.Namespace) -> Image.Image:
    if not args.image.is_file():
        fail(f"image does not exist: {args.image}")
    if args.frame_width <= 0 or args.frame_height <= 0:
        fail("frame dimensions must be positive")
    if args.frame_width * 8 > 4096 or args.frame_height * 9 > 4096:
        fail("the 8x9 sheet must be no larger than 4096x4096")

    try:
        source = Image.open(args.image)
        source.load()
    except Exception as exc:  # Pillow exposes several decoder-specific errors.
        fail(f"unable to decode source image: {exc}")
    source = source.convert("RGBA")

    sheet_width = args.frame_width * 8
    sheet_height = args.frame_height * 9
    if sheet_width * sheet_height > MAX_PIXELS:
        fail("the spritesheet exceeds the pixel limit")

    if args.mode == "sheet":
        if source.size != (sheet_width, sheet_height):
            fail(
                f"sheet mode requires {sheet_width}x{sheet_height}, got {source.width}x{source.height}"
            )
        return source

    if args.mode == "animated":
        # Build a lightweight, deterministic animation from one transparent
        # character. This keeps the package pure data while giving each state
        # visibly distinct motion when no hand-authored sheet is available.
        source.thumbnail(
            (max(1, int(args.frame_width * 0.84)), max(1, int(args.frame_height * 0.84))),
            Image.Resampling.LANCZOS,
        )
        base = Image.new("RGBA", (args.frame_width, args.frame_height), (0, 0, 0, 0))
        base.alpha_composite(source, ((args.frame_width - source.width) // 2, (args.frame_height - source.height) // 2))
        sheet = Image.new("RGBA", (sheet_width, sheet_height), (0, 0, 0, 0))
        for row in range(9):
            for column in range(8):
                phase = 2 * math.pi * column / 8
                if row == 1:
                    dx, dy, angle = round(4 * math.sin(phase)), 0, round(3 * math.sin(phase))
                elif row == 2:
                    dx, dy, angle = -round(4 * math.sin(phase)), 0, -round(3 * math.sin(phase))
                elif row == 4:
                    dx, dy, angle = 0, -abs(round(5 * math.sin(phase))), round(4 * math.sin(phase))
                elif row == 5:
                    dx, dy, angle = 0, 2, round(8 * math.sin(phase))
                elif row == 7:
                    dx, dy, angle = round(3 * math.sin(phase)), round(math.sin(phase)), round(4 * math.sin(phase))
                else:
                    dx, dy, angle = 0, round(2 * math.sin(phase)), round(5 * math.sin(phase))
                frame = base.rotate(angle, Image.Resampling.BICUBIC, expand=False)
                sheet.alpha_composite(frame, (column * args.frame_width + dx, row * args.frame_height + dy))
        return sheet

    # Single-image mode intentionally repeats one frame. It never guesses how to
    # remove a background, so users retain control over transparency.
    cell = Image.new("RGBA", (args.frame_width, args.frame_height), (0, 0, 0, 0))
    source.thumbnail(
        (max(1, int(args.frame_width * 0.84)), max(1, int(args.frame_height * 0.84))),
        Image.Resampling.LANCZOS,
    )
    cell.alpha_composite(source, ((args.frame_width - source.width) // 2, (args.frame_height - source.height) // 2))
    sheet = Image.new("RGBA", (sheet_width, sheet_height), (0, 0, 0, 0))
    for row in range(9):
        for column in range(8):
            sheet.alpha_composite(cell, (column * args.frame_width, row * args.frame_height))
    return sheet


def main() -> int:
    args = parse_args()
    if not ID_PATTERN.fullmatch(args.id):
        fail("--id must use lowercase letters, digits, and hyphens")
    if not args.name.strip() or len(args.name) > 80:
        fail("--name must be 1–80 characters")
    if not args.description.strip() or len(args.description) > 500:
        fail("--description must be 1–500 characters")
    if args.source_page and not args.source_page.startswith("https://"):
        fail("--source-page must be an HTTPS URL")

    sheet = build_sheet(args)
    output = args.output or Path.cwd() / f"{args.id}.codex-pet.zip"
    output = output.expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)

    manifest = {
        "id": args.id,
        "displayName": args.name.strip(),
        "description": args.description.strip(),
        "spritesheetPath": "spritesheet.webp",
    }
    if args.creator and args.creator.strip():
        manifest["creator"] = args.creator.strip()
    if args.source_page:
        manifest["sourcePage"] = args.source_page

    with tempfile.TemporaryDirectory(prefix="codex-pet-builder-") as temp_dir:
        root = Path(temp_dir)
        manifest_path = root / "pet.json"
        sheet_path = root / "spritesheet.webp"
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        sheet.save(sheet_path, format="WEBP", lossless=True, method=6)
        if sheet_path.stat().st_size > MAX_SHEET_BYTES:
            fail("the encoded spritesheet exceeds 10 MiB")
        with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            archive.write(manifest_path, "pet.json")
            archive.write(sheet_path, "spritesheet.webp")

    if output.stat().st_size > MAX_PACKAGE_BYTES:
        fail("the package exceeds 12 MiB")
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    print(f"created: {output}")
    print(f"sheet: {sheet.width}x{sheet.height} ({args.frame_width}x{args.frame_height} frames)")
    print(f"sha256: {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
