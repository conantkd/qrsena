"""Color palettes: ready-made presets and a palette suggested from a logo.

A suggested palette keeps the logo's hues but enforces contrast against the
paper color, so the QR code still scans and the text stays readable even when
the logo is pale (yellow, pastel) or has no color at all.
"""

from __future__ import annotations

import colorsys
from dataclasses import asdict
from pathlib import Path

from PIL import Image

from .config import Palette

PRESETS: dict[str, Palette] = {
    "cafe": Palette(),
    "forest": Palette(
        primary="#2F8F5B", secondary="#123D27", accent="#1F6E45",
        text_dark="#10261A", text_muted="#4A5D52", background="#FAFDF9", stars="#F2B32C",
    ),
    "ocean": Palette(
        primary="#1F7FC4", secondary="#0B2F57", accent="#155E9C",
        text_dark="#0B1F33", text_muted="#4A5A6B", background="#F9FCFF", stars="#F5A524",
    ),
    "wine": Palette(
        primary="#B03A5B", secondary="#4A0E22", accent="#8C1D3F",
        text_dark="#2B0A16", text_muted="#5E4650", background="#FFFAFB", stars="#F2B32C",
    ),
    "charcoal": Palette(
        primary="#D97830", secondary="#171B20", accent="#C0611C",
        text_dark="#171B20", text_muted="#5B6470", background="#FFFBF5", stars="#F2B32C",
    ),
}

# Minimum contrast ratios (WCAG formula) against the paper color.
QR_CENTER_CONTRAST = 3.0
QR_EDGE_CONTRAST = 7.0
TEXT_CONTRAST = 4.5
DEFAULT_STARS = "#F59E0B"

RGB = tuple[int, int, int]


# ---------------------------------------------------------------- color math
def _hex(rgb: RGB) -> str:
    return "#{:02X}{:02X}{:02X}".format(*rgb)


def _rgb(hex_color: str) -> RGB:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _hls(rgb: RGB) -> tuple[float, float, float]:
    return colorsys.rgb_to_hls(*(c / 255 for c in rgb))


def _from_hls(h: float, lightness: float, s: float) -> RGB:
    r, g, b = colorsys.hls_to_rgb(h, min(max(lightness, 0.0), 1.0), min(max(s, 0.0), 1.0))
    return round(r * 255), round(g * 255), round(b * 255)


def _luminance(rgb: RGB) -> float:
    def channel(c: int) -> float:
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    """WCAG contrast ratio between two hex colors (1 to 21)."""
    la, lb = sorted((_luminance(_rgb(a)), _luminance(_rgb(b))), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _darken_until(rgb: RGB, background: str, target: float) -> RGB:
    """Lower the lightness, keeping the hue, until the contrast reaches ``target``."""
    h, lightness, s = _hls(rgb)
    while contrast(_hex(rgb), background) < target and lightness > 0.04:
        lightness -= 0.02
        rgb = _from_hls(h, lightness, s)
    return rgb


# ---------------------------------------------------------------- extraction
def extract_colors(logo: str | Path | Image.Image, count: int = 6) -> list[dict]:
    """Dominant colors of a logo, ignoring transparent and near-white pixels.

    Returns ``[{"color": "#RRGGBB", "share": 0.42}, ...]`` sorted by share.
    """
    img = logo if isinstance(logo, Image.Image) else Image.open(logo)
    img = img.convert("RGBA")
    img.thumbnail((160, 160))
    raw = img.tobytes()
    pixels = [
        (raw[i], raw[i + 1], raw[i + 2])
        for i in range(0, len(raw), 4)
        # skip transparency and white backgrounds
        if raw[i + 3] >= 128 and min(raw[i], raw[i + 1], raw[i + 2]) <= 235
    ]
    if len(pixels) < 30:
        return []
    strip = Image.new("RGB", (len(pixels), 1))
    strip.putdata(pixels)
    quantized = strip.quantize(colors=max(count, 2) + 2, method=Image.Quantize.MEDIANCUT)
    palette = quantized.getpalette() or []
    found = []
    for n, index in sorted(quantized.getcolors() or [], reverse=True):
        rgb = tuple(palette[index * 3 : index * 3 + 3])
        found.append({"color": _hex(rgb), "share": round(n / len(pixels), 3)})
    return found[:count]


def _is_chromatic(rgb: RGB) -> bool:
    _, lightness, s = _hls(rgb)
    return s > 0.25 and 0.12 < lightness < 0.9


def _hue_distance(a: float, b: float) -> float:
    d = abs(a - b) % 1
    return min(d, 1 - d)


def palette_from_logo(logo: str | Path | Image.Image) -> Palette:
    """Suggest a full flyer palette from a logo's colors.

    The most prominent saturated color becomes the brand color (QR center,
    accents); darker shades of its hue are used for the QR edge and the text;
    a very light tint becomes the paper. A logo with no color (black, gray)
    gets a neutral charcoal palette.
    """
    colors = [(_rgb(c["color"]), c["share"]) for c in extract_colors(logo, count=8)]
    chromatic = [(rgb, share) for rgb, share in colors if _is_chromatic(rgb)]
    if not chromatic:
        return PRESETS["charcoal"]

    brand, _ = max(chromatic, key=lambda item: item[1] * (0.5 + _hls(item[0])[2]))
    h, _, s = _hls(brand)

    background = _hex(_from_hls(h, 0.985, min(s, 0.6)))
    primary = _darken_until(brand, background, QR_CENTER_CONTRAST)
    secondary = _darken_until(_from_hls(h, min(_hls(primary)[1] * 0.55, 0.28), s), background, QR_EDGE_CONTRAST)

    others = [
        (rgb, share)
        for rgb, share in chromatic
        if share >= 0.03 and _hue_distance(_hls(rgb)[0], h) > 0.08
    ]
    accent_source = max(others, key=lambda item: item[1])[0] if others else brand
    accent = _darken_until(accent_source, background, TEXT_CONTRAST)

    stars = DEFAULT_STARS
    for rgb, _share in chromatic:
        hue, lightness, sat = _hls(rgb)
        if 0.08 <= hue <= 0.17 and sat > 0.5:  # a warm yellow/orange in the logo
            stars = _hex(_from_hls(hue, min(max(lightness, 0.45), 0.6), sat))
            break

    return Palette(
        primary=_hex(primary),
        secondary=_hex(secondary),
        accent=_hex(accent),
        text_dark=_hex(_from_hls(h, 0.14, min(s, 0.6))),
        text_muted=_hex(_from_hls(h, 0.33, min(s, 0.25))),
        background=background,
        stars=stars,
    )


def suggest(logo: str | Path | Image.Image) -> dict:
    """Palette plus the colors it was based on, as plain data (for the API and MCP)."""
    return {"palette": asdict(palette_from_logo(logo)), "logo_colors": extract_colors(logo)}
