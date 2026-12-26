# ⭐ QRseña

<!-- mcp-name: io.github.conantkd/qrsena -->

[![Tests](https://github.com/conantkd/qrsena/actions/workflows/tests.yml/badge.svg)](https://github.com/conantkd/qrsena/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-F2B32C.svg)](LICENSE)
[![PyPI](https://img.shields.io/pypi/v/qrsena?color=F2B32C)](https://pypi.org/project/qrsena/)
[![MCP server](https://img.shields.io/badge/MCP-server-D97830.svg)](#3-mcp-server-for-ai-agents)

**Styled QR codes and print-ready flyers that ask customers for Google reviews.**

### 👉 [Try it online: qrsena.arepabytes.tech](https://qrsena.arepabytes.tech/en/) · [En español](https://qrsena.arepabytes.tech/)

Free, no sign-up. You can also run it yourself: a local web app with live preview, the command line, a Claude skill, a Claude Code plugin, or let any AI agent do it through **MCP**.

<p align="center">
  <a href="https://qrsena.arepabytes.tech/en/"><img src="docs/flyer-example.png" alt="Two A5 review flyers on an A4 sheet, with styled QR codes" width="720"></a>
</p>

## Why QRseña

- 🎨 **On-brand QR codes:** rounded modules, color gradient and your logo in a round badge.
- 🖨️ **Ready for the print shop:** A4 sheets with two A5 flyers to cut, and A5 posters with bleed and crop marks. Plus PNG and SVG QR codes.
- ✅ **Scan check before you print:** every QR is decoded after styling, also at small size. Low contrast or a broken code is reported before you print 500 flyers.
- 🏪 **Any number of locations:** one QR and one flyer per branch.
- 🤖 **Works with AI agents:** an MCP server for Claude, Cursor and any MCP client.
- 🌎 **Spanish and English** texts out of the box.
- 🔒 **Private:** run it locally and your logo and links never leave your computer. The online version deletes generated files after about 10 minutes.
- ⚖️ **Follows Google's review policies:** the default texts never offer rewards for reviews or ask only happy customers.

## Install

Nothing to install for the [online version](https://qrsena.arepabytes.tech/en/). To run it yourself you need Python 3.12+. With [uv](https://docs.astral.sh/uv/):

```bash
uv tool install qrsena
```

Or with pip: `pip install qrsena`. To try it without installing: `uvx qrsena ui`.

## 1. Local web app

```bash
qrsena ui
```

Opens `http://127.0.0.1:8000` (Spanish, or English at `/en/`). It guides you in three steps (business, locations, design), or shows everything on one page if you prefer, with the flyer preview updating as you go. Colors are suggested from the logo, or pick a ready-made palette and fine-tune each color. Download everything as a `.zip`.

## 2. Command line

Describe the brand in a JSON file (see [`examples/cafe-la-arepa.json`](examples/cafe-la-arepa.json)):

```json
{
  "brand_name": "Café La Arepa",
  "logo": "cafe-la-arepa-logo.png",
  "language": "es",
  "palette": { "primary": "#EB8219", "secondary": "#732D0A", "background": "#FFFDF9" },
  "locations": [
    { "name": "Sede Centro", "link": "https://g.page/r/XXXX/review" },
    { "name": "Sede Norte", "link": "ChIJN1t_tDeuEmsRUsoyG83frY4" }
  ]
}
```

```bash
qrsena build examples/cafe-la-arepa.json -o output/
qrsena qr "https://g.page/r/XXXX/review" --logo logo.png -o qr.png   # a single QR
qrsena link ChIJN1t_tDeuEmsRUsoyG83frY4                              # Place ID -> review link
qrsena palette logo.png                                              # suggest colors from a logo
qrsena fonts                                                         # fonts you can use
```

A location's `link` can be the review link from your Google Business Profile (**Read reviews → Get more reviews**, `g.page/r/.../review`) or a **Place ID** ([find yours here](https://developers.google.com/maps/documentation/places/web-service/place-id)).

## 3. MCP server for AI agents

[MCP (Model Context Protocol)](https://modelcontextprotocol.io) lets AI assistants use local tools. Add QRseña and just ask:

> *"Make review flyers for Panadería Rosa, locations Centro and Norte, with this logo, in green tones."*

**Claude Desktop:** add this to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "qrsena": {
      "command": "uvx",
      "args": ["qrsena", "mcp"]
    }
  }
}
```

**Claude Code:**

```bash
claude mcp add qrsena -- uvx qrsena mcp
```

It is also listed in the [official MCP Registry](https://registry.modelcontextprotocol.io) as `io.github.conantkd/qrsena`, and on [Glama](https://glama.ai/mcp/servers/@conantkd/qrsena).

<a href="https://glama.ai/mcp/servers/@conantkd/qrsena"><img width="380" height="200" src="https://glama.ai/mcp/servers/@conantkd/qrsena/badge" alt="qrsena MCP server on Glama" /></a>

Tools it exposes:

| Tool | What it does |
|---|---|
| `build_review_kit` | Builds the full kit (A4, A5, PNG, SVG) for a brand and its locations, with a scan check per QR |
| `render_pdf_page` | Renders a page of a generated PDF so the agent can show you the design |
| `suggest_palette_from_logo` | Suggests flyer colors from a logo, adjusted so the QR still scans |
| `list_preset_palettes` | Ready-made palettes (cafe, forest, ocean, wine, charcoal) |
| `get_review_link` | Turns a Google Place ID into a direct review link |
| `create_qr_code` | One styled QR code PNG, checked after styling |
| `verify_qr_code` | Decodes an existing QR image and confirms where it points |
| `list_fonts` | Fonts available on this machine |

Files are written to `~/QRsena/<brand>` unless the agent passes `out_dir`.

## 4. Claude skill (claude.ai, no install)

Use QRseña right inside [claude.ai](https://claude.ai), on the web or your phone:

1. Download `qrsena-skill.zip` from the [latest release](https://github.com/conantkd/qrsena/releases/latest).
2. In Claude, open **Settings → Capabilities** and make sure code execution is on.
3. Under **Skills**, upload the zip.
4. Ask: *"Hazme volantes para pedir reseñas de mi restaurante"*, and attach your logo.

The skill bundles the engine and only needs Pillow and ReportLab. Claude's code environment usually has them, and installs them when it does not.

## 5. Claude Code plugin (skill + MCP server)

```
/plugin install qrsena --marketplace conantkd/qrsena
```

Or in two steps:

```
/plugin marketplace add conantkd/qrsena
/plugin install qrsena@arepabytes
```

The plugin adds the skill and starts the MCP server with `uvx`, so [uv](https://docs.astral.sh/uv/) must be installed.

## Self-hosting the web app

A multi-arch Docker image (amd64 and arm64) is published with every release:

```bash
docker run --rm -p 127.0.0.1:8000:8000 ghcr.io/conantkd/qrsena
```

For a public server, [`deploy/`](deploy/) has a `docker-compose.yml` that puts the app behind
[Caddy](https://caddyserver.com) (automatic HTTPS), a `Caddyfile` with security headers, and
`setup-vm.sh`, which prepares a fresh Ubuntu 24.04 server (Docker, firewall, automatic updates).
In public mode the app limits requests per IP, caps logo size and number of locations, renders
previews in memory and deletes generated kits after 10 minutes. Settings, all optional:

| Variable | Default | Meaning |
|---|---|---|
| `QRSENA_PUBLIC` | `1` in the image | Turn on rate limits and trust the proxy's client IP |
| `QRSENA_BASE_URL` | empty | Public URL, used for canonical links, Open Graph and the sitemap |
| `QRSENA_JOB_TTL` | `600` | Seconds before a generated kit is deleted |
| `QRSENA_MAX_LOGO_MB` | `5` | Largest logo upload |
| `QRSENA_MAX_LOCATIONS` | `20` | Locations per kit |
| `QRSENA_PREVIEWS_PER_MINUTE` / `QRSENA_BUILDS_PER_MINUTE` | `40` / `6` | Per-IP limits |
| `QRSENA_MAX_CONCURRENT` | `2` | Renders running at the same time |

## Python API

```python
from qrsena import BrandConfig, build

config = BrandConfig.from_file("examples/cafe-la-arepa.json")
result = build(config, "output/")
print(result.ok, result.files, result.warnings)
```

## Development

```bash
git clone https://github.com/conantkd/qrsena && cd qrsena
uv sync
uv run pytest
uv run qrsena ui
```

Package the Claude skill with `uv run python tools/build_skill.py` (creates `dist/qrsena-skill.zip`).

Ideas welcome: new layouts (table tents, stickers, Instagram stories), more languages, NFC tags. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE) · Made by [Luis Miguel Chaves](https://github.com/conantkd) at [ArepaBytes](https://arepabytes.tech/) 🇨🇴
