---
name: drawio
description: Always use when user asks to create, generate, draw, or design a diagram, flowchart, architecture diagram, ER diagram, sequence diagram, class diagram, network diagram, mockup, wireframe, or UI sketch, or mentions draw.io, drawio, drawoi, .drawio files, or diagram export to PNG/SVG/PDF.
---

# Draw.io Diagram Skill

Generate draw.io diagrams as native `.drawio` files. Optionally export to PNG, SVG, or PDF with the diagram XML embedded (so the exported file remains editable in draw.io).

## How to create a diagram

1. **Generate draw.io XML** in mxGraphModel format for the requested diagram
2. **Write the XML** to a `.drawio` file in the current working directory using the Write tool
3. **If the user requested an export format** (png, svg, pdf), locate the draw.io CLI (see below), export with `--embed-diagram`, then delete the source `.drawio` file. If the CLI is not found, keep the `.drawio` file and tell the user they can install the draw.io desktop app to enable export, or open the `.drawio` file directly
4. **Open the result** — the exported file if exported, or the `.drawio` file otherwise. If the open command fails, print the file path so the user can open it manually

## Choosing the output format

Check the user's request for a format preference. Examples:

- `/drawio create a flowchart` → `flowchart.drawio`
- `/drawio png flowchart for login` → `login-flow.drawio.png`
- `/drawio svg: ER diagram` → `er-diagram.drawio.svg`
- `/drawio pdf architecture overview` → `architecture-overview.drawio.pdf`

If no format is mentioned, just write the `.drawio` file and open it in draw.io. The user can always ask to export later.

### Supported export formats

| Format | Embed XML | Notes |
|--------|-----------|-------|
| `png` | Yes (`-e`) | Viewable everywhere, editable in draw.io |
| `svg` | Yes (`-e`) | Scalable, editable in draw.io |
| `pdf` | Yes (`-e`) | Printable, editable in draw.io |
| `jpg` | No | Lossy, no embedded XML support |

PNG, SVG, and PDF all support `--embed-diagram` — the exported file contains the full diagram XML, so opening it in draw.io recovers the editable diagram.

## draw.io CLI

The draw.io desktop app includes a command-line interface for exporting.

### Locating the CLI

First, detect the environment, then locate the CLI accordingly:

#### WSL2 (Windows Subsystem for Linux)

WSL2 is detected when `/proc/version` contains `microsoft` or `WSL`:

```bash
grep -qi microsoft /proc/version 2>/dev/null && echo "WSL2"
```

On WSL2, use the Windows draw.io Desktop executable via `/mnt/c/...`:

```bash
DRAWIO_CMD=`/mnt/c/Program Files/draw.io/draw.io.exe`
```

The backtick quoting is required to handle the space in `Program Files` in bash.

If draw.io is installed in a non-default location, check common alternatives:

```bash
# Default install path
`/mnt/c/Program Files/draw.io/draw.io.exe`

# Per-user install (if the above does not exist)
`/mnt/c/Users/$WIN_USER/AppData/Local/Programs/draw.io/draw.io.exe`
```

#### macOS

```bash
/Applications/draw.io.app/Contents/MacOS/draw.io
```

#### Linux (native)

```bash
drawio   # typically on PATH via snap/apt/flatpak
```

#### Windows (native, non-WSL2)

```
"C:\Program Files\draw.io\draw.io.exe"
```

Use `which drawio` (or `where drawio` on Windows) to check if it's on PATH before falling back to the platform-specific path.

### Export command

```bash
drawio -x -f <format> -e -b 10 -o <output> <input.drawio>
```

**WSL2 example:**

```bash
`/mnt/c/Program Files/draw.io/draw.io.exe` -x -f png -e -b 10 -o diagram.drawio.png diagram.drawio
```

Key flags:
- `-x` / `--export`: export mode
- `-f` / `--format`: output format (png, svg, pdf, jpg)
- `-e` / `--embed-diagram`: embed diagram XML in the output (PNG, SVG, PDF only)
- `-o` / `--output`: output file path
- `-b` / `--border`: border width around diagram (default: 0)
- `-t` / `--transparent`: transparent background (PNG only)
- `-s` / `--scale`: scale the diagram size
- `--width` / `--height`: fit into specified dimensions (preserves aspect ratio)
- `-a` / `--all-pages`: export all pages (PDF only)
- `-p` / `--page-index`: select a specific page (1-based)

### Opening the result

