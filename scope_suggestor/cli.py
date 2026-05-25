"""Command-line interface: profile JSON -> scope Markdown.

Examples
--------
    python -m scope_suggestor.cli samples/sample_profile.json
    python -m scope_suggestor.cli samples/sample_profile.json -o scope.md --ai
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .ai_refiner import refine
from .models import SystemProfile
from .rules_engine import build_scope, summary_counts
from .template import render_markdown


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="scope_suggestor",
        description="Generate an automotive pentest scope from a profile JSON.",
    )
    parser.add_argument("profile", help="Path to a profile JSON file.")
    parser.add_argument("-o", "--output", help="Write Markdown here (default: stdout).")
    parser.add_argument("--ai", action="store_true",
                        help="Also run the optional Claude refinement layer.")
    args = parser.parse_args(argv)

    try:
        data = json.loads(Path(args.profile).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"error: could not read profile: {exc}", file=sys.stderr)
        return 2

    profile = SystemProfile.from_dict(data)
    doc = build_scope(profile)

    if args.ai:
        result = refine(doc)
        print(f"[ai] {result.reason}", file=sys.stderr)

    markdown = render_markdown(doc)

    if args.output:
        Path(args.output).write_text(markdown, encoding="utf-8")
        counts = summary_counts(doc)
        print(f"Wrote {args.output} — {counts['Total']} test areas "
              f"({counts['Critical']} critical, {counts['High']} high).",
              file=sys.stderr)
    else:
        sys.stdout.write(markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
