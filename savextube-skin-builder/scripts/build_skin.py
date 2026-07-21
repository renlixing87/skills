#!/usr/bin/env python3
"""Validate and package a SaveXTube Desktop custom skin."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import zipfile


MAX_ARCHIVE_BYTES = 8 * 1024 * 1024
MAX_EXPANDED_BYTES = 6 * 1024 * 1024
MAX_MANIFEST_BYTES = 64 * 1024
MAX_ARTWORK_BYTES = 4 * 1024 * 1024
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
IDENTIFIER_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,63}$")
COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
LANGUAGE_RE = re.compile(r"^[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*$")
RESERVED_IDENTIFIERS = {"classic", "auroraObsidian", "porcelainMint"}
COLOR_FIELDS = {
    "windowBackground",
    "contentBackground",
    "sidebarStart",
    "sidebarEnd",
    "toolbarBackground",
    "cardBackground",
    "cardBorder",
    "primaryText",
    "secondaryText",
    "accent",
    "secondaryAccent",
    "success",
    "danger",
    "warning",
    "info",
    "purple",
    "teal",
}
ALLOWED_MANIFEST_FIELDS = {
    "schemaVersion",
    "id",
    "name",
    "description",
    "localizedNames",
    "localizedDescriptions",
    "appearance",
    "artwork",
    "colors",
}


class SkinValidationError(ValueError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SkinValidationError(message)


def require_regular_file(path: Path, label: str) -> None:
    require(path.is_file(), f"{label} does not exist or is not a regular file: {path}")
    require(not path.is_symlink(), f"{label} must not be a symbolic link: {path}")


def relative_luminance(color: str) -> float:
    channels = [int(color[index : index + 2], 16) / 255 for index in (1, 3, 5)]
    linear = [
        value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4
        for value in channels
    ]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast_ratio(first: str, second: str) -> float:
    first_luminance = relative_luminance(first)
    second_luminance = relative_luminance(second)
    return (max(first_luminance, second_luminance) + 0.05) / (
        min(first_luminance, second_luminance) + 0.05
    )


def validate_localizations(value: object, field: str, maximum_length: int, allow_empty: bool) -> None:
    if value is None:
        return
    require(isinstance(value, dict), f"{field} must be an object when present")
    for language, localized in value.items():
        require(isinstance(language, str) and LANGUAGE_RE.fullmatch(language) is not None,
                f"{field} contains an invalid BCP-47 language key: {language!r}")
        require(isinstance(localized, str), f"{field}[{language!r}] must be a string")
        require(allow_empty or bool(localized), f"{field}[{language!r}] must not be empty")
        require(len(localized) <= maximum_length,
                f"{field}[{language!r}] exceeds {maximum_length} characters")


def load_and_validate_manifest(path: Path) -> tuple[dict, bytes, dict[str, float]]:
    require_regular_file(path, "manifest")
    manifest_bytes = path.read_bytes()
    require(len(manifest_bytes) <= MAX_MANIFEST_BYTES, "manifest.json exceeds 64 KiB")
    try:
        manifest_text = manifest_bytes.decode("utf-8")
    except UnicodeDecodeError as error:
        raise SkinValidationError("manifest.json must be valid UTF-8") from error
    try:
        manifest = json.loads(manifest_text)
    except json.JSONDecodeError as error:
        raise SkinValidationError(f"manifest.json is invalid JSON: {error}") from error

    require(isinstance(manifest, dict), "manifest.json root must be an object")
    unexpected = set(manifest) - ALLOWED_MANIFEST_FIELDS
    require(not unexpected, f"manifest.json contains unexpected fields: {sorted(unexpected)}")
    required = {"schemaVersion", "id", "name", "appearance", "artwork", "colors"}
    missing = required - set(manifest)
    require(not missing, f"manifest.json is missing required fields: {sorted(missing)}")
    require(manifest["schemaVersion"] == 1, "schemaVersion must equal 1")

    identifier = manifest["id"]
    require(isinstance(identifier, str) and IDENTIFIER_RE.fullmatch(identifier) is not None,
            "id must match ^[a-z0-9][a-z0-9._-]{2,63}$")
    require(identifier not in RESERVED_IDENTIFIERS, f"id is reserved: {identifier}")

    name = manifest["name"]
    require(isinstance(name, str) and bool(name.strip()), "name must be a non-empty string")
    require(len(name) <= 60, "name exceeds 60 characters")
    description = manifest.get("description")
    require(description is None or isinstance(description, str), "description must be a string")
    require(description is None or len(description) <= 200, "description exceeds 200 characters")
    validate_localizations(manifest.get("localizedNames"), "localizedNames", 60, False)
    validate_localizations(
        manifest.get("localizedDescriptions"), "localizedDescriptions", 200, True
    )

    require(manifest["appearance"] in {"light", "dark"}, "appearance must be light or dark")
    require(manifest["artwork"] == "sidebar.png", "artwork must equal sidebar.png")
    colors = manifest["colors"]
    require(isinstance(colors, dict), "colors must be an object")
    require(set(colors) == COLOR_FIELDS,
            f"colors must contain exactly the 17 required fields; got {sorted(colors)}")
    for field, color in colors.items():
        require(isinstance(color, str) and COLOR_RE.fullmatch(color) is not None,
                f"colors.{field} must use #RRGGBB")

    ratios = {
        "primary/content": contrast_ratio(colors["primaryText"], colors["contentBackground"]),
        "primary/card": contrast_ratio(colors["primaryText"], colors["cardBackground"]),
        "secondary/content": contrast_ratio(colors["secondaryText"], colors["contentBackground"]),
        "accent/content": contrast_ratio(colors["accent"], colors["contentBackground"]),
    }
    require(ratios["primary/content"] >= 4.5, "primaryText/contentBackground contrast is below 4.5:1")
    require(ratios["primary/card"] >= 4.5, "primaryText/cardBackground contrast is below 4.5:1")
    require(ratios["secondary/content"] >= 3.0, "secondaryText/contentBackground contrast is below 3:1")
    require(ratios["accent/content"] >= 3.0, "accent/contentBackground contrast is below 3:1")
    return manifest, manifest_bytes, ratios


def load_and_validate_sidebar(path: Path) -> bytes:
    require_regular_file(path, "sidebar artwork")
    data = path.read_bytes()
    require(len(data) <= MAX_ARTWORK_BYTES, "sidebar.png exceeds 4 MiB")
    require(len(data) >= 29 and data[:8] == PNG_SIGNATURE, "sidebar.png is not a PNG")
    width, height, bit_depth, color_type, compression, filtering, _interlace = struct.unpack(
        ">IIBBBBB", data[16:29]
    )
    require((width, height) == (512, 768), "sidebar.png must be exactly 512x768")
    require(bit_depth == 8 and color_type == 6,
            "sidebar.png must use 8-bit RGBA PNG color type 6")
    require(compression == 0 and filtering == 0, "sidebar.png uses unsupported PNG settings")

    try:
        from PIL import Image
    except ImportError as error:
        raise SkinValidationError(
            "Pillow is required to validate corner transparency; install it with `python3 -m pip install pillow`"
        ) from error
    try:
        with Image.open(path) as image:
            image.load()
            require(image.format == "PNG", "sidebar artwork must be PNG")
            require(image.mode == "RGBA", "sidebar.png must decode as RGBA")
            require(image.size == (512, 768), "sidebar.png must decode as 512x768")
            corners = ((0, 0), (511, 0), (0, 767), (511, 767))
            require(all(image.getpixel(point)[3] <= 12 for point in corners),
                    "all four sidebar.png corners must be transparent")
    except SkinValidationError:
        raise
    except Exception as error:
        raise SkinValidationError(f"sidebar.png cannot be decoded: {error}") from error
    return data


def build_archive(out: Path, manifest_bytes: bytes, sidebar_bytes: bytes, force: bool) -> None:
    require(out.suffix.lower() == ".sxtskin", "output filename must end in .sxtskin")
    if out.exists():
        require(force, f"output already exists: {out} (pass --force only when replacement is authorized)")
        require(out.is_file() and not out.is_symlink(), f"refusing to replace unsafe output path: {out}")
        out.unlink()
    out.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(out, "w", allowZip64=False) as archive:
        manifest_info = zipfile.ZipInfo("manifest.json")
        manifest_info.compress_type = zipfile.ZIP_DEFLATED
        manifest_info.external_attr = 0o100644 << 16
        sidebar_info = zipfile.ZipInfo("sidebar.png")
        sidebar_info.compress_type = zipfile.ZIP_STORED
        sidebar_info.external_attr = 0o100644 << 16
        archive.writestr(manifest_info, manifest_bytes)
        archive.writestr(sidebar_info, sidebar_bytes)

    require(out.stat().st_size <= MAX_ARCHIVE_BYTES, "generated archive exceeds 8 MiB")
    with zipfile.ZipFile(out, "r", allowZip64=False) as archive:
        infos = archive.infolist()
        require([info.filename for info in infos] == ["manifest.json", "sidebar.png"],
                "generated archive contains unexpected entries")
        require(all(info.compress_type in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED} for info in infos),
                "generated archive uses an unsupported compression method")
        require(sum(info.file_size for info in infos) <= MAX_EXPANDED_BYTES,
                "generated archive expands beyond 6 MiB")
        require(archive.read("manifest.json") == manifest_bytes, "manifest archive round-trip failed")
        require(archive.read("sidebar.png") == sidebar_bytes, "sidebar archive round-trip failed")


def run_smoke_test(binary: Path, package: Path, identifier: str) -> None:
    require_regular_file(binary, "SaveXTube smoke-test binary")
    require(binary.stat().st_mode & 0o111 != 0, f"smoke-test binary is not executable: {binary}")
    require(
        b"--smoke-test-skin-package" in binary.read_bytes(),
        "SaveXTube binary does not contain the skin smoke-test entrypoint; rebuild current sources first",
    )
    try:
        result = subprocess.run(
            [str(binary), "--smoke-test-skin-package", str(package.resolve())],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise SkinValidationError("SaveXTube smoke test timed out after 30 seconds") from error
    combined = "\n".join(part for part in (result.stdout, result.stderr) if part)
    expected = f"skin_package_smoke=PASS id={identifier}"
    require(expected in combined, f"SaveXTube smoke test failed:\n{combined.strip()}")
    print(expected)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path, help="Source manifest JSON")
    parser.add_argument("--sidebar", required=True, type=Path, help="Source 512x768 RGBA PNG")
    parser.add_argument("--out", required=True, type=Path, help="Output .sxtskin path")
    parser.add_argument("--smoke-binary", type=Path, help="Optional SaveXTube executable")
    parser.add_argument("--force", action="store_true", help="Replace an existing output file")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        manifest, manifest_bytes, ratios = load_and_validate_manifest(args.manifest)
        sidebar_bytes = load_and_validate_sidebar(args.sidebar)
        build_archive(args.out, manifest_bytes, sidebar_bytes, args.force)
        print(f"package_contract=PASS id={manifest['id']}")
        print("png=512x768 RGBA8 transparent-corners")
        print("contrast=" + ", ".join(f"{key}:{value:.2f}" for key, value in ratios.items()))
        print(f"output={args.out.resolve()}")
        if args.smoke_binary:
            run_smoke_test(args.smoke_binary, args.out, manifest["id"])
        return 0
    except (OSError, SkinValidationError, zipfile.BadZipFile) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
