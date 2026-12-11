"""Check that a styled QR code still scans before anyone prints it."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from PIL import Image

from .qr import hex_to_rgb

try:  # zxing-cpp is optional so the engine also runs where it is not installed
    import zxingcpp
except ImportError:  # pragma: no cover - depends on the environment
    zxingcpp = None

# Width in pixels of the "small print" test: roughly what a phone camera sees
# when the code is printed about 3 cm wide and scanned from arm's length.
SMALL_TEST_WIDTH = 180

MESSAGES = {
    "es": {
        "ok": "El QR escanea correctamente.",
        "unreadable": "El QR no se puede escanear. Usa colores más oscuros en el QR o un fondo más claro para dar más contraste.",
        "mismatch": "El QR escanea, pero apunta a {decoded!r} en vez del enlace esperado.",
        "small": "El QR escanea, pero puede fallar impreso en pequeño. Imprímelo de al menos 4 cm de ancho o sube el contraste.",
        "unchecked": "No se pudo verificar el QR (falta el paquete zxing-cpp). Escanéalo con el móvil antes de imprimir.",
    },
    "en": {
        "ok": "The QR code scans correctly.",
        "unreadable": "The QR code does not scan. Use darker QR colors or a lighter background for more contrast.",
        "mismatch": "The QR code scans but points to {decoded!r}, not the expected link.",
        "small": "The QR code scans, but may fail when printed small. Print it at least 4 cm wide or raise contrast.",
        "unchecked": "The QR code could not be verified (zxing-cpp is not installed). Scan it with a phone before printing.",
    },
}


def can_check() -> bool:
    return zxingcpp is not None


@dataclass
class ScanReport:
    ok: bool  # decodes at full size and matches the expected link
    ok_small: bool  # still decodes when shrunk, a proxy for small prints
    decoded: str | None
    message: str
    checked: bool = True  # False when no decoder was available

    def to_dict(self) -> dict:
        return asdict(self)


def _flatten(img: Image.Image, background: str) -> Image.Image:
    """Put a transparent QR on the paper color, as it will look printed."""
    if img.mode != "RGBA":
        return img.convert("RGB")
    paper = Image.new("RGBA", img.size, hex_to_rgb(background) + (255,))
    paper.alpha_composite(img)
    return paper.convert("RGB")


def _decode(img: Image.Image) -> str | None:
    results = zxingcpp.read_barcodes(img, formats=zxingcpp.BarcodeFormat.QRCode)
    return results[0].text if results else None


def check_scan(img: Image.Image, expected: str, background: str = "#FFFFFF", language: str = "en") -> ScanReport:
    """Decode ``img`` on its paper color and compare with the expected link."""
    texts = MESSAGES.get(language, MESSAGES["en"])
    if not can_check():
        return ScanReport(ok=True, ok_small=True, decoded=None, message=texts["unchecked"], checked=False)

    flat = _flatten(img, background)
    decoded = _decode(flat)
    small = flat.resize(
        (SMALL_TEST_WIDTH, round(flat.height * SMALL_TEST_WIDTH / flat.width)), Image.Resampling.LANCZOS
    )
    ok_small = _decode(small) == expected

    if decoded is None:
        message = texts["unreadable"]
    elif decoded != expected:
        message = texts["mismatch"].format(decoded=decoded)
    elif not ok_small:
        message = texts["small"]
    else:
        message = texts["ok"]
    return ScanReport(ok=decoded == expected, ok_small=ok_small, decoded=decoded, message=message)
