"""Cross-platform font registration for the PDF layouts."""

from __future__ import annotations

import sys
from pathlib import Path

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# (bold, regular) candidates per font name, on Windows, macOS and Linux.
_WIN = Path("C:/Windows/Fonts")
_MAC = Path("/System/Library/Fonts/Supplemental")
_LINUX = [Path("/usr/share/fonts/truetype"), Path("/usr/share/fonts")]

SYSTEM_FONTS: dict[str, list[tuple[Path, Path]]] = {
    "Century Gothic": [(_WIN / "GOTHICB.TTF", _WIN / "GOTHIC.TTF")],
    "Bahnschrift": [(_WIN / "bahnschrift.ttf", _WIN / "bahnschrift.ttf")],
    "Segoe UI": [(_WIN / "segoeuib.ttf", _WIN / "segoeui.ttf")],
    "Arial": [
        (_WIN / "arialbd.ttf", _WIN / "arial.ttf"),
        (_MAC / "Arial Bold.ttf", _MAC / "Arial.ttf"),
    ],
    "Verdana": [
        (_WIN / "verdanab.ttf", _WIN / "verdana.ttf"),
        (_MAC / "Verdana Bold.ttf", _MAC / "Verdana.ttf"),
    ],
    "Liberation Sans": [
        (base / "liberation" / "LiberationSans-Bold.ttf", base / "liberation" / "LiberationSans-Regular.ttf")
        for base in _LINUX
    ],
    "DejaVu Sans": [
        (base / "dejavu" / "DejaVuSans-Bold.ttf", base / "dejavu" / "DejaVuSans.ttf") for base in _LINUX
    ],
}

# What "auto" tries, in order, before falling back to the built-in Helvetica.
AUTO_ORDER = ["Century Gothic", "Arial", "Liberation Sans", "DejaVu Sans"]

BUILTIN = ("Helvetica-Bold", "Helvetica")


def available_fonts() -> list[str]:
    """Font names usable on this machine, plus the built-in Helvetica."""
    names = [name for name, options in SYSTEM_FONTS.items() if any(b.exists() and r.exists() for b, r in options)]
    return names + ["Helvetica"]


def _register(tag: str, path: Path) -> str:
    if tag not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont(tag, str(path)))
    return tag


def register_font(name: str = "auto", font_file: str | None = None) -> tuple[str, str]:
    """Register a font and return its (bold, regular) ReportLab names.

    ``font_file`` (a .ttf) wins over ``name``. Unknown or missing fonts fall back
    to Helvetica, which every PDF viewer has.
    """
    if font_file and Path(font_file).exists():
        try:
            tag = _register(f"Custom-{Path(font_file).stem}", Path(font_file))
            return tag, tag
        except Exception as exc:  # a broken or unsupported font file
            print(f"[qrsena] Could not load font file {font_file}: {exc}", file=sys.stderr)

    candidates = AUTO_ORDER if name == "auto" else [name]
    for candidate in candidates:
        for bold, regular in SYSTEM_FONTS.get(candidate, []):
            if bold.exists() and regular.exists():
                try:
                    return (
                        _register(f"{candidate}-Bold", bold),
                        _register(f"{candidate}-Regular", regular),
                    )
                except Exception:
                    continue
    return BUILTIN
