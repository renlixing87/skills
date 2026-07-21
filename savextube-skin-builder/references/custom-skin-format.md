# SaveXTube Desktop Custom Skin Contract

Use this bundled reference when the repository's current `docs/CustomSkinFormat.md` is unavailable.

## Package layout and limits

An `.sxtskin` file is a non-ZIP64 ZIP archive whose root contains exactly:

```text
manifest.json
sidebar.png
```

- Archive size: at most 8 MiB.
- Expanded size: at most 6 MiB.
- `manifest.json`: UTF-8 JSON, at most 64 KiB, `schemaVersion` equal to `1`.
- `sidebar.png`: at most 4 MiB, exactly `512×768`, 8-bit RGBA PNG with transparent corners.
- Identifier: 3–64 characters matching `^[a-z0-9][a-z0-9._-]{2,63}$` and not a built-in identifier.
- Appearance: `light` or `dark`.
- Artwork field: exactly `sidebar.png`.
- Archive methods: stored or deflated; no encryption, symbolic links, unsafe paths, duplicate files, or extra entries.

The built-in identifiers are `classic`, `auroraObsidian`, and `porcelainMint`.

## Artwork composition

The artwork is decorative and displayed at up to about `160×280 pt`. Center the subject, retain roughly 10% safe padding, use a strong small-size silhouette, and omit text, buttons, screenshots, brand watermarks, and opaque backgrounds.

## Manifest constraints

- `name`: non-empty, at most 60 characters.
- `description`: optional, at most 200 characters.
- `localizedNames`: optional BCP-47 keys; every value non-empty and at most 60 characters.
- `localizedDescriptions`: optional BCP-47 keys; every value at most 200 characters.
- Every color must use `#RRGGBB`.
- Primary text versus content and card backgrounds: at least 4.5:1.
- Secondary text and accent versus content background: at least 3:1.

All 17 color fields are required:

```text
windowBackground
contentBackground
sidebarStart
sidebarEnd
toolbarBackground
cardBackground
cardBorder
primaryText
secondaryText
accent
secondaryAccent
success
danger
warning
info
purple
teal
```

## Manifest template

```json
{
  "schemaVersion": 1,
  "id": "example.neon-courier",
  "name": "Neon Courier",
  "description": "A sample dark skin for SaveXTube Desktop.",
  "localizedNames": {
    "zh-Hans": "霓虹信使",
    "en": "Neon Courier"
  },
  "localizedDescriptions": {
    "zh-Hans": "SaveXTube Desktop 深色自定义皮肤示例。"
  },
  "appearance": "dark",
  "artwork": "sidebar.png",
  "colors": {
    "windowBackground": "#07111F",
    "contentBackground": "#07111F",
    "sidebarStart": "#0B1B31",
    "sidebarEnd": "#07111F",
    "toolbarBackground": "#0A1728",
    "cardBackground": "#0E1B2D",
    "cardBorder": "#243A57",
    "primaryText": "#EAF2FF",
    "secondaryText": "#96A8C2",
    "accent": "#2E8BFF",
    "secondaryAccent": "#8B5CF6",
    "success": "#35C76F",
    "danger": "#FF5A5F",
    "warning": "#FF9F43",
    "info": "#2E8BFF",
    "purple": "#8B5CF6",
    "teal": "#20C7D9"
  }
}
```
