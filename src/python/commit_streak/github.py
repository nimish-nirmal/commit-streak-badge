"""GitHub GraphQL contribution-calendar fetching (stdlib only)."""
import json
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

GRAPHQL_URL = "https://api.github.com/graphql"

_QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    createdAt
    contributionsCollection(from: $from, to: $to) {
      firstContributionYear
      contributionCalendar {
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
""".strip()


class StreakError(Exception):
    code = 500
    public_message = "GitHub API error. Try again later."


class UserNotFoundError(StreakError):
    code = 404
    public_message = "Could not find a user with that name."


class RateLimitedError(StreakError):
    code = 429
    public_message = "GitHub API rate limit exceeded. Try again later."


class ConfigError(StreakError):
    code = 500
    public_message = "Server is not configured with a GitHub token."


class GitHubApiError(StreakError):
    code = 502
    public_message = "GitHub API error. Try again later."


def _default_post(url, body: bytes, headers: dict):
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, resp.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise GitHubApiError(str(e)) from e


def _parse_year_response(payload: dict):
    """Return (created_at, first_contribution_year, days) or raise."""
    errors = payload.get("errors") or []
    for err in errors:
        if err.get("type") == "NOT_FOUND":
            raise UserNotFoundError("user not found")
    data = (payload.get("data") or {}).get("user")
    if data is None:
        if errors:
            raise GitHubApiError(str(errors))
        raise UserNotFoundError("user not found")
    created_at = data.get("createdAt") or ""
    coll = data.get("contributionsCollection") or {}
    first_year = coll.get("firstContributionYear")
    cal = coll.get("contributionCalendar") or {}
    days = []
    for week in cal.get("weeks", []):
        for day in week.get("contributionDays", []):
            days.append((day["date"], int(day["contributionCount"])))
    return created_at, first_year, days


def fetch_year(user: str, year: int, token: str, post_fn=None) -> tuple:
    post_fn = post_fn or _default_post
    body = json.dumps({
        "query": _QUERY,
        "variables": {
            "login": user,
            "from": f"{year}-01-01T00:00:00Z",
            "to": f"{year}-12-31T23:59:59Z",
        },
    }).encode("utf-8")
    headers = {
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json",
        "User-Agent": "commit-streak-badge",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    status, text = post_fn(GRAPHQL_URL, body, headers)
    if status in (403, 429):
        # GitHub returns rate-limit details in body/headers; treat as rate limited
        try:
            payload = json.loads(text)
        except (TypeError, ValueError):
            payload = {}
        msg = str(payload)
        if "rate limit" in msg.lower() or status == 429:
            raise RateLimitedError(text[:200])
        raise GitHubApiError(text[:200])
    if status == 401:
        raise ConfigError("GitHub token rejected (401).")
    if status != 200:
        raise GitHubApiError(f"GitHub API HTTP {status}")
    try:
        payload = json.loads(text)
    except (TypeError, ValueError) as e:
        raise GitHubApiError("invalid GraphQL response") from e
    return _parse_year_response(payload)


def _fetch_year_retry(user, year, token, post_fn):
    try:
        return fetch_year(user, year, token, post_fn)
    except RateLimitedError:
        raise
    except GitHubApiError:
        return fetch_year(user, year, token, post_fn)  # retry once


def fetch_contribution_days(user: str, token: str, starting_year=None, post_fn=None, current_year=None):
    """Fetch (days, created_year) for all years from account creation.

    Current year is fetched first to learn createdAt.
    Returns (list[(date_str, count)], created_year:int).
    """
    post_fn = post_fn or _default_post
    current_year = current_year or datetime.now(timezone.utc).year
    created_at, first_year, current_days = _fetch_year_retry(user, current_year, token, post_fn)
    created_year = None
    if created_at:
        try:
            created_year = datetime.strptime(created_at[:10], "%Y-%m-%d").year
        except ValueError:
            created_year = None
    if created_year is None:
        created_year = current_year

    min_year = max(2005, int(starting_year)) if starting_year else created_year
    years = list(range(min_year, current_year))
    extra = []
    if first_year is not None and int(first_year) < min_year:
        extra.append(int(first_year))
    all_years = sorted(set(extra + years))

    days = list(current_days)
    if all_years:
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda y: _fetch_year_retry(user, y, token, post_fn), all_years))
        for _created, _first, year_days in results:
            days.extend(year_days)
    days.sort(key=lambda item: item[0])
    return days, created_year
