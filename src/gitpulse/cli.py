"""Command-line interface for gitpulse."""

from __future__ import annotations

import argparse
import json
import sys
from typing import List, Optional

from . import __version__
from .core import GitError, read_commits
from .render import render_text
from .stats import build_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gitpulse",
        description="Show the pulse of a git repository: activity, authors, busiest hours and hotspots.",
    )
    parser.add_argument("path", nargs="?", default=".", help="path to a git repository (default: .)")
    parser.add_argument("--since", help='only commits after this date, e.g. "2024-01-01" or "3 months ago"')
    parser.add_argument("--until", help="only commits before this date")
    parser.add_argument("--branch", help="branch, tag or revision to analyse (default: current HEAD)")
    parser.add_argument("--top", type=int, default=10, help="rows to show in top lists (default: 10)")
    parser.add_argument("--json", action="store_true", help="output machine-readable JSON")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    if args.top < 1:
        print("gitpulse: --top must be at least 1", file=sys.stderr)
        return 2

    try:
        commits = read_commits(args.path, since=args.since, until=args.until, branch=args.branch)
    except GitError as exc:
        print(f"gitpulse: {exc}", file=sys.stderr)
        return 1

    report = build_report(commits, top=args.top)
    if args.json:
        print(json.dumps(report.to_dict(), indent=2))
    else:
        print(render_text(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
