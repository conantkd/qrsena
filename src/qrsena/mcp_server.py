"""MCP server: lets AI agents (Claude, Cursor, ...) build review kits.

Run with ``qrsena-mcp`` (stdio). See the README for client configuration.
"""

from __future__ import annotations

import io
from dataclasses import asdict
from pathlib import Path
from typing import Annotated, Any, Literal

import pypdfium2
from mcp.server.mcpserver import Image, MCPServer
from mcp.types import ToolAnnotations
from PIL import Image as PILImage
from pydantic import BaseModel, Field

from . import __version__
from .builder import FORMATS, build, slugify
from .config import BrandConfig
from .fonts import available_fonts
from .links import resolve_link
from .links import review_link as _review_link
from .palette import PRESETS
from .palette import suggest as _suggest_palette
from .qr import make_qr as _make_qr
from .validate import check_scan

DEFAULT_OUTPUT_ROOT = Path.home() / "QRsena"

HEX = r"^#[0-9A-Fa-f]{6}$"

mcp = MCPServer(
    name="qrsena",
    title="QRseña",
    version=__version__,
    instructions=(
        "QRseña builds styled QR codes and print-ready PDF flyers that ask customers for Google reviews. "
        "Typical flow: (1) get each location's review link: a https://g.page/r/.../review link from the "
        "business's Google Business Profile, or a Place ID turned into a link with get_review_link; "
        "(2) if the user has a logo but no brand colors, call suggest_palette_from_logo, or pick one from "
        "list_preset_palettes; (3) call build_review_kit; (4) call render_pdf_page on a generated PDF to show "
        "the design. Use create_qr_code only when the user wants a single QR image without flyers, and "
        "verify_qr_code to test a QR image made elsewhere. Every QR is decoded after styling: report any "
        "warning to the user before they print. Never write flyer text that offers rewards for reviews or "
        "asks only satisfied customers: Google's policies forbid both."
    ),
)


class Location(BaseModel):
    """One place of the business, with its own QR code and flyer."""

    name: Annotated[
        str, Field(description="Label printed on the flyer, e.g. 'Sede Norte' or 'Downtown'.", max_length=100)
    ]
    link: Annotated[
        str,
        Field(
            description=(
                "Where the QR points: a review link such as 'https://g.page/r/CXXXX/review', "
                "or a Google Place ID such as 'ChIJN1t_tDeuEmsRUsoyG83frY4' (turned into a review link)."
            ),
            max_length=500,
        ),
    ]


class PaletteInput(BaseModel):
    """Flyer colors as '#RRGGBB'. Every key is optional; missing keys keep the default warm palette."""

    primary: Annotated[str | None, Field(description="QR gradient center and decorative line.", pattern=HEX)] = None
    secondary: Annotated[
        str | None, Field(description="QR gradient edge. Keep it dark so the QR scans.", pattern=HEX)
    ] = None
    accent: Annotated[str | None, Field(description="Location label and 'scan here' hint.", pattern=HEX)] = None
    text_dark: Annotated[str | None, Field(description="Headline and thank-you line.", pattern=HEX)] = None
    text_muted: Annotated[str | None, Field(description="Subtitle and small hints.", pattern=HEX)] = None
    background: Annotated[str | None, Field(description="Paper color. Keep it light.", pattern=HEX)] = None
    stars: Annotated[str | None, Field(description="The five review stars.", pattern=HEX)] = None


_READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False)
_WRITES_FILES = ToolAnnotations(
    read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False
)


def _out_dir(out_dir: str | None, brand_name: str) -> Path:
    return Path(out_dir).expanduser() if out_dir else DEFAULT_OUTPUT_ROOT / slugify(brand_name)


@mcp.tool(title="Get a Google review link", annotations=_READ_ONLY)
def get_review_link(
    place_id: Annotated[
        str,
        Field(description="Google Place ID of the business, e.g. 'ChIJN1t_tDeuEmsRUsoyG83frY4'.", min_length=20),
    ],
) -> str:
    """Turn a Google Place ID into the direct 'write a review' link for that business.

    Use it when the user knows the Place ID but has no https://g.page/r/.../review link. The other tools
    also accept a Place ID directly, so call this only to show or store the link itself. Works offline:
    it formats the link and does not check that the place exists.

    Returns the link, e.g. 'https://search.google.com/local/writereview?placeid=ChIJ...'.
    Fails if the value does not look like a Place ID.
    """
    return _review_link(place_id)


