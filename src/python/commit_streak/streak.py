"""Core streak calculations (pure functions, no I/O).

Streak semantics:
- days after `today` are ignored, except tomorrow when it already has
  contributions (covers users ahead of the server timezone);
- a zero-contribution *today* does not break the current streak;
- excluded weekdays extend (increment) an already-active streak instead
  of breaking it. Excluded days do not apply to weekly mode.
"""
import re
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_USERNAME_RE = re.compile(r"(?!.*--)[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?")


def validate_username(username) -> bool:
    """GitHub username rules: 1-39 chars, alphanumerics/hyphens,
    no leading/trailing hyphen, no consecutive hyphens."""
    if not isinstance(username, str) or not username:
        return False
    return _USERNAME_RE.fullmatch(username) is not None


def normalize_days(days) -> list:
    """Normalize weekday names: ['Sunday', ' mon', 'TUE'] -> ['Sun', 'Mon', 'Tue'].
    Invalid entries are dropped. Input order preserved, duplicates removed."""
    if isinstance(days, str):
        days = days.split(",")
    out = []
    for day in days or []:
        norm = str(day).strip().lower().capitalize()[:3]
        if norm in WEEKDAYS and norm not in out:
            out.append(norm)
    return out


def parse_date(value) -> date:
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    s = str(value)
    if not _DATE_RE.match(s):
        raise ValueError(f"Invalid date: {value!r}")
    return datetime.strptime(s, "%Y-%m-%d").date()


def today_in_timezone(tz_name: str = "", now: datetime = None) -> date:
    """Current date in an IANA timezone (empty = local time).
    Raises ValueError for an unknown timezone."""
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    if not tz_name:
        return now.astimezone().date()
    try:
        tz = ZoneInfo(tz_name)
    except (ZoneInfoNotFoundError, ValueError, KeyError):
        raise ValueError("Invalid timezone.") from None
    return now.astimezone(tz).date()


def previous_sunday(d: date) -> date:
    # weekday(): Mon=0 .. Sun=6; days since Sunday:
    return d - timedelta(days=(d.weekday() + 1) % 7)


def flatten_contributions(days, today: date) -> list:
    """Normalize raw (date, count) pairs into a sorted, gap-filled list.

    - future dates dropped, except tomorrow with count > 0;
    - duplicate dates summed;
    - missing dates between first and last filled with 0 so gaps break streaks;
    - malformed dates / negative counts raise ValueError.
    Returns list of (date, count) tuples.
    """
    if isinstance(days, dict):
        items = list(days.items())
    else:
        items = list(days or [])
    tomorrow = today + timedelta(days=1)
    summed = {}
    for raw_date, raw_count in items:
        d = parse_date(raw_date)
        if isinstance(raw_count, bool):
            raise ValueError(f"Invalid contribution count: {raw_count!r}")
        if not isinstance(raw_count, int):
            # tolerate integral floats / numeric strings from JSON fixtures
            try:
                count = int(raw_count)  # type: ignore[arg-type]
            except (TypeError, ValueError):
                raise ValueError(f"Invalid contribution count: {raw_count!r}") from None
            if isinstance(raw_count, float) and not raw_count.is_integer():
                raise ValueError(f"Invalid contribution count: {raw_count!r}")
        else:
            count = raw_count
        if count < 0:
            raise ValueError(f"Invalid contribution count: {raw_count!r}")
        if d <= today or (d == tomorrow and count > 0):
            summed[d] = summed.get(d, 0) + count
    if not summed:
        return []
    keys = sorted(summed)
    out = []
    cur = keys[0]
    last = keys[-1]
    while cur <= last:
        out.append((cur, summed.get(cur, 0)))
        cur += timedelta(days=1)
    return out


def _weekday_abbr(d: date) -> str:
    return WEEKDAYS[(d.weekday() + 1) % 7]


def compute_stats(days, today: date, mode: str = "daily", exclude_days=()) -> dict:
    """Compute total/current/longest streaks from raw contribution days."""
    exclude = normalize_days(exclude_days)
    flat = flatten_contributions(days, today)
    if not flat:
        raise ValueError("No contributions found.")
    total = sum(c for _, c in flat)
    first_contrib = next((d for d, c in flat if c > 0), flat[0][0])

    if mode == "weekly":
        return _weekly_stats(flat, total, first_contrib, exclude)
    return _daily_stats(flat, total, first_contrib, exclude)


def _streak_part(d: date) -> dict:
    return {"start": d.isoformat(), "end": d.isoformat(), "length": 0}


def _daily_stats(flat, total, first_contrib, exclude) -> dict:
    first = flat[0][0]
    today_key = flat[-1][0]
    longest = _streak_part(first)
    current = _streak_part(first)
    for d, count in flat:
        if count > 0 or (current["length"] > 0 and _weekday_abbr(d) in exclude):
            current["length"] += 1
            current["end"] = d.isoformat()
            if current["length"] == 1:
                current["start"] = d.isoformat()
            if current["length"] > longest["length"]:
                longest = dict(current)
        elif d != today_key:
            current = {"start": today_key.isoformat(), "end": today_key.isoformat(), "length": 0}
    return {
        "mode": "daily",
        "totalContributions": total,
        "firstContribution": first_contrib.isoformat(),
        "longestStreak": longest,
        "currentStreak": current,
        "excludedDays": list(exclude),
    }


def _weekly_stats(flat, total, first_contrib, exclude) -> dict:
    first_week = previous_sunday(flat[0][0])
    longest = _streak_part(first_week)
    current = _streak_part(first_week)
    this_week = previous_sunday(flat[-1][0])

    weeks = {}
    for d, count in flat:
        weeks[previous_sunday(d)] = weeks.get(previous_sunday(d), 0) + count

    for week in sorted(weeks):
        count = weeks[week]
        if count > 0:
            current["length"] += 1
            current["end"] = week.isoformat()
            if current["length"] == 1:
                current["start"] = week.isoformat()
            if current["length"] > longest["length"]:
                longest = dict(current)
        elif week != this_week:
            current = {"start": this_week.isoformat(), "end": this_week.isoformat(), "length": 0}
    return {
        "mode": "weekly",
        "totalContributions": total,
        "firstContribution": first_contrib.isoformat(),
        "longestStreak": longest,
        "currentStreak": current,
        "excludedDays": [],
    }


def demo_days(today: date) -> list:
    """Deterministic sample calendar ending today (for demo/offline use).

    Plants an 86-day longest streak (~400 days ago) and a 16-day current
    streak ending today, plus scattered single contributions.
    Returns list of (date_str, count).
    """
    start = today - timedelta(days=729)
    days = []
    cur = start
    i = 0
    while cur <= today:
        count = 0
        if i % 37 == 0:
            count = 3
        days.append([cur.isoformat(), count])
        cur += timedelta(days=1)
        i += 1
    # longest streak: 86 consecutive days ending 400 days before today
    long_end_idx = len(days) - 401
    for idx in range(long_end_idx - 85, long_end_idx + 1):
        if 0 <= idx < len(days):
            days[idx][1] = 2
    # current streak: last 16 days including today
    for idx in range(len(days) - 16, len(days)):
        days[idx][1] = 4
    return [(d, c) for d, c in days]


def demo_stats(today: date, mode: str = "daily", exclude_days=()) -> dict:
    return compute_stats(demo_days(today), today, mode=mode, exclude_days=exclude_days)
