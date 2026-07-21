---
name: savextube-skin-builder
description: Create, revise, validate, package, or install SaveXTube Desktop visual skins. Use when the user asks for an import-ready SaveXTube skin, holiday/celebrity/team/anime theme, sidebar mascot artwork, `.sxtskin` package, built-in skin, or skin installation.
---

# SaveXTube Skin Builder

Create user-importable SaveXTube Desktop skins by default. A skin is a pure-data `.sxtskin` ZIP package; it changes colors and sidebar artwork without modifying app source.

## Default delivery

Unless the user explicitly says **built-in skin** or asks to modify the app source:

1. Read `docs/CustomSkinFormat.md` in the active SaveXTube repository. If it is unavailable, read [references/custom-skin-format.md](references/custom-skin-format.md).
2. Create `manifest.json` and a transparent `sidebar.png`.
3. Package exactly those two root-level files as `<skin-id>.sxtskin`.
4. Save the final package in the user-requested location. Inside the SaveXTube repository, default to `dist/skins/`; otherwise use the current task's output directory.

Never register a default skin in `SkinID`, modify `SkinManager`, alter localization files, or copy assets into `SaveXTubeDesktop/Resources` for a normal “create skin” request.

## Asset requirements

- Generate original artwork with the environment's available image-generation capability. When an `imagegen` skill is available, read its `SKILL.md` before generating.
- `sidebar.png` must be 512×768, 8-bit RGBA PNG, transparent background, under 4 MiB.
- Keep the character centered, with about 10% safe padding; no text, watermark, UI screenshot, or opaque background.
- Use a light or dark palette with the required contrast ratios from `docs/CustomSkinFormat.md`.

For transparency, generate on a flat chroma-key background with image generation, remove it with the standard helper, inspect the result, and resize only after verifying the subject edges. Reject visible key-color fringe or holes in the subject.

## Manifest and package validation

- Use schema version `1`, a lowercase safe ID, `appearance`, `artwork: "sidebar.png"`, and all 17 required `#RRGGBB` colors.
- The archive may contain only `manifest.json` and `sidebar.png`.
- Use the bundled builder to validate UTF-8 JSON, the 17 colors, contrast ratios, PNG structure, transparent corners, size limits, non-ZIP64 layout, and archive round-trip:

  ```bash
  SXT_SKILL_DIR="<directory-containing-this-SKILL.md>"
  python3 "$SXT_SKILL_DIR/scripts/build_skin.py" \
    --manifest <path/to/manifest.json> \
    --sidebar <path/to/sidebar.png> \
    --out <path/to/skin.sxtskin>
  ```

- Do not pass `--force` unless replacement of that exact output file is authorized.
- Report the absolute package path, validation result, final image prompt, generation tool or mode when available, and how to import it: **Settings → General → Appearance → My Skins → Import**.

## Application smoke test

Treat SaveXTube's package importer as the final authority when the source repository is available. The smoke-test entrypoint is compiled only with `SAVEXTUBE_INTERNAL_SMOKE_TESTING`; do not run a normal app binary with the smoke argument.

Build an isolated internal-test binary without replacing the repository's normal build cache:

```bash
swift build \
  --package-path <savextube-repository> \
  --scratch-path <temporary-build-dir> \
  -Xswiftc -DSAVEXTUBE_INTERNAL_SMOKE_TESTING \
  --product SaveXTubeDesktop
```

Then rerun the builder with the resulting binary:

```bash
python3 "$SXT_SKILL_DIR/scripts/build_skin.py" \
  --manifest <path/to/manifest.json> \
  --sidebar <path/to/sidebar.png> \
  --out <path/to/skin.sxtskin> \
  --smoke-binary <temporary-build-dir>/<target-triple>/debug/SaveXTubeDesktop \
  --force
```

Use `--force` here only to replace the package just created in the same workflow. The builder refuses binaries that do not contain the internal skin smoke-test entrypoint.

## Built-in skin exception

Only when the user explicitly requests an in-app built-in skin:

1. Add its `SkinID`, `SkinDefinition`, localized strings, menu exposure, and bundle artwork.
2. Add or update skin contract tests.
3. Build the macOS product to ensure resources are copied.

## Install or replace the macOS app

When the user explicitly asks to replace the application directory:

1. Build through `./script/build_and_run.sh --verify`.
2. Confirm `/Applications/SaveXTube Desktop.app` is the target.
3. Move the existing app to a timestamped sibling backup before copying the freshly built bundle from `dist/run/SaveXTube Desktop.app`.
4. Verify the copied app’s version, bundle resource, and code signature. Report the backup path.
