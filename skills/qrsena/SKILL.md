---
name: qrsena
description: Creates styled QR codes and print-ready PDF flyers that ask customers for Google reviews (A4 sheets with two A5 flyers, A5 posters, PNG/SVG QR codes), with the business logo and brand colors, for one or many locations, and checks that every QR scans. Use when someone asks for a Google review QR, review flyers or posters, "déjanos tu opinión" / "califícanos en Google" signs, QR para reseñas, volantes o carteles de reseñas, or a way to get more Google reviews for a shop, restaurant or office.
---

# QRseña: Google review QR codes and flyers

Reply in the user's language. Default flyer texts exist in Spanish (`es`) and English (`en`).

## 1. Gather what you need

Ask only for what is missing:

- **Business name** (printed in the footer).
- **Locations**: a name for each (for example "Sede Norte") and its review link. Accept either:
  - the review link from Google Business Profile, like `https://g.page/r/XXXX/review`, or
  - a Google **Place ID** (like `ChIJN1t_tDeuEmsRUsoyG83frY4`), which becomes a direct review link.
  If the user has neither, explain: in Google Business Profile (on a computer, search their business name on Google while signed in as the owner) choose **"Read reviews" → "Get more reviews"** and copy the link. In Spanish the buttons are **"Leer opiniones" → "Obtener más opiniones"** (Latin America) or **"Leer reseñas" → "Consigue más reseñas"** (Spain). Or find the Place ID with Google's Place ID Finder: https://developers.google.com/maps/documentation/places/web-service/place-id
- **Logo** (optional): an uploaded PNG or JPG. It is cropped to a circle.
- **Colors** (optional): brand colors as hex. If the user names colors in words, choose matching hex values. If they give only a logo, you may pick colors that match it.
- **Language** of the flyer texts and optional custom **title** / **subtitle**.

**Policy guardrail:** Google forbids offering rewards for reviews and asking only happy customers ("review gating"). Never write titles or subtitles like "Leave 5 stars and get a free coffee" or "If you liked it, review us". If the user asks for that, explain the policy briefly and suggest a neutral text.

## 2. Build

### If the `qrsena` MCP tools are available (Claude Code plugin, Claude Desktop)

Call `build_review_kit` with the brand, locations, logo path, palette, language and texts. Then call `render_pdf_page` on the A5 PDF to show the design. Use `suggest_palette_from_logo` or `list_preset_palettes` for colors, `get_review_link` to turn a Place ID into a link, `create_qr_code` for a single QR code and `verify_qr_code` to check an existing QR image.

### Otherwise (claude.ai and other code environments)

Write a JSON config and run the bundled script:

```json
{
  "brand_name": "Café La Arepa",
  "logo": "/path/to/logo.png",
  "language": "es",
  "title": null,
  "subtitle": null,
  "palette": {
    "primary": "#EB8219",
    "secondary": "#732D0A",
    "accent": "#9A3412",
    "text_dark": "#3B1A04",
    "text_muted": "#5C4434",
    "background": "#FFFDF9",
    "stars": "#F59E0B"
  },
  "locations": [
    {"name": "Sede Centro", "link": "https://g.page/r/XXXX/review"},
    {"name": "Sede Norte", "link": "ChIJN1t_tDeuEmsRUsoyG83frY4"}
  ]
}
```

```bash
python scripts/qrsena_build.py config.json --out OUTPUT_DIR
```

- `OUTPUT_DIR` must be a folder the user can download from. In claude.ai that is `/mnt/user-data/outputs`; uploaded files (the logo) are usually in `/mnt/user-data/uploads`.
- Options: `--formats a4,a5,png,svg` (default: all), `--preview` to also save a PNG of the first A5 page.
- The script prints a JSON result with `files`, `scans` (one per location) and `warnings`.
- It needs Pillow and ReportLab. If either is missing, install it (`pip install pillow reportlab`) and retry.
- Before the first build, try `pip install zxing-cpp pypdfium2`: the first lets the script verify that every QR scans, the second renders the preview. If the install fails (no network), build anyway; the script reports what it could not check.

Palette keys: `primary` and `secondary` are the QR gradient center and edge, `accent` colors the location label and "scan here", `text_dark` the title, `text_muted` the subtitle and hints, `background` the paper, `stars` the five stars.

## 3. Check and report

- Read `scans` and `warnings` before answering. If a QR does not scan (`ok: false`) or may fail small (`ok_small: false`), **say so first** and fix it: make `primary`/`secondary` darker or `background` lighter, then build again.
- If `checked` is false, the environment could not decode QR codes: tell the user to scan one with a phone before printing.
- Show the preview image when you have one, list the files with what each is for:
  - `*-flyers-a4.pdf`: A4 landscape sheets with two A5 flyers each, to print at home and cut in half.
  - `*-posters-a5.pdf`: one A5 poster per location, with bleed and crop marks, for a print shop.
  - `*-qr.png` / `*-qr.svg`: the QR codes alone (SVG scales without losing quality, without gradient or logo).
- Printing tip: keep the QR at least 4 cm wide and print in color on matte paper.