| Environment | Command |
|-------------|---------|
| macOS | `open <file>` |
| Linux (native) | `xdg-open <file>` |
| WSL2 | `cmd.exe /c start "" "$(wslpath -w <file>)"` |
| Windows | `start <file>` |

**WSL2 notes:**
- `wslpath -w <file>` converts a WSL2 path (e.g. `/home/user/diagram.drawio`) to a Windows path (e.g. `C:\Users\...`). This is required because `cmd.exe` cannot resolve `/mnt/c/...` style paths.
- The empty string `""` after `start` is required to prevent `start` from interpreting the filename as a window title.

**WSL2 example:**

```bash
cmd.exe /c start "" "$(wslpath -w diagram.drawio)"
```

## File naming

- Use a descriptive filename based on the diagram content (e.g., `login-flow`, `database-schema`)
- Use lowercase with hyphens for multi-word names
- For export, use double extensions: `name.drawio.png`, `name.drawio.svg`, `name.drawio.pdf` — this signals the file contains embedded diagram XML
- After a successful export, delete the intermediate `.drawio` file — the exported file contains the full diagram

## XML format

A `.drawio` file is native mxGraphModel XML. Always generate XML directly — Mermaid and CSV formats require server-side conversion and cannot be saved as native files.

### Basic structure

Every diagram must have this structure:

```xml
<mxGraphModel adaptiveColors="auto">
  <root>
    <mxCell id="0"/>
    <mxCell id="1" parent="0"/>
    <!-- Diagram cells go here with parent="1" -->
  </root>
</mxGraphModel>
```

- Cell `id="0"` is the root layer
- Cell `id="1"` is the default parent layer
- All diagram elements use `parent="1"` unless using multiple layers

## SVG icons

For architecture, cloud, system, network, and UI diagrams, prefer meaningful SVG icons alongside concise labels instead of text-only boxes when icons improve scanability.

### Icon selection order

Do not rely on a fixed icon pack or one saved icon. Infer needed component types from the user's diagram request, then find or create suitable SVG icons in this order:

1. Existing user-provided SVG files or icon URLs.
2. Official vendor/project SVG marks or brand assets for well-known technologies.
3. Public mirrors of official logos only when the official site/repository is hard to fetch, and the source confirms it came from the official project/vendor.
4. Iconfont search when iconfont access/cookies are available.
5. Simple custom SVG symbols when no reliable external icon is available.
6. Plain labeled draw.io shapes when an icon would be misleading.

Use product/project logos only for specific technologies such as OpenStack, Kubernetes, Docker, VMware, Linux, Windows, Redis, PostgreSQL, or Kafka. For generic roles such as database, cache, queue, API gateway, file store, user, service, monitoring, and security, prefer simple generic icons. Avoid decorative wordmark SVGs in dense diagrams because they become unreadable at small sizes.

### Icon query aliases

Build per-component search queries instead of one global search. Prefer exact technology names first, then aliases:

| Component | Queries |
|-----------|---------|
| OpenStack | `openstack`, `open stack` |
| Kubernetes | `kubernetes`, `k8s` |
| Docker | `docker`, `container` |
| API Gateway | `api gateway`, `gateway`, `api` |
| PostgreSQL | `postgresql`, `postgres`, `database` |
| Redis | `redis`, `cache` |
| Kafka | `kafka`, `message queue`, `mq` |
| Object Storage | `oss`, `s3`, `object storage` |
| User | `user`, `person` |
| Monitoring | `monitor`, `metrics`, `observability` |

### Iconfont API pattern

When iconfont cookies are available, confirm site/API access before depending on iconfont results. The current search endpoint is:

```text
POST https://www.iconfont.cn/api/icon/search.json
Content-Type: application/x-www-form-urlencoded; charset=UTF-8
Body: q=<keyword>&sortType=updated_at&page=1&pageSize=10&fromCollection=-1&fills=
```

The response data usually contains `data.icons[].show_svg`. Prefer simple single-symbol icons over long wordmarks. Do not use iconfont results for well-known technology logos until official/vendor/project logo lookup has failed.

### SVG normalization

Before embedding an SVG in draw.io:

- Keep the `viewBox`.
- Prefer path-based SVG.
- Remove external scripts, remote images, event handlers, and unnecessary metadata.
- Preserve brand colors for official/vendor logos.
- Use the diagram palette for generic icons.
- If the SVG is too complex, embed it as an image cell rather than trying to convert it into mxGraph paths.

