"""Command line: qrsena build | qr | link | palette | ui | mcp | fonts."""

from __future__ import annotations

import argparse
import json
import sys

from .builder import FORMATS, build
from .config import BrandConfig
from .fonts import available_fonts
from .links import resolve_link, review_link
from .qr import make_qr
from .validate import check_scan


def _cmd_build(args: argparse.Namespace) -> int:
    config = BrandConfig.from_file(args.config)
    result = build(config, args.out, tuple(args.formats.split(",")))
    if args.json:
        print(json.dumps(result.to_dict(), indent=2, ensure_ascii=False))
    else:
        for kind, paths in result.files.items():
            for path in paths:
                print(f"[{kind}] {path}")
        for name, scan in result.scans.items():
            print(f"{'✓' if scan['ok'] else '✗'} {name}: {scan['message']}")
        for warning in result.warnings:
            print(f"! {warning}", file=sys.stderr)
    return 0 if result.ok else 1


def _cmd_palette(args: argparse.Namespace) -> int:
    from .palette import suggest

    print(json.dumps(suggest(args.logo), indent=2))
    return 0


def _cmd_qr(args: argparse.Namespace) -> int:
    link = resolve_link(args.link)
    img = make_qr(link, args.logo, args.center, args.edge, transparent=not args.opaque)
    img.save(args.output)
    report = check_scan(img, link)
    print(f"{args.output}\n{report.message}")
    return 0 if report.ok else 1


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(prog="qrsena", description="QR codes and flyers that ask for Google reviews.")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("build", help="Build the full kit from a JSON config")
    p.add_argument("config", help="Path to a brand JSON file (see examples/)")
    p.add_argument("-o", "--out", default="qrsena-output", help="Output folder")
    p.add_argument("--formats", default=",".join(FORMATS), help=f"Comma-separated: {','.join(FORMATS)}")
    p.add_argument("--json", action="store_true", help="Print the result as JSON")
    p.set_defaults(func=_cmd_build)

    p = sub.add_parser("qr", help="Make a single styled QR code PNG")
    p.add_argument("link", help="URL or Google Place ID")
    p.add_argument("-o", "--output", default="qr.png")
    p.add_argument("--logo")
    p.add_argument("--center", default="#EB8219", help="Gradient center color")
    p.add_argument("--edge", default="#732D0A", help="Gradient edge color")
    p.add_argument("--opaque", action="store_true", help="Keep a white background")
    p.set_defaults(func=_cmd_qr)

    p = sub.add_parser("link", help="Turn a Place ID into a review link")
    p.add_argument("place_id")
    p.set_defaults(func=lambda a: print(review_link(a.place_id)) or 0)

    p = sub.add_parser("ui", help="Open the local web interface")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--no-browser", action="store_true")
    p.set_defaults(func=lambda a: _run_ui(a.port, not a.no_browser))

    p = sub.add_parser("mcp", help="Run the MCP server on stdio (for AI agents)")
    p.set_defaults(func=lambda a: _run_mcp())

    p = sub.add_parser("palette", help="Suggest flyer colors from a logo (prints JSON for the config)")
    p.add_argument("logo")
    p.set_defaults(func=_cmd_palette)

    p = sub.add_parser("fonts", help="List fonts available for the flyers")
    p.set_defaults(func=lambda a: print("\n".join(available_fonts())) or 0)

    args = parser.parse_args(argv)
    try:
        return args.func(args) or 0
    except (ValueError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


def _run_ui(port: int, open_browser: bool) -> int:
    from .web.app import run

    run(port=port, open_browser=open_browser)
    return 0


def _run_mcp() -> int:
    from .mcp_server import main as mcp_main

    mcp_main()
    return 0


if __name__ == "__main__":
    sys.exit(main())
