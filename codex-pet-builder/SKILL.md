---
name: codex-pet-builder
description: Create, normalize, validate, and package user-defined SaveXTube/Codex Pet v1 pets from a character image or pose grid. Use for pet.json, 8×9 spritesheet.webp, animated Codex Pets, checkerboard/background removal, malformed pose grids, or .codex-pet.zip exports.
---

# Codex Pet Builder

Create a pure-data Codex Pet v1 package that SaveXTube can import. Never place scripts, executables, fonts, network URLs, or extra files inside the package.

## Workflow

1. Ask for or infer a stable lowercase hyphenated ID, display name, short description, and optional author/source page. If the user asks for a new visual, use the image-generation tool to create a transparent character image.
2. Choose one input mode:
   - `single`: one transparent character image. The builder places the same character in all 72 cells, producing a safe static pet.
   - `animated`: fallback motion from one image. It applies whole-image transforms and is only suitable for a deliberately simple placeholder.
   - `sheet`: an authored 8-column × 9-row spritesheet. Use this for proper animation: keep the body anchored and animate only the hand, head, or other intended regions. Preserve the animation and require dimensions divisible into 8×9 cells.
3. For a non-standard pose grid, run `scripts/normalize_pose_grid.py` first. Supply the actual source column/row counts. Add `--equal-grid --solid-background` for evenly spaced columns on a uniform background when row spacing may vary; otherwise let the tool detect pose bounds. Use `--background-removal rembg` only when the user authorizes background removal or explicitly asks to repair an opaque/checkerboard source. Process opaque contact sheets per cell rather than removing the background from the entire sheet. Never use grayscale thresholding for white or black-and-white characters.
4. Run `scripts/build_pet.py --mode sheet` with the normalized image and metadata. Use 96×96 frames by default.
5. Inspect both the dark-background full-sheet preview and enlarged first-frame preview. Confirm the head, ears, limbs, and light-colored body regions remain connected; every cell must contain one complete character and no neighboring fragments.
6. Report the output `.codex-pet.zip` path and import it from SaveXTube Settings → Floating Download → Import. The ZIP must contain exactly `pet.json` and `spritesheet.webp` at its root.

## Packaging rules

- `id` must match `^[a-z0-9]+(?:-[a-z0-9]+)*$` and be unique to the user's pet.
- `displayName` is at most 80 characters; `description` is non-empty and at most 500 characters.
- `spritesheetPath` is exactly `spritesheet.webp`.
- The final sheet is exactly 8 columns × 9 rows, no larger than 4096×4096 and 16,777,216 pixels.
- Keep the package below 12 MiB and the spritesheet below 10 MiB.
- Preserve author and source page in the manifest only when supplied; these are provenance fields consumed by SaveXTube's installer.
- Reject an opaque source when no foreground-removal method is selected. Do not silently key out white/gray pixels.

## Command template

```bash
python3 scripts/build_pet.py \
  --image /absolute/path/pet.png \
  --mode animated \
  --id moon-cat \
  --name "Moon Cat" \
  --description "A quiet moonlit download companion." \
  --creator "Your Name" \
  --output /absolute/path/moon-cat.codex-pet.zip
```

Use `--mode single` for a static pet, `--mode animated` only for a simple whole-image placeholder, or `--mode sheet` for a proper authored 8×9 sheet with localized motion. The script validates the WebP it writes and prints the package path, dimensions, and SHA-256.

For a malformed or non-standard pose grid, normalize it before packaging:

```bash
python3.14 scripts/normalize_pose_grid.py \
  --image /absolute/path/poses.png \
  --source-columns 7 \
  --source-rows 8 \
  --background-removal rembg \
  --output /absolute/path/spritesheet.png \
  --preview /absolute/path/preview.jpg \
  --frame-preview /absolute/path/frame-preview.jpg
```
