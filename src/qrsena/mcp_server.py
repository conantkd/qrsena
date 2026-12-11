"""MCP server: lets AI agents (Claude, Cursor, ...) build review kits.

Run with ``qrsena-mcp`` (stdio). See the README for client configuration.
"""

from __future__ import annotations

import io
from dataclasses import asdict
from pathlib import Path
from typing import Any

import pypdfium2
from mcp.server.mcpserver import Image, MCPServer
from PIL import Image as PILImage

from . import __version__
from .builder import FORMATS, build, slugify
from .config import BrandConfig
from .fonts import available_fonts
from .links import resolve_link
from .palette import PRESETS
from .palette import suggest as _suggest_palette
from .links import review_link as _review_link
from .qr import make_qr as _make_qr
from .validate import check_scan

DEFAULT_OUTPUT_ROOT = Path.home() / "QRsena"

mcp = MCPServer(
    name="qrsena",
    title="QRseña",
    version=__version__,
    instructions=(
        "QRseña builds styled QR codes and print-ready PDF flyers that ask customers for Google reviews. "
        "Typical flow: get each location's review link (a g.page/r/.../review link from Google Business Profile, "
        "or a Place ID passed to review_link), then call build_flyers, then preview_flyer to show the result. "
        "If the user has a logo but no brand colors, call suggest_palette and pass its palette to build_flyers. "
        "Every QR is decoded after styling; report any warning to the user before they print. "
        "Never write flyer text that offers rewards for reviews or asks only satisfied customers: "
        "Google's policies forbid both."
    ),
)


def _out_dir(out_dir: str | None, brand_name: str) -> Path:
    return Path(out_dir).expanduser() if out_dir else DEFAULT_OUTPUT_ROOT / slugify(brand_name)


@mcp.tool()
def review_link(place_id: str) -> str:
    """Turn a Google Place ID into the direct 'write a review' link."""
    return _review_link(place_id)


@mcp.tool()
def build_flyers(
    brand_name: str,
    locations: list[dict[str, str]],
    logo_path: str | None = None,
    palette: dict[str, str] | None = None,
    language: str = "es",
    title: str | None = None,
    subtitle: str | None = None,
    font: str = "auto",
    formats: list[str] | None = None,
    out_dir: str | None = None,
) -> dict[str, Any]:
    """Build the printable review kit for a business.

    Args:
        brand_name: Business name, printed in the footer.
        locations: List of {"name": "Sede Norte", "link": "<review link or Place ID>"}. Any number.
        logo_path: Absolute path to a PNG/JPG logo. It is cropped to a circle.
        palette: Hex colors. Keys: primary, secondary (QR gradient center/edge), accent,
            text_dark, text_muted, background, stars.
        language: "es" or "en" for the default texts.
        title: Optional headline override.
        subtitle: Optional subtitle override.
        font: "auto" or a name from list_fonts.
        formats: Any of "a4" (two A5 flyers per A4 sheet), "a5" (one poster per location
            with bleed), "png" and "svg" (QR codes alone). Defaults to all.
        out_dir: Folder for the files. Defaults to ~/QRsena/<brand>.

    Returns the file paths, a scan check per location and any warnings.
    """
    config = BrandConfig.from_dict(
        {
            "brand_name": brand_name,
            "locations": locations,
            "logo": logo_path,
            "palette": palette or {},
            "language": language,
            "title": title,
            "subtitle": subtitle,
            "font": font,
        }
    )
    out = _out_dir(out_dir, brand_name)
    result = build(config, out, tuple(formats or FORMATS))
    return {"output_dir": str(out.resolve()), **result.to_dict()}


@mcp.tool()
def make_qr(
    link: str,
    output_path: str,
    logo_path: str | None = None,
    center_color: str = "#EB8219",
    edge_color: str = "#732D0A",
    transparent: bool = True,
) -> dict[str, Any]:
    """Make a single styled QR code PNG (rounded modules, gradient, round logo) and check that it scans.

    ``link`` may be any URL or a Google Place ID.
    """
    link = resolve_link(link)
    img = _make_qr(link, logo_path, center_color, edge_color, transparent)
    path = Path(output_path).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return {"path": str(path.resolve()), "link": link, "scan": check_scan(img, link).to_dict()}


@mcp.tool()
def check_qr(image_path: str, expected_link: str, background: str = "#FFFFFF") -> dict[str, Any]:
    """Decode an existing QR image and confirm it points to ``expected_link``.

    ``background`` is the paper color, used when the image is transparent.
    """
    with PILImage.open(image_path) as img:
        return check_scan(img.copy(), expected_link, background).to_dict()


@mcp.tool()
def preview_flyer(pdf_path: str, page: int = 1) -> Image:
    """Render one page of a generated PDF as an image, to show the user the design."""
    doc = pypdfium2.PdfDocument(pdf_path)
    try:
        if not 1 <= page <= len(doc):
            raise ValueError(f"The PDF has {len(doc)} pages; page {page} does not exist.")
        pil = doc[page - 1].render(scale=1.2).to_pil()
    finally:
        doc.close()
    buf = io.BytesIO()
    pil.convert("RGB").save(buf, format="PNG")
    return Image(data=buf.getvalue(), format="png")


@mcp.tool()
def suggest_palette(logo_path: str) -> dict[str, Any]:
    """Suggest flyer colors from a logo: its dominant colors, turned into a full palette.

    The palette keeps the logo's hues but is darkened where needed so the QR code
    still scans and the text stays readable. Pass ``palette`` to build_flyers as is.
    Also returns ``logo_colors`` (the colors found, with their share of the logo).
    """
    return _suggest_palette(Path(logo_path).expanduser())


@mcp.tool()
def list_palettes() -> dict[str, dict[str, str]]:
    """Ready-made palettes (cafe, forest, ocean, wine, charcoal) to pass to build_flyers."""
    return {name: asdict(palette) for name, palette in PRESETS.items()}


@mcp.tool()
def list_fonts() -> list[str]:
    """Fonts available on this machine for the flyers ("auto" picks the best one)."""
    return available_fonts()


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
