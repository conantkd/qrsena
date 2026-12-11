"""Package the Claude skill as a self-contained zip for claude.ai.

Usage: uv run python tools/build_skill.py   ->  dist/qrsena-skill.zip

The zip holds skills/qrsena (SKILL.md, scripts) plus lib/ with the qrsena engine
(without the web UI, CLI and MCP server) and the pure-Python ``qrcode`` package,
so it runs anywhere Pillow and ReportLab are installed.
"""

from __future__ import annotations

import importlib.util
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "qrsena"
ENGINE = ROOT / "src" / "qrsena"
ENGINE_MODULES = [
    "__init__.py",
    "builder.py",
    "config.py",
    "fonts.py",
    "layouts.py",
    "links.py",
    "py.typed",
    "qr.py",
    "validate.py",
]
SKIP_DIRS = {"__pycache__", "tests"}


def _add_tree(zf: zipfile.ZipFile, src: Path, dest: str) -> None:
    for path in sorted(src.rglob("*")):
        if path.is_file() and not SKIP_DIRS.intersection(path.relative_to(src).parts):
            zf.write(path, f"{dest}/{path.relative_to(src).as_posix()}")


def main() -> Path:
    qrcode_dir = Path(importlib.util.find_spec("qrcode").origin).parent
    qrcode_license = next(qrcode_dir.parent.glob("qrcode-*.dist-info")) / "LICENSE"

    out = ROOT / "dist" / "qrsena-skill.zip"
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        _add_tree(zf, SKILL, "qrsena")
        for name in ENGINE_MODULES:
            zf.write(ENGINE / name, f"qrsena/lib/qrsena/{name}")
        _add_tree(zf, qrcode_dir, "qrsena/lib/qrcode")
        zf.write(ROOT / "LICENSE", "qrsena/LICENSE")
        if qrcode_license.exists():
            zf.write(qrcode_license, "qrsena/lib/qrcode/LICENSE")
    print(f"Skill packaged: {out} ({out.stat().st_size // 1024} KB)")
    return out


if __name__ == "__main__":
    main()
