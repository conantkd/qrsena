"""Build a QRseña review kit from a JSON config.

Usage: python qrsena_build.py config.json --out OUTPUT_DIR [--formats a4,a5,png,svg] [--preview]

Uses the qrsena engine bundled next to this script (../lib) when present,
otherwise an installed ``qrsena`` package.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LIB = Path(__file__).resolve().parent.parent / "lib"
if LIB.is_dir():
    sys.path.insert(0, str(LIB))

try:
    from qrsena import BrandConfig, build
    from qrsena.builder import FORMATS
except ImportError as exc:
    print(json.dumps({"ok": False, "error": f"Missing dependency: {exc}. Run: pip install pillow reportlab"}))
    sys.exit(2)


def render_preview(pdf_path: str, out_png: Path) -> str | None:
    """Save the first page of a PDF as PNG, when pypdfium2 is available."""
    try:
        import pypdfium2
    except ImportError:
        return None
    doc = pypdfium2.PdfDocument(pdf_path)
    try:
        doc[0].render(scale=1.4).to_pil().save(out_png)
    finally:
        doc.close()
    return str(out_png)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("config", help="Path to the brand JSON config")
    parser.add_argument("--out", required=True, help="Output folder")
    parser.add_argument("--formats", default=",".join(FORMATS))
    parser.add_argument("--preview", action="store_true", help="Also save a PNG preview of the first A5 page")
    args = parser.parse_args()

    try:
        config = BrandConfig.from_file(args.config)
        result = build(config, args.out, tuple(f.strip() for f in args.formats.split(",") if f.strip()))
    except (ValueError, FileNotFoundError, json.JSONDecodeError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 2

    output = result.to_dict()
    if args.preview and "a5" in result.files:
        preview = render_preview(result.files["a5"][0], Path(args.out) / "preview.png")
        output["preview"] = preview or "pypdfium2 not installed; open the A5 PDF to see the design."
    print(json.dumps(output, indent=2, ensure_ascii=False))
    return 0 if result.ok else 1


if __name__ == "__main__":
    sys.exit(main())