@mcp.tool(title="Build the printable review kit", annotations=_WRITES_FILES)
def build_review_kit(
    brand_name: Annotated[str, Field(description="Business name, printed in the flyer footer.", max_length=100)],
    locations: Annotated[
        list[Location],
        Field(description="Every location to make a QR code and flyer for. At least one.", min_length=1),
    ],
    logo_path: Annotated[
        str | None,
        Field(description="Absolute path to a PNG or JPG logo, shown in a round badge in the QR center."),
    ] = None,
    palette: Annotated[
        PaletteInput | None,
        Field(description="Brand colors. Get them from suggest_palette_from_logo or list_preset_palettes."),
    ] = None,
    language: Annotated[Literal["es", "en"], Field(description="Language of the default flyer texts.")] = "es",
    title: Annotated[
        str | None, Field(description="Headline override, e.g. 'How was your visit?'.", max_length=100)
    ] = None,
    subtitle: Annotated[
        str | None, Field(description="Subtitle override, e.g. 'Scan and leave us a review'.", max_length=100)
    ] = None,
    font: Annotated[str, Field(description="'auto' or a name returned by list_fonts.")] = "auto",
    formats: Annotated[
        list[Literal["a4", "a5", "png", "svg"]] | None,
        Field(
            description=(
                "Which files to make: 'a4' (two A5 flyers per A4 sheet, to cut), 'a5' (one poster per location, "
                "with bleed and crop marks), 'png' and 'svg' (the QR codes alone). Defaults to all four."
            )
        ),
    ] = None,
    out_dir: Annotated[
        str | None,
        Field(description="Folder for the files. Defaults to ~/QRsena/<brand>. Existing files are overwritten."),
    ] = None,
) -> dict[str, Any]:
    """Build the complete print-ready review kit for a business: styled QR codes plus PDF flyers.

    This is the main tool. It makes one QR code per location (rounded modules, color gradient, logo)
    and lays them out on flyers. It already checks every QR, so there is no need to call create_qr_code
    or verify_qr_code afterwards. Then call render_pdf_page on one of the PDFs to show the user the design.

    Returns {output_dir, ok, files, scans, warnings, font}. ok is false if any QR failed its scan check;
    files lists the generated paths; scans holds one check per location {ok, ok_small, decoded, message,
    checked}, where ok_small means it still decodes when printed small; warnings lists problems to tell
    the user before printing, for example a link that is not a direct review link.
    """
    config = BrandConfig.from_dict(
        {
            "brand_name": brand_name,
            "locations": [loc.model_dump() for loc in locations],
            "logo": logo_path,
            "palette": palette.model_dump(exclude_none=True) if palette else {},
            "language": language,
            "title": title,
            "subtitle": subtitle,
            "font": font,
        }
    )
    out = _out_dir(out_dir, brand_name)
    result = build(config, out, tuple(formats or FORMATS))
    return {"output_dir": str(out.resolve()), **result.to_dict()}


