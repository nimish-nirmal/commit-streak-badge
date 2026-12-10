"""Transport-independent request handler shared by the HTTP server,
WSGI app, Vercel Python function, CLI and tests.

handle_request(params, token=..., fetch_days=..., fixture_days=..., now=...)
    -> (status:int, headers:dict, body:str)

Contract:
- type=svg (default): always HTTP 200; errors render an error card so
  GitHub's README image proxy (Camo) displays a message instead of a
  broken image.
- type=json: proper status codes, body {"error": msg, "code": n} on error.
- type=png: not supported by this deployment (error card / 501 JSON).
"""
import json
import os
from datetime import datetime, timedelta, timezone

from . import github as gh
from .streak import compute_stats, normalize_days, today_in_timezone, validate_username
from .svg import render_card, render_error

SVG_TYPE = "image/svg+xml; charset=utf-8"
JSON_TYPE = "application/json; charset=utf-8"


def _is_true(value) -> bool:
    return str(value or "").lower() in ("true", "1", "yes")


def _parse_starting_year(params):
    raw = params.get("starting_year")
    if raw in (None, ""):
        return None
    try:
        year = int(float(raw))
    except (TypeError, ValueError):
        return None
    return max(2005, year)


def _cache_seconds(now: datetime) -> int:
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    next_midnight = (now.astimezone(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1))
    secs = int((next_midnight - now.astimezone(timezone.utc)).total_seconds())
    return max(60, secs)


def _headers(content_type, cache_max_age, extra=None):
    h = {
        "Content-Type": content_type,
        "Access-Control-Allow-Origin": "*",
        "X-Content-Type-Options": "nosniff",
    }
    if cache_max_age is not None:
        h["Cache-Control"] = f"public, max-age={cache_max_age}, stale-while-revalidate=86400"
    if extra:
        h.update(extra)
    return h


def _error(params, message, code, cache_secs):
    req_type = str(params.get("type") or "svg").lower()
    if req_type == "json":
        body = json.dumps({"error": message, "code": code}, separators=(",", ":"))
        return code, _headers(JSON_TYPE, 300 if code >= 500 else cache_secs), body
    # svg (and png) errors: always 200 error card
    return 200, _headers(SVG_TYPE, 300), render_error(message, params)


def handle_request(params: dict, token=None, fetch_days=None, fixture_days=None, now=None) -> tuple:
    params = params or {}
    now = now or datetime.now(timezone.utc)
    cache_secs = _cache_seconds(now)
    req_type = str(params.get("type") or "svg").lower()

    def err(message, code):
        return _error(params, message, code, cache_secs)

    if req_type == "png":
        return err("PNG output is not supported by this deployment. Use type=svg.", 501)
    if req_type not in ("svg", "json"):
        req_type = "svg"

    user = str(params.get("user") or "").strip()
    if not user:
        return err("Missing user parameter. Add ?user=<username>", 400)
    if not validate_username(user):
        return err("Invalid username.", 400)

    tz_name = str(params.get("timezone") or "")
    try:
        today = today_in_timezone(tz_name, now)
    except ValueError:
        return err("Invalid timezone.", 400)

    mode = str(params.get("mode") or "daily").lower()
    if mode not in ("daily", "weekly"):
        mode = "daily"
    exclude = normalize_days(params.get("exclude_days") or "")

    if (
        _is_true(params.get("hide_total_contributions"))
        and _is_true(params.get("hide_current_streak"))
        and _is_true(params.get("hide_longest_streak"))
    ):
        return err("Nothing to display: all sections are hidden.", 400)

    # --- fetch contribution days ---
    try:
        if fixture_days is not None:
            days = fixture_days
        else:
            fetch_fn = fetch_days or gh.fetch_contribution_days
            tok = token if token is not None else (os.environ.get("GITHUB_TOKEN") or os.environ.get("TOKEN") or os.environ.get("STREAK_TOKEN") or "")
            if not tok:
                raise gh.ConfigError("no token configured")
            result = fetch_fn(user, tok, starting_year=_parse_starting_year(params))
            # fetchers may return days or (days, created_year)
            days = result[0] if isinstance(result, tuple) else result
    except gh.StreakError as e:
        return err(e.public_message, e.code)
    except Exception:  # never leak stack traces / API response bodies to clients
        return err(gh.GitHubApiError.public_message, 502)

    # --- compute stats ---
    try:
        stats = compute_stats(days, today, mode=mode, exclude_days=exclude)
    except ValueError as e:
        msg = str(e) or "No contributions found."
        return err(msg, 400 if msg == "No contributions found." else 400)

    if req_type == "json":
        body = json.dumps(stats, separators=(",", ":"))
        return 200, _headers(JSON_TYPE, cache_secs), body

    try:
        body = render_card(stats, params, current_year=today.year)
    except ValueError as e:
        return err(str(e), 400)
    return 200, _headers(SVG_TYPE, cache_secs), body
