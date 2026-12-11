"""QRseña: styled QR codes and printable flyers that ask customers for Google reviews."""

from .builder import BuildResult, build
from .config import BrandConfig, Location, Palette
from .links import resolve_link, review_link
from .palette import PRESETS, palette_from_logo
from .qr import make_qr
from .validate import check_scan

__version__ = "0.1.2"

__all__ = [
    "BrandConfig",
    "BuildResult",
    "Location",
    "PRESETS",
    "Palette",
    "build",
    "check_scan",
    "make_qr",
    "palette_from_logo",
    "resolve_link",
    "review_link",
]