@mcp.tool(title="Create one styled QR code", annotations=_WRITES_FILES)
def create_qr_code(
    link: Annotated[
        str,
        Field(
            description="What the QR encodes: any http(s) URL, or a Google Place ID (turned into a review link).",
            max_length=500,
        ),
    ],
    output_path: Annotated[
        str, Field(description="Where to save the PNG, e.g. '/home/me/qr.png'. Overwritten if it exists.")
    ],
    logo_path: Annotated[str | None, Field(description="Absolute path to a PNG or JPG logo for the QR center.")] = None,
    center_color: Annotated[str, Field(description="Gradient color at the center, '#RRGGBB'.", pattern=HEX)] = "#EB8219",
    edge_color: Annotated[
        str, Field(description="Gradient color at the edges, '#RRGGBB'. Keep it dark so the QR scans.", pattern=HEX)
    ] = "#732D0A",
    transparent: Annotated[bool, Field(description="Transparent background instead of white.")] = True,
) -> dict[str, Any]:
    """Create a single styled QR code PNG (rounded modules, color gradient, round logo) and check that it scans.

    Use it when the user wants just a QR image, for a menu, a website or a sticker. For review flyers
    use build_review_kit instead, which makes the QR codes too.

    Returns {path, link, scan}: the saved file, the link actually encoded, and a scan check
    {ok, ok_small, decoded, message, checked}, where ok_small means it still decodes when printed small.
    """
    link = resolve_link(link)
    img = _make_qr(link, logo_path, center_color, edge_color, transparent)
    path = Path(output_path).expanduser()
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return {"path": str(path.resolve()), "link": link, "scan": check_scan(img, link).to_dict()}


@mcp.tool(title="Verify a QR code image", annotations=_READ_ONLY)
def verify_qr_code(
    image_path: Annotated[str, Field(description="Path to the QR image to test (PNG or JPG).")],
    expected_link: Annotated[str, Field(description="The exact URL the QR should open.")],
    background: Annotated[
        str,
        Field(description="Paper color '#RRGGBB', used to fill transparent images before decoding.", pattern=HEX),
    ] = "#FFFFFF",
) -> dict[str, Any]:
    """Decode an existing QR code image and confirm it opens the expected link.

    Use it on QR codes made by other tools or edited by hand. QR codes from build_review_kit and
    create_qr_code are already checked. Reads the file only.

    Returns {ok, ok_small, decoded, message, checked}: ok means it decodes to expected_link, ok_small
    means it still decodes when printed small, decoded is what was read, message is a short summary.
    """
    with PILImage.open(image_path) as img:
        return check_scan(img.copy(), expected_link, background).to_dict()


@mcp.tool(title="Show a page of a PDF", annotations=_READ_ONLY)
def render_pdf_page(
    pdf_path: Annotated[str, Field(description="Path to a PDF, usually one listed in build_review_kit's files.")],
    page: Annotated[int, Field(description="Page number, starting at 1.", ge=1)] = 1,
) -> Image:
    """Render one page of a PDF as a PNG image, so the user can see the flyer design in the chat.

    Call it after build_review_kit, on the A5 poster PDF (one location per page) or the A4 sheet.
    Reads the file only. Fails if the page does not exist.
    """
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


@mcp.tool(title="Suggest colors from a logo", annotations=_READ_ONLY)
def suggest_palette_from_logo(
    logo_path: Annotated[str, Field(description="Absolute path to the business logo, PNG or JPG.")],
) -> dict[str, Any]:
    """Suggest flyer colors from a logo: its dominant colors, turned into a full palette.

    Use it when the user has a logo but did not give brand colors. The palette keeps the logo's hues but
    is darkened where needed so the QR code still scans and the text stays readable. A logo with no
    clear color gets a neutral charcoal palette. Reads the file only.

    Returns {palette, logo_colors}: pass palette to build_review_kit as is; logo_colors lists the colors
    found with their share of the logo.
    """
    return _suggest_palette(Path(logo_path).expanduser())


@mcp.tool(title="List ready-made palettes", annotations=_READ_ONLY)
def list_preset_palettes() -> dict[str, dict[str, str]]:
    """List the ready-made flyer palettes: cafe (warm, the default), forest, ocean, wine and charcoal.

    Use it when the user has no logo or wants to choose a style. Every preset is tested so its QR codes scan.

    Returns {name: palette}; pass one palette to build_review_kit as is.
    """
    return {name: asdict(palette) for name, palette in PRESETS.items()}


@mcp.tool(title="List available fonts", annotations=_READ_ONLY)
def list_fonts() -> list[str]:
    """List the fonts installed on this machine that the flyers can use.

    Use it only if the user asks for a specific font; otherwise leave build_review_kit's font on "auto",
    which picks Century Gothic, Arial, Liberation Sans or DejaVu Sans, in that order.

    Returns the font names to pass as build_review_kit's font.
    """
    return available_fonts()


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
