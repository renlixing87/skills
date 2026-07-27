#!/usr/bin/env python3
"""Normalize a non-standard pose grid into a transparent Codex Pet 8x9 sheet."""

from __future__ import annotations

import argparse
import hashlib
import statistics
from pathlib import Path

from PIL import Image


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--source-columns", type=int, required=True)
    parser.add_argument("--source-rows", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--preview", type=Path)
    parser.add_argument("--frame-preview", type=Path)
    parser.add_argument("--background-removal", choices=("none", "rembg"), default="none")
    parser.add_argument("--equal-grid", action="store_true", help="crop evenly spaced source cells instead of detecting pose bounds")
    parser.add_argument("--solid-background", action="store_true", help="detect uneven row bounds against the corner background color")
    parser.add_argument("--frame-width", type=int, default=96)
    parser.add_argument("--frame-height", type=int, default=96)
    parser.add_argument("--review-row", type=int, default=0)
    return parser.parse_args()


def fail(message: str) -> "NoReturn":
    raise SystemExit(f"error: {message}")


def foreground_groups(
    source: Image.Image, y0: int, y1: int, expected: int, transparent_source: bool
) -> list[tuple[int, int]]:
    width = source.width
    projection: list[int] = []
    for x in range(width):
        count = 0
        for y in range(y0, y1):
            red, green, blue, alpha = source.getpixel((x, y))
            is_foreground = alpha > 20 if transparent_source else (
                min(red, green, blue) < 185 or max(red, green, blue) - min(red, green, blue) > 28
            )
            if is_foreground:
                count += 1
        projection.append(count)
    active = [x for x, count in enumerate(projection) if count >= 3]
    if not active:
        fail("no foreground objects detected in a source row")
    groups: list[tuple[int, int]] = []
    start = previous = active[0]
    for x in active[1:]:
        if x - previous > 8:
            groups.append((start, previous))
            start = x
        previous = x
    groups.append((start, previous))
    if len(groups) != expected:
        fail(f"expected {expected} poses in a row, detected {len(groups)}")
    return groups


def fit_frame(subject: Image.Image, width: int, height: int) -> Image.Image:
    alpha = subject.getchannel("A")
    bounding_box = alpha.getbbox()
    if bounding_box is None:
        fail("background removal produced an empty frame")
    subject = subject.crop(bounding_box)
    subject.thumbnail((max(1, int(width * 0.92)), max(1, int(height * 0.92))), Image.Resampling.LANCZOS)
    frame = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    frame.alpha_composite(subject, ((width - subject.width) // 2, (height - subject.height) // 2))
    return frame


def solid_background_row_bounds(source: Image.Image, columns: int, rows: int) -> list[tuple[int, int]]:
    background = source.getpixel((0, 0))[:3]

    def is_foreground(x: int, y: int) -> bool:
        pixel = source.getpixel((x, y))[:3]
        return sum((pixel[index] - background[index]) ** 2 for index in range(3)) > 45 ** 2

    column_groups: list[list[tuple[int, int]]] = []
    for column in range(columns):
        x0 = round(column * source.width / columns)
        x1 = round((column + 1) * source.width / columns)
        active = [
            y for y in range(source.height)
            if sum(is_foreground(x, y) for x in range(x0, x1)) >= 3
        ]
        groups: list[tuple[int, int]] = []
        if active:
            start = previous = active[0]
            for y in active[1:]:
                if y - previous > 4:
                    groups.append((start, previous))
                    start = y
                previous = y
            groups.append((start, previous))
        if len(groups) != rows:
            fail(f"expected {rows} pose rows in column {column}, detected {len(groups)}")
        column_groups.append(groups)
    return [
        (
            round(statistics.median(groups[row][0] for groups in column_groups)),
            round(statistics.median(groups[row][1] for groups in column_groups)),
        )
        for row in range(rows)
    ]


def main() -> int:
    args = parse_args()
    if not args.image.is_file():
        fail(f"image does not exist: {args.image}")
    if not 1 <= args.source_columns <= 8 or not 1 <= args.source_rows <= 9:
        fail("source grid must be no larger than 8 columns by 9 rows")
    if not 0 <= args.review_row < args.source_rows:
        fail("--review-row is outside the source grid")
    source = Image.open(args.image).convert("RGBA")
    transparent_source = source.getchannel("A").getextrema() != (255, 255)
    if args.solid_background and not args.equal_grid:
        fail("--solid-background requires --equal-grid")
    detected_rows = (
        solid_background_row_bounds(source, args.source_columns, args.source_rows)
        if args.solid_background else None
    )

    remove_background = None
    session = None
    if args.background_removal == "rembg":
        try:
            from rembg import new_session, remove
        except ImportError:
            fail("rembg is required for an opaque/checkerboard source; use a Python environment with rembg installed")
        session = new_session("u2net")
        remove_background = remove

    rows: list[list[Image.Image]] = []
    for row in range(args.source_rows):
        if detected_rows is not None:
            detected_y0, detected_y1 = detected_rows[row]
            y0 = max(0, detected_y0 - 10)
            y1 = min(source.height, detected_y1 + 11)
        else:
            y0 = round(row * source.height / args.source_rows)
            y1 = round((row + 1) * source.height / args.source_rows)
        groups = (
            [
                (round(column * source.width / args.source_columns), round((column + 1) * source.width / args.source_columns))
                for column in range(args.source_columns)
            ]
            if args.equal_grid
            else foreground_groups(source, y0, y1, args.source_columns, transparent_source)
        )
        frames: list[Image.Image] = []
        for x0, x1 in groups:
            crop = source.crop((x0, y0, x1, y1)) if args.equal_grid else source.crop(
                (max(0, x0 - 14), y0, min(source.width, x1 + 15), y1)
            )
            if remove_background is not None:
                crop = remove_background(
                    crop,
                    session=session,
                    alpha_matting=True,
                    alpha_matting_foreground_threshold=240,
                    alpha_matting_background_threshold=10,
                    alpha_matting_erode_size=5,
                ).convert("RGBA")
            elif crop.getchannel("A").getextrema() == (255, 255):
                fail("source is opaque; use --background-removal rembg or supply genuine transparency")
            frames.append(fit_frame(crop, args.frame_width, args.frame_height))
        while len(frames) < 8:
            frames.append(frames[-1].copy())
        rows.append(frames)
    while len(rows) < 9:
        rows.append([frame.copy() for frame in rows[args.review_row]])

    sheet = Image.new("RGBA", (args.frame_width * 8, args.frame_height * 9), (0, 0, 0, 0))
    hashes: list[str] = []
    for row, frames in enumerate(rows):
        for column, frame in enumerate(frames):
            bounding_box = frame.getchannel("A").getbbox()
            if bounding_box is None or bounding_box[0] <= 0 or bounding_box[1] <= 0 \
                    or bounding_box[2] >= args.frame_width or bounding_box[3] >= args.frame_height:
                fail(f"frame {row},{column} is empty or touches a cell edge")
            sheet.alpha_composite(frame, (column * args.frame_width, row * args.frame_height))
            hashes.append(hashlib.sha256(frame.tobytes()).hexdigest())

    args.output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.output)
    if args.preview:
        args.preview.parent.mkdir(parents=True, exist_ok=True)
        preview = Image.new("RGBA", sheet.size, (20, 23, 32, 255))
        preview.alpha_composite(sheet)
        preview.convert("RGB").save(args.preview, quality=94)
    if args.frame_preview:
        args.frame_preview.parent.mkdir(parents=True, exist_ok=True)
        frame = sheet.crop((0, 0, args.frame_width, args.frame_height)).resize((384, 384), Image.Resampling.NEAREST)
        preview = Image.new("RGBA", frame.size, (20, 23, 32, 255))
        preview.alpha_composite(frame)
        preview.convert("RGB").save(args.frame_preview, quality=95)
    print(f"created: {args.output.resolve()}")
    print(f"sheet: {sheet.width}x{sheet.height}; frames: 72; unique: {len(set(hashes))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