### Embedding SVG icons in draw.io XML

Use regular mxCell rectangles, text, and edges for the editable diagram structure. Add icons as separate image cells inside the same parent/container so the user can move and resize them in draw.io.

For SVG icons, URL-encode the cleaned SVG and use a `shape=image` style with a `data:image/svg+xml` URL:

```xml
<mxCell id="icon-api-gateway" value="" style="shape=image;verticalLabelPosition=bottom;verticalAlign=top;imageAspect=1;aspect=fixed;image=data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%2064%2064%22%3E...%3C/svg%3E;" vertex="1" parent="1">
  <mxGeometry x="120" y="80" width="32" height="32" as="geometry"/>
</mxCell>
```

Place the label as a separate text cell or as part of the surrounding node cell. Do not put raw unescaped SVG XML directly into an XML attribute. Escape XML attribute characters after URL encoding if needed.

## Layout quality rules

When redrawing an existing diagram as editable draw.io shapes, do not embed the source PNG as the main diagram. Use editable rectangles, text, edges, and independent SVG/image icon cells. Apply these layout rules before final export:

### Same-level card sizing

- For same-level cards arranged in one row or peer group, use the card with the most content as the standard height.
- Shorter-content cards must use the same outer-card height and align to the same top and bottom edges.
- Titles, icons, and content starting positions must share a common grid across the peer group.
- Extra space in shorter cards should remain as bottom padding, not shrink the outer card.

### Container padding

- Outer containers must visibly contain inner groups and must be larger than the inner content area.
- The last inner row must not touch, overlap, or visually merge with the outer border.
- Preserve clear bottom padding under the last inner group.
- If an outer section or card is made taller, move connected lower sections and arrows to preserve spacing.

### Text alignment

- Module titles, section names, labels, and compact tags default to centered alignment.
- Use left alignment only for true list content, such as bullet lists inside a card.
- Left-side layer panels should use centered visual alignment unless the source clearly requires otherwise.
- Text must not be clipped, touch borders, or overflow its containing box.

### Density and spacing

- Multi-line text boxes must be sized for the longest text in their peer group.
- Do not let the last line sit on the border; reserve bottom padding.
- Do not allow icons, labels, or buttons to resize or shift surrounding layout.
- In compact button/tag rows, center the icon and text as one visual group.

### Layer spacing and arrows

- Maintain clear vertical space between major layer sections.
- Arrows must not overlap, touch, or visually merge with section borders.
- When a layer height changes, move adjacent layers and arrows together rather than compressing the gap.

### Final visual check

After exporting a preview PNG, inspect for these issues and fix them before responding:

- Same-row peer cards with unequal heights.
- Outer frames touching inner frames or final rows.
- Text not centered where it should be centered.
- List text clipped, cropped, or touching a border.
- Arrows touching borders.
- Icon/text groups visually drifting out of alignment.
- A fix applied to one instance but not to the same pattern elsewhere.

## XML reference

For the complete draw.io XML reference including common styles, edge routing, containers, layers, tags, metadata, dark mode colors, and XML well-formedness rules, fetch and follow the instructions at:
https://raw.githubusercontent.com/jgraph/drawio-mcp/main/shared/xml-reference.md

## Troubleshooting

| Problem | Cause | Solution |
|---------|-------|----------|
| draw.io CLI not found | Desktop app not installed or not on PATH | Keep the `.drawio` file and tell the user to install the draw.io desktop app, or open the file manually |
| Export produces empty/corrupt file | Invalid XML (e.g. double hyphens in comments, unescaped special characters) | Validate XML well-formedness before writing; see the XML well-formedness section below |
| Diagram opens but looks blank | Missing root cells `id="0"` and `id="1"` | Ensure the basic mxGraphModel structure is complete |
| Edges not rendering | Edge mxCell is self-closing (no child mxGeometry element) | Every edge must have `<mxGeometry relative="1" as="geometry" />` as a child element |
| File won't open after export | Incorrect file path or missing file association | Print the absolute file path so the user can open it manually |

## CRITICAL: XML well-formedness

- **NEVER include ANY XML comments (`<!-- -->`) in the output.** XML comments are strictly forbidden — they waste tokens, can cause parse errors, and serve no purpose in diagram XML.
- Escape special characters in attribute values: `&amp;`, `&lt;`, `&gt;`, `&quot;`
- Always use unique `id` values for each `mxCell`
