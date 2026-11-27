"""Command line interface for the earned value tracker."""

import argparse
import sys

from .model import compute_metrics, load_activities
from .report import render_json, render_text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="earned-value-tracker",
        description=(
            "Compute earned value metrics (CPI, SPI, EAC and more) "
            "from a CSV of activity costs."
        ),
    )
    parser.add_argument(
        "csv_file",
        help="CSV with columns: activity, pv, ev, ac, bac",
    )
    parser.add_argument(
        "--title",
        default="Earned Value Status Report",
        help="Title printed at the top of the text report.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print the metrics as JSON instead of a text report.",
    )
    parser.add_argument(
        "--output",
        "-o",
        default=None,
        help="Write the report to this file instead of stdout.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        activities = load_activities(args.csv_file)
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    metrics = compute_metrics(activities)
    if args.json:
        output = render_json(metrics)
    else:
        output = render_text(metrics, title=args.title)
    if args.output:
        try:
            with open(args.output, "w", encoding="utf-8") as handle:
                handle.write(output)
        except OSError as exc:
            print(f"Error: cannot write {args.output}: {exc}", file=sys.stderr)
            return 1
    else:
        print(output, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
