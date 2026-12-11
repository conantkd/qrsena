# Contributing to QRseña

Thanks for helping! Issues and pull requests are welcome, in English or Spanish.

## Setup

```bash
git clone https://github.com/conantkd/qrsena && cd qrsena
uv sync
uv run pytest
```

Try your change in the web UI with `uv run qrsena ui`.

## Where things live

| Path | What |
|---|---|
| `src/qrsena/qr.py` | Styled QR code (gradient, rounded modules, logo badge) |
| `src/qrsena/validate.py` | Scan check with zxing-cpp |
| `src/qrsena/layouts.py` | PDF layouts drawn with ReportLab |
| `src/qrsena/config.py` | Config model and default texts per language |
| `src/qrsena/mcp_server.py` | MCP server for AI agents |
| `src/qrsena/web/` | Local web UI |
| `skills/qrsena/` | Claude skill; `tools/build_skill.py` packages it |

## Good first contributions

- New layouts: folding table tent, round sticker, Instagram story (1080×1920 PNG).
- More languages: add an entry to `TEXTS` in `config.py` and to `MESSAGES` in `validate.py`.
- NFC: output the link ready to write on NFC tags.

## Rules for flyer texts

Default texts must follow Google's review policies: no rewards for reviews, and no asking only satisfied customers.

## Pull requests

- Add or update tests in `tests/`.
- Keep the engine free of heavy dependencies: the Claude skill bundles it and needs only Pillow and ReportLab.
