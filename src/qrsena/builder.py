"""One call that turns a BrandConfig into the full printable kit."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

from .config import BrandConfig
from .fonts import register_font
from .layouts import build_a4_sheets, build_a5_posters
from .links import describe_link, resolve_link
from .qr import make_qr, save_qr_svg
from .validate import check_scan

FORMATS = ("a4", "a5", "png", "svg")

_NO_LOGO = {
    "es": "No se encontró el logo en {logo}; se genera sin logo.",
    "en": "Logo not found at {logo}; building without a logo.",
}
_NOT_REVIEW_LINK = {
    "es": "{link} no es un enlace directo de reseñas de Google. Usa el enlace \"Pedir reseñas\" "
    "del Perfil de Empresa de Google o un Place ID.",
    "en": "{link} is not a direct Google review link. Use the 'Ask for reviews' link "
    "from Google Business Profile or a Place ID.",
}


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower() or "qr"


@dataclass
class BuildResult:
    files: dict[str, list[str]] = field(default_factory=dict)
    scans: dict[str, dict] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    font: str = ""

    @property
    def ok(self) -> bool:
        return all(scan["ok"] for scan in self.scans.values())

    def to_dict(self) -> dict:
        return {"ok": self.ok, "files": self.files, "scans": self.scans, "warnings": self.warnings, "font": self.font}


def build(config: BrandConfig, out_dir: str | Path, formats: tuple[str, ...] = FORMATS) -> BuildResult:
    """Generate the QR codes and printable PDFs for every location in ``config``.

    Every QR code is decoded after styling; failures are reported in ``scans``
    and ``warnings`` instead of raising, so the caller can show them.
    """
    unknown = set(formats) - set(FORMATS)
    if unknown:
        raise ValueError(f"Unknown formats: {', '.join(sorted(unknown))}. Use: {', '.join(FORMATS)}.")

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    result = BuildResult()
    lang = config.language if config.language in _NO_LOGO else "en"
    if config.logo and not Path(config.logo).exists():
        result.warnings.append(_NO_LOGO[lang].format(logo=config.logo))

    slug = slugify(config.brand_name)
    qrs = []
    for location in config.locations:
        location.link = resolve_link(location.link)
        if describe_link(location.link) != "google_review":
            result.warnings.append(f"{location.name}: " + _NOT_REVIEW_LINK[lang].format(link=location.link))
        img = make_qr(location.link, config.logo, config.palette.primary, config.palette.secondary)
        report = check_scan(img, location.link, background=config.palette.background, language=lang)
        result.scans[location.name] = report.to_dict()
        if not report.ok or not report.ok_small or not report.checked:
            result.warnings.append(f"{location.name}: {report.message}")
        qrs.append(img)

        loc_slug = f"{slug}-{slugify(location.name)}"
        if "png" in formats:
            path = out / f"{loc_slug}-qr.png"
            img.save(path)
            result.files.setdefault("png", []).append(str(path))
        if "svg" in formats:
            path = save_qr_svg(location.link, out / f"{loc_slug}-qr.svg")
            result.files.setdefault("svg", []).append(str(path))

    fonts = register_font(config.font, config.font_file)
    result.font = fonts[1]
    if "a4" in formats:
        result.files["a4"] = [str(build_a4_sheets(out / f"{slug}-flyers-a4.pdf", config, qrs, fonts))]
    if "a5" in formats:
        result.files["a5"] = [str(build_a5_posters(out / f"{slug}-posters-a5.pdf", config, qrs, fonts))]
    return result
