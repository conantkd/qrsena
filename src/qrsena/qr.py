"""Styled QR codes: rounded modules, radial gradient and a round logo badge."""

from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

import qrcode
from PIL import Image, ImageChops, ImageDraw, ImageOps
from qrcode.image.styledpil import StyledPilImage
from qrcode.image.styles.moduledrawers.pil import RoundedModuleDrawer
from qrcode.image.svg import SvgPathImage

# Share of the QR width the logo may cover. Error correction level H recovers
# up to 30% damage; 22% leaves a safety margin.
LOGO_RATIO = 0.22
_SUPERSAMPLE = 4


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    if len(value) == 3:
        value = "".join(c * 2 for c in value)
    if len(value) != 6:
        raise ValueError(f"Invalid hex color: #{value}")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def _circle_mask(size: int) -> Image.Image:
    big = Image.new("L", (size * _SUPERSAMPLE, size * _SUPERSAMPLE), 0)
    ImageDraw.Draw(big).ellipse((0, 0, big.width - 1, big.height - 1), fill=255)
    return big.resize((size, size), Image.Resampling.LANCZOS)


def _logo_badge(logo_path: Path, qr_width: int, padding: int = 10) -> Image.Image:
    """A white disc with the logo cropped to a circle, without distorting it."""
    logo_size = int(qr_width * LOGO_RATIO)
    logo = Image.open(logo_path).convert("RGBA")
    logo = ImageOps.fit(logo, (logo_size, logo_size), Image.Resampling.LANCZOS)

    round_logo = Image.new("RGBA", (logo_size, logo_size), (255, 255, 255, 0))
    round_logo.paste(logo, (0, 0), mask=_circle_mask(logo_size))

    badge_size = logo_size + padding * 2
    badge = Image.new("RGBA", (badge_size, badge_size), (255, 255, 255, 0))
    badge.paste((255, 255, 255, 255), (0, 0), mask=_circle_mask(badge_size))
    badge.alpha_composite(round_logo, (padding, padding))
    return badge


@lru_cache(maxsize=16)
def _radial_gradient(size: int) -> Image.Image:
    """Grayscale map of the distance to the center: 0 there, 255 at the corners.

    Same formula as qrcode's RadialGradiantColorMask, computed on a small grid and
    scaled up, so coloring a QR code takes milliseconds instead of a per-pixel loop.
    """
    n = 128
    half = n / 2
    norm = math.sqrt(2) * half
    grid = Image.new("L", (n, n))
    grid.putdata(
        [min(255, round(255 * math.hypot(x + 0.5 - half, y + 0.5 - half) / norm)) for y in range(n) for x in range(n)]
    )
    return grid.resize((size, size), Image.BILINEAR)


def make_qr(
    link: str,
    logo: str | Path | None = None,
    center_color: str = "#EB8219",
    edge_color: str = "#732D0A",
    transparent: bool = True,
    box_size: int = 16,
) -> Image.Image:
    """Return a styled QR code as an RGBA image.

    With ``transparent`` the white background becomes see-through (the logo
    badge stays white) so the code blends with colored paper.
    """
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_H, box_size=box_size, border=1)
    qr.add_data(link)
    qr.make(fit=True)

    # Rounded modules in black on white, then a radial gradient from the center
    # color to the edge color painted through them (anti-aliased edges included).
    modules = qr.make_image(image_factory=StyledPilImage, module_drawer=RoundedModuleDrawer()).convert("L")
    gradient = ImageOps.colorize(
        _radial_gradient(modules.width), black=hex_to_rgb(center_color), white=hex_to_rgb(edge_color)
    )
    img = Image.composite(Image.new("RGB", modules.size, (255, 255, 255)), gradient, modules).convert("RGBA")

    width, height = img.size
    badge_radius = 0.0
    if logo and Path(logo).exists():
        badge = _logo_badge(Path(logo), width)
        img.alpha_composite(badge, ((width - badge.width) // 2, (height - badge.height) // 2))
        badge_radius = badge.width / 2

    if transparent:
        # Near-white pixels become transparent, except inside the logo badge.
        r, g, b, a = img.split()
        white = ImageChops.multiply(
            ImageChops.multiply(r.point(lambda v: 255 if v > 252 else 0), g.point(lambda v: 255 if v > 252 else 0)),
            b.point(lambda v: 255 if v > 252 else 0),
        )
        if badge_radius:
            keep = Image.new("L", img.size, 0)
            d = round(badge_radius * 2)
            keep.paste(_circle_mask(d), ((width - d) // 2, (height - d) // 2))
            white = ImageChops.subtract(white, keep)
        img.putalpha(ImageChops.subtract(a, white))

    return img


def save_qr_svg(link: str, path: str | Path) -> Path:
    """Save a plain vector QR (no gradient or logo) that print shops can scale freely."""
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_H, border=1)
    qr.add_data(link)
    qr.make(fit=True)
    path = Path(path)
    qr.make_image(image_factory=SvgPathImage).save(str(path))
    return path
