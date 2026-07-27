# Codex Pet v1 format

The package is a ZIP containing exactly:

```text
pet.json
spritesheet.webp
```

The spritesheet has 8 columns and 9 rows. SaveXTube maps rows to Idle, Run
Right, Run Left, Waving, Jumping, Failed, Waiting, Running, and Review. The
manifest requires `id`, `displayName`, `description`, and
`spritesheetPath: "spritesheet.webp"`. Optional `creator` and `sourcePage`
values are provenance metadata and are not executable content.

Each 8×9 cell must contain exactly one complete character with transparent
padding. A source contact sheet with a different row/column count is not a
valid Codex Pet sheet until it is normalized. Validate light-colored head and
body regions on a dark background; checkerboard pixels in an opaque image are
not transparency.
