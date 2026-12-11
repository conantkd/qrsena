"""Printable layouts drawn with ReportLab."""

from __future__ import annotations

import math
from pathlib import Path
from typing import BinaryIO

from PIL import Image, ImageOps
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

from .config import BrandConfig, Location
from .qr import _circle_mask

A5 = (419.53, 595.28)
A4_LANDSCAPE = (841.89, 595.28)
BLEED = 18


def _spaced(text: str) -> str:
    """'Sede Norte' -> 'S E D E   N O R T E', the letter-spaced label style."""
    return "   ".join(" ".join(word) for word in text.strip().upper().split())


def _centered(c: canvas.Canvas, x: float, y: float, text: str, font: str, size: float, max_width: float) -> None:
    """Draw centered text, shrinking it until it fits ``max_width``."""
    while size > 6 and stringWidth(text, font, size) > max_width:
        size -= 0.5
    c.setFont(font, size)
    c.drawCentredString(x, y, text)


def _star(c: canvas.Canvas, cx: float, cy: float, r_outer: float, fill: str) -> None:
    r_inner = r_outer * 0.42
    points = []
    for i in range(10):
        angle = math.pi / 2 + i * math.pi / 5
        r = r_outer if i % 2 == 0 else r_inner
        points.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    c.setFillColor(HexColor(fill))
    c.setStrokeColor(HexColor(fill))
    c.setLineWidth(0.6)
    path = c.beginPath()
    path.moveTo(*points[0])
    for point in points[1:]:
        path.lineTo(*point)
    path.close()
    c.drawPath(path, fill=1, stroke=1)


def crop_marks(c: canvas.Canvas, x: float, y: float, w: float, h: float, length: float = 14, offset: float = 4) -> None:
    c.setStrokeColor(HexColor("#9CA3AF"))
    c.setLineWidth(0.6)
    for cx, sx in ((x, -1), (x + w, 1)):
        for cy, sy in ((y, -1), (y + h, 1)):
            c.line(cx + sx * offset, cy, cx + sx * (offset + length), cy)
            c.line(cx, cy + sy * offset, cx, cy + sy * (offset + length))


def round_logo(path: str | Path, size_px: int = 400) -> Image.Image:
    logo = ImageOps.fit(Image.open(path).convert("RGBA"), (size_px, size_px), Image.Resampling.LANCZOS)
    out = Image.new("RGBA", (size_px, size_px), (255, 255, 255, 0))
    out.paste(logo, (0, 0), mask=_circle_mask(size_px))
    return out


def draw_flyer(
    c: canvas.Canvas,
    x: float,
    y: float,
    w: float,
    h: float,
    config: BrandConfig,
    location: Location,
    qr_img: Image.Image,
    fonts: tuple[str, str],
) -> None:
    """Draw one A5-proportioned review flyer with its bottom-left corner at (x, y)."""
    bold, regular = fonts
    p = config.palette
    cx = x + w / 2
    max_w = w - 48

    c.setFillColor(HexColor(p.background))
    c.rect(x, y, w, h, fill=1, stroke=0)

    if config.logo and Path(config.logo).exists():
        size = 56
        c.drawImage(ImageReader(round_logo(config.logo)), cx - size / 2, y + h - 76, size, size, mask="auto")

    c.setFillColor(HexColor(p.accent))
    _centered(c, cx, y + h - 100, _spaced(location.name), bold, 13, max_w)

    c.setFillColor(HexColor(p.text_dark))
    _centered(c, cx, y + h - 128, config.text("title"), bold, 20, max_w)

    spacing = 18
    for i in range(5):
        _star(c, cx - 2 * spacing + i * spacing, y + h - 146, 7.5, p.stars)

    c.setFillColor(HexColor(p.text_muted))
    _centered(c, cx, y + h - 166, config.text("subtitle"), regular, 9.5, max_w)

    qr_size = 196
    qr_y = y + (h - qr_size) / 2 - 12
    c.drawImage(ImageReader(qr_img), cx - qr_size / 2, qr_y, qr_size, qr_size, mask="auto")

    c.setFillColor(HexColor(p.accent))
    _centered(c, cx, qr_y - 20, _spaced(config.text("scan")), bold, 12, max_w)
    c.setFillColor(HexColor(p.text_muted))
    _centered(c, cx, qr_y - 34, config.text("scan_hint"), regular, 9.5, max_w)

    footer_y = y + 50
    c.setFillColor(HexColor(p.text_dark))
    _centered(c, cx, footer_y + 14, config.text("thanks"), bold, 11, max_w)
    c.setFillColor(HexColor(p.text_muted))
    _centered(c, cx, footer_y, _spaced(config.brand_name), regular, 8.5, max_w)

    c.setFillColor(HexColor(p.primary))
    c.roundRect(cx - 30, footer_y - 12, 60, 2, radius=1, fill=1, stroke=0)


def _target(path: Path | BinaryIO):
    return str(path) if isinstance(path, (str, Path)) else path


def build_a4_sheets(
    path: Path | BinaryIO, config: BrandConfig, qrs: list[Image.Image], fonts: tuple[str, str]
) -> Path | BinaryIO:
    """A4 landscape pages with two A5 flyers each, ready to cut in half.

    With an odd number of locations the last one fills both halves of its page.
    """
    page_w, page_h = A4_LANDSCAPE
    half = page_w / 2
    c = canvas.Canvas(_target(path), pagesize=A4_LANDSCAPE)
    c.setTitle(f"{config.brand_name} - A4 x2")

    pairs = list(zip(config.locations, qrs))
    for start in range(0, len(pairs), 2):
        page = pairs[start : start + 2]
        if len(page) == 1:
            page = page * 2
        for i, (location, qr_img) in enumerate(page):
            draw_flyer(c, i * half, 0, half, page_h, config, location, qr_img, fonts)

        c.setStrokeColor(HexColor("#CBD5E1"))
        c.setLineWidth(0.75)
        c.setDash([4, 4], 0)
        c.line(half, 15, half, page_h - 15)
        c.setDash([], 0)
        c.setFillColor(HexColor("#94A3B8"))
        c.setFont(fonts[1], 7.5)
        c.drawCentredString(half, page_h - 10, config.text("cut"))
        c.drawCentredString(half, 6, config.text("cut"))
        crop_marks(c, 8, 8, page_w - 16, page_h - 16)
        c.showPage()

    c.save()
    return path


def build_a5_posters(
    path: Path | BinaryIO, config: BrandConfig, qrs: list[Image.Image], fonts: tuple[str, str]
) -> Path | BinaryIO:
    """One A5 poster per location, with bleed and crop marks for print shops."""
    w, h = A5
    c = canvas.Canvas(_target(path), pagesize=(w + BLEED * 2, h + BLEED * 2))
    c.setTitle(f"{config.brand_name} - A5")
    for location, qr_img in zip(config.locations, qrs):
        draw_flyer(c, BLEED, BLEED, w, h, config, location, qr_img, fonts)
        crop_marks(c, BLEED, BLEED, w, h)
        c.showPage()
    c.save()
    return path
