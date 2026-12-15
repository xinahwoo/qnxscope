"""CLI: python -m qnxscope <project-dir> [--json] [--html out.html] [--fail-under N]"""
import argparse
import json
import sys

from .analyzer import analyze
from .report import render_text, render_html


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="qnxscope",
        description="Static real-time anti-pattern analyzer for QNX 8.0 projects (host tool).")
    p.add_argument("path", nargs="?", default=".", help="QNX project directory to scan")
    p.add_argument("--json", action="store_true", help="emit JSON instead of text")
    p.add_argument("--html", metavar="FILE", help="also write an HTML report")
    p.add_argument("--fail-under", type=int, default=None, metavar="N",
                   help="exit 1 if score < N (for CI gates)")
    args = p.parse_args(argv)

    report = analyze(args.path)
    print(json.dumps(report.to_dict(), indent=2) if args.json else render_text(report))
    if args.html:
        with open(args.html, "w", encoding="utf-8") as fh:
            fh.write(render_html(report))
        print(f"HTML report written to {args.html}", file=sys.stderr)
    if args.fail_under is not None and report.score < args.fail_under:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
