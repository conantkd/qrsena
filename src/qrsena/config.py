"""Configuration models for a QRseña build."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any

# Default copy for each supported language. Every text avoids offering incentives
# or asking only happy customers, both forbidden by Google's review policies.
TEXTS: dict[str, dict[str, str]] = {
    "es": {
        "title": "¡DÉJANOS TU OPINIÓN!",
        "subtitle": "¿Cómo fue tu experiencia hoy?",
        "scan": "ESCANEA AQUÍ",
        "scan_hint": "Para calificar tu experiencia en Google",
        "thanks": "¡Muchas gracias por visitarnos!",
        "cut": "--  Corte por aquí  --",
    },
    "en": {
        "title": "TELL US WHAT YOU THINK!",
        "subtitle": "How was your experience today?",
        "scan": "SCAN HERE",
        "scan_hint": "To review us on Google",
        "thanks": "Thank you for visiting us!",
        "cut": "--  Cut here  --",
    },
}


_HEX_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
MAX_TEXT_LENGTH = 100
MAX_LINK_LENGTH = 500


def _check_length(field_name: str, value: Any, limit: int) -> None:
    if not isinstance(value, str):
        raise ValueError(f"'{field_name}' must be text.")
    if len(value) > limit:
        raise ValueError(f"'{field_name}' is too long ({len(value)} characters, maximum {limit}).")


@dataclass
class Palette:
    """Brand colors, as hex strings."""

    primary: str = "#EB8219"  # QR gradient center, decorative line
    secondary: str = "#732D0A"  # QR gradient edge
    accent: str = "#9A3412"  # location label, "scan here"
    text_dark: str = "#3B1A04"  # title, thanks line
    text_muted: str = "#5C4434"  # subtitle, hints
    background: str = "#FFFDF9"  # paper
    stars: str = "#F59E0B"


@dataclass
class Location:
    """One business location and the link its QR code points to."""

    name: str
    link: str


@dataclass
class BrandConfig:
    """Everything needed to build the printable kit for one brand."""

    brand_name: str
    locations: list[Location]
    logo: str | None = None
    palette: Palette = field(default_factory=Palette)
    font: str = "auto"
    font_file: str | None = None
    language: str = "es"
    title: str | None = None
    subtitle: str | None = None

    def text(self, key: str) -> str:
        """Return a text for the configured language, honoring overrides."""
        if key == "title" and self.title:
            return self.title
        if key == "subtitle" and self.subtitle:
            return self.subtitle
        return TEXTS.get(self.language, TEXTS["es"])[key]

    @classmethod
    def from_dict(cls, data: dict[str, Any], base_dir: Path | None = None) -> "BrandConfig":
        """Build a config from a plain dict, such as a parsed JSON file.

        Relative logo and font paths are resolved against ``base_dir``.
        """
        data = dict(data)
        if not data.get("brand_name"):
            raise ValueError("'brand_name' is required.")
        raw_locations = data.pop("locations", None) or []
        if not raw_locations:
            raise ValueError("'locations' needs at least one location with 'name' and 'link'.")
        locations = []
        for loc in raw_locations:
            if not isinstance(loc, dict) or not loc.get("name") or not loc.get("link"):
                raise ValueError(f"Each location needs 'name' and 'link': {loc!r}")
            _check_length("location name", loc["name"], MAX_TEXT_LENGTH)
            _check_length("link", loc["link"], MAX_LINK_LENGTH)
            locations.append(Location(name=loc["name"], link=loc["link"]))
        for key in ("brand_name", "title", "subtitle"):
            if data.get(key):
                _check_length(key, data[key], MAX_TEXT_LENGTH)

        known_palette = {f.name for f in fields(Palette)}
        colors = {k: v for k, v in (data.pop("palette", None) or {}).items() if k in known_palette}
        for key, value in colors.items():
            if not isinstance(value, str) or not _HEX_RE.match(value):
                raise ValueError(f"Palette color '{key}' must be a hex color like #EB8219, got {value!r}.")
        palette = Palette(**colors)

        for key in ("logo", "font_file"):
            if data.get(key) and base_dir is not None:
                path = Path(data[key])
                if not path.is_absolute():
                    data[key] = str((base_dir / path).resolve())

        language = data.get("language", "es")
        if language not in TEXTS:
            raise ValueError(f"Unsupported language {language!r}. Use one of: {', '.join(TEXTS)}.")

        known = {f.name for f in fields(cls)} - {"locations", "palette"}
        return cls(
            locations=locations,
            palette=palette,
            **{k: v for k, v in data.items() if k in known},
        )

    @classmethod
    def from_file(cls, path: str | Path) -> "BrandConfig":
        path = Path(path)
        with path.open(encoding="utf-8") as f:
            return cls.from_dict(json.load(f), base_dir=path.parent)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
