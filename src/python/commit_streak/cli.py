"""CLI: generate a streak SVG (or JSON) for a user.

Examples:
  python -m commit_streak.cli --user octocat --theme dark --output streak.svg
  python -m commit_streak.cli --demo --output demo.svg
  python -m commit_streak.cli --calendar-file calendar.json --user octocat
  python -m commit_streak.cli --options "user=octocat&theme=dark" --output out.svg
Token: GITHUB_TOKEN env (or --token). Live mode requires a token.
"""
import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path
from urllib.parse import parse_qsl

from .handler import handle_request
from .streak import demo_days


def _load_calendar_file(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    days = data["days"] if isinstance(data, dict) else data
    return [(d, int(c)) for d, c in days]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Generate a GitHub streak SVG card")
    ap.add_argument("--user", default="")
    ap.add_argument("--theme", default="default")
    ap.add_argument("--options", default="", help='query-string style options, e.g. "user=octocat&theme=dark"')
    ap.add_argument("--output", "-o", default="-", help="output file (default stdout)")
    ap.add_argument("--type", default="svg", choices=["svg", "json"])
    ap.add_argument("--demo", action="store_true", help="use deterministic sample data (no token/network)")
    ap.add_argument("--calendar-file", default="", help="JSON fixture {\"days\": [[date, count], ...]}")
    ap.add_argument("--token", default="")
    args = ap.parse_args(argv)

    params = dict(parse_qsl(args.options, keep_blank_values=True)) if args.options else {}
    if args.user:
        params["user"] = args.user
    if args.theme != "default" or "theme" not in params:
        params.setdefault("theme", args.theme)
    params["type"] = args.type

    fixture = None
    if args.demo:
        fixture = demo_days(date.today())
    elif args.calendar_file:
        fixture = _load_calendar_file(args.calendar_file)

    token = args.token or os.environ.get("GITHUB_TOKEN") or os.environ.get("TOKEN") or os.environ.get("STREAK_TOKEN") or ""
    status, _headers, body = handle_request(params, token=token, fixture_days=fixture)

    if args.output == "-":
        sys.stdout.write(body if body.endswith("\n") else body + "\n")
    else:
        Path(args.output).write_text(body, encoding="utf-8")
    # svg errors are HTTP 200 by design; CLI signals failure via exit code
    # when the body is an error card / error JSON.
    if args.type == "json":
        try:
            if "error" in json.loads(body):
                return 1
        except (TypeError, ValueError):
            return 1
    elif status != 200 or "<title>GitHub Streak</title>" not in body:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
