"""SVG card rendering (original implementation).

The JavaScript implementation in src/js/svg.js produces identical
output for the same inputs (verified by parity tests).
"""
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
import re

from .themes import resolve_theme

_FONT = '"Segoe UI", Ubuntu, sans-serif'
_MONTHS_SHORT = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
_MONTHS_FULL = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]
_DAYS_SHORT = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]  # weekday(): Mon=0
_DAYS_FULL = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

FIRE_PATH = (
    "M2,0.5 C4.5,4 7.5,7.5 7.5,12.5 C7.5,17.5 4,22 0,22 "
    "C-4,22 -7.5,17.8 -7.5,13 C-7.5,10.5 -6,8.5 -4.5,10 C-4.8,7 -3,3.5 2,0.5 Z "
    "M0,19.5 C-1.8,19.5 -3.2,17.2 -2.8,14.6 C-2.5,12.8 -1.2,11.8 0,10.8 "
    "C1.2,12.2 2.7,13.4 2.8,15.4 C2.9,17.8 1.6,19.5 0,19.5 Z"
)


def escape_xml(text) -> str:
    s = str(text)
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )


def fmt_num(value) -> str:
    """Format a coordinate: integers without decimals."""
    f = float(value)
    if abs(f - round(f)) < 1e-9:
        return str(int(round(f)))
    return f"{f:.2f}".rstrip("0").rstrip(".")


def _is_true(value) -> bool:
    return str(value or "").lower() in ("true", "1", "yes")


def format_number(num, short: bool = False) -> str:
    n = int(num)
    if not short:
        return f"{n:,}"
    units = ["", "K", "M", "B", "T"]
    value = Decimal(n)
    idx = 0
    while value >= 1000 and idx < len(units) - 1:
        value /= 1000
        idx += 1
    rounded = value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    # Carry-over: rounding may push the value to exactly 1000 at the current
    # unit (e.g. 999999 -> 1000.0K), which belongs in the next unit (1.0M).
    if rounded >= 1000 and idx < len(units) - 1:
        value = rounded / 1000
        idx += 1
        rounded = value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    text = format(rounded, "f")
    if idx == 0:
        # No unit applied: show a plain integer.
        return str(int(rounded))
    # Always show one decimal once a unit is applied (1.0K, 1.3K, 1.0M ...).
    return text + units[idx]


def _php_date_tokens(d, fmt: str) -> str:
    out = []
    i = 0
    while i < len(fmt):
        ch = fmt[i]
        if ch == "\\" and i + 1 < len(fmt):
            out.append(fmt[i + 1])
            i += 2
            continue
        if ch == "d":
            out.append(f"{d.day:02d}")
        elif ch == "j":
            out.append(str(d.day))
        elif ch == "D":
            out.append(_DAYS_SHORT[d.weekday()])
        elif ch == "l":
            out.append(_DAYS_FULL[d.weekday()])
        elif ch == "M":
            out.append(_MONTHS_SHORT[d.month - 1])
        elif ch == "F":
            out.append(_MONTHS_FULL[d.month - 1])
        elif ch == "m":
            out.append(f"{d.month:02d}")
        elif ch == "n":
            out.append(str(d.month))
        elif ch == "Y":
            out.append(f"{d.year:04d}")
        elif ch == "y":
            out.append(f"{d.year % 100:02d}")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def format_date(date_str, fmt=None, current_year=None) -> str:
    if not date_str:
        return ""
    d = datetime.strptime(str(date_str), "%Y-%m-%d").date()
    cy = current_year if current_year is not None else datetime.now().year
    if fmt:
        if d.year == cy:
            # Drop bracketed optional tokens (e.g. [Y]) plus any single adjacent
            # separator so no dangling punctuation remains: "M j [Y]" -> "M j",
            # "[Y]-M" -> "M".
            pattern = re.sub(r"^\[.*?\][-:,\s]?", "", str(fmt))
            pattern = re.sub(r"[-:,\s]?\[.*?\]\s*$", "", pattern)
        else:
            pattern = str(fmt).replace("[", "").replace("]", "")
        return _php_date_tokens(d, pattern)
    if d.year == cy:
        return f"{_MONTHS_SHORT[d.month - 1]} {d.day}"
    return f"{_MONTHS_SHORT[d.month - 1]} {d.day}, {d.year}"


def _word_wrap(text: str, width: int) -> str:
    if width <= 0:
        return text
    lines = []
    for paragraph in text.split("\n"):
        words = paragraph.split(" ")
        line = ""
        for word in words:
            while len(word) > width:  # hard-break very long words
                if line:
                    lines.append(line)
                    line = ""
                lines.append(word[:width])
                word = word[width:]
            if not line:
                line = word
            elif len(line) + 1 + len(word) <= width:
                line = line + " " + word
            else:
                lines.append(line)
                line = word
        lines.append(line)
    return "\n".join(lines)


def split_lines(text: str, max_chars: int, line1_offset) -> str:
    s = str(text)
    if max_chars > 0 and len(s) > max_chars and "\n" not in s:
        if " - " in s:
            s = s.replace(" - ", "\n- ")
        else:
            s = _word_wrap(s, max_chars)
    if "\n" not in s:
        return escape_xml(s)
    lines = s.split("\n")
    first = lines[0]
    rest = " ".join(lines[1:])
    return (
        f"<tspan x='0' dy='{fmt_num(line1_offset)}'>{escape_xml(first)}</tspan>"
        f"<tspan x='0' dy='16'>{escape_xml(rest)}</tspan>"
    )


def _card_width(params, num_columns) -> int:
    try:
        w = int(float(params.get("card_width") or 495))
    except (TypeError, ValueError):
        w = 495
    w = max(100 * num_columns, w)
    return min(w, 3000)


def _card_height(params) -> int:
    try:
        h = int(float(params.get("card_height") or 195))
    except (TypeError, ValueError):
        h = 195
    h = max(170, h)
    return min(h, 2000)


def _border_radius(params) -> float:
    try:
        r = float(params.get("border_radius") if params.get("border_radius") not in (None, "") else 4.5)
    except (TypeError, ValueError):
        r = 4.5
    return max(0.0, min(248.0, r))


def _gradient_def(theme) -> str:
    grad = theme.get("gradient")
    if not grad:
        return ""
    stops = grad["stops"]
    parts = [f"<linearGradient id='gradient' gradientTransform='rotate({grad['angle']})' gradientUnits='userSpaceOnUse'>"]
    count = len(stops)
    for i, color in enumerate(stops):
        offset = (i * 100) / (count - 1) if count > 1 else 0
        parts.append(f"<stop offset='{fmt_num(offset)}%' stop-color='{color}' />")
    parts.append("</linearGradient>")
    return "".join(parts)


def _text(x, y, fill, size, weight, content, style=""):
    style_attr = f" style='{style}'" if style else ""
    return (
        f"<text x='0' y='{fmt_num(y)}' stroke-width='0' text-anchor='middle' fill='{fill}' stroke='none' "
        f"font-family='{ _FONT }' font-weight='{weight}' font-size='{fmt_num(size)}px' "
        f"font-style='normal'{style_attr}>{content}</text>"
    )


def render_card(stats: dict, params: dict = None, current_year=None) -> str:
    params = params or {}
    theme = resolve_theme(params)
    disable_anim = _is_true(params.get("disable_animations"))
    short = _is_true(params.get("short_numbers"))
    date_fmt = params.get("date_format") or None

    show_total = not _is_true(params.get("hide_total_contributions"))
    show_current = not _is_true(params.get("hide_current_streak"))
    show_longest = not _is_true(params.get("hide_longest_streak"))
    flags = [show_total, show_current, show_longest]
    num_columns = sum(1 for f in flags if f)
    if num_columns == 0:
        raise ValueError("Nothing to display: all sections are hidden.")

    card_w = _card_width(params, num_columns)
    card_h = _card_height(params)
    radius = _border_radius(params)
    h_off = (card_h - 195) / 2
    col_w = card_w / num_columns
    offsets = [col_w / 2 + col_w * i for i in range(num_columns)]
    visible_idx = 0
    total_off = current_off = longest_off = None
    if show_total:
        total_off = offsets[visible_idx]; visible_idx += 1
    if show_current:
        current_off = offsets[visible_idx]; visible_idx += 1
    if show_longest:
        longest_off = offsets[visible_idx]; visible_idx += 1

    weekly = stats.get("mode") == "weekly"
    labels = {
        "total": "Total Contributions",
        "current": "Week Streak" if weekly else "Current Streak",
        "longest": "Longest Week Streak" if weekly else "Longest Streak",
    }
    max_label = int(col_w / 7.5) if num_columns else 0
    max_date = int(col_w / 6) if num_columns else 0

    total_num = format_number(stats["totalContributions"], short)
    first_str = format_date(stats.get("firstContribution") or "", date_fmt, current_year)
    total_range_raw = f"{first_str} - Present" if first_str else "Present"

    def _range(part):
        s = format_date(part["start"], date_fmt, current_year)
        e = format_date(part["end"], date_fmt, current_year)
        return s if s == e else f"{s} - {e}"

    cur_range_raw = _range(stats["currentStreak"])
    long_range_raw = _range(stats["longestStreak"])

    anim = not disable_anim
    fade = (lambda delay: f"opacity: 0; animation: fadein 0.5s linear forwards {'%g' % delay}s") if anim else (lambda delay: "")
    curr_style = "animation: currstreak 0.6s linear forwards" if anim else ""

    style_block = ""
    if anim:
        style_block = (
            "<style>"
            "@keyframes currstreak { 0% { font-size: 3px; opacity: 0.2; } "
            "80% { font-size: 34px; opacity: 1; } 100% { font-size: 28px; opacity: 1; } }"
            "@keyframes fadein { 0% { opacity: 0; } 100% { opacity: 1; } }"
            "</style>"
        )

    bars = []
    for i in range(num_columns - 1):
        x = col_w * (i + 1)
        bars.append(
            f"<line x1='{fmt_num(x)}' y1='{fmt_num(28 + h_off / 2)}' x2='{fmt_num(x)}' y2='{fmt_num(170 + h_off)}' "
            f"vector-effect='non-scaling-stroke' stroke-width='1' stroke='{theme['stroke']}' "
            f"stroke-linejoin='miter' stroke-linecap='square' stroke-miterlimit='3'/>"
        )

    def side_group(off, num, label, range_raw, delay_num):
        return (
            f"<g style='isolation: isolate'>"
            f"<g transform='translate({fmt_num(off)}, {fmt_num(48 + h_off)})'>"
            f"{_text(0, 32, theme['sideNums'], 28, 700, escape_xml(num), fade(delay_num))}</g>"
            f"<g transform='translate({fmt_num(off)}, {fmt_num(84 + h_off)})'>"
            f"{_text(0, 32, theme['sideLabels'], 14, 400, split_lines(label, max_label, -9), fade(delay_num + 0.1))}</g>"
            f"<g transform='translate({fmt_num(off)}, {fmt_num(114 + h_off)})'>"
            f"{_text(0, 32, theme['dates'], 12, 400, split_lines(range_raw, max_date, 0), fade(delay_num + 0.2))}</g>"
            f"</g>"
        )

    parts = []
    parts.append(
        f"<svg xmlns='http://www.w3.org/2000/svg' xmlns:xlink='http://www.w3.org/1999/xlink' "
        f"style='isolation: isolate' viewBox='0 0 {fmt_num(card_w)} {fmt_num(card_h)}' "
        f"width='{fmt_num(card_w)}px' height='{fmt_num(card_h)}px' direction='ltr' role='img'>"
    )
    parts.append("<title>GitHub Streak</title>")
    if style_block:
        parts.append(style_block)
    mask_cy = 32 + h_off
    parts.append(
        "<defs>"
        f"<clipPath id='outer_rectangle'><rect width='{fmt_num(card_w)}' height='{fmt_num(card_h)}' rx='{fmt_num(radius)}'/></clipPath>"
        f"<mask id='mask_out_ring_behind_fire'><rect width='{fmt_num(card_w)}' height='{fmt_num(card_h)}' fill='white'/>"
        f"<ellipse id='mask-ellipse' cx='{fmt_num(current_off or 0)}' cy='{fmt_num(mask_cy)}' rx='13' ry='18' fill='black'/></mask>"
        f"{_gradient_def(theme)}"
        "</defs>"
    )
    parts.append("<g clip-path='url(#outer_rectangle)'>")
    parts.append(
        f"<g style='isolation: isolate'><rect stroke='{theme['border']}' fill='{theme['background']}' "
        f"rx='{fmt_num(radius)}' x='0.5' y='0.5' width='{fmt_num(card_w - 1)}' height='{fmt_num(card_h - 1)}'/></g>"
    )
    if bars:
        parts.append(f"<g style='isolation: isolate'>{''.join(bars)}</g>")

    if show_total:
        parts.append(side_group(total_off, total_num, labels["total"], total_range_raw, 0.6))

    if show_current:
        ring_style = fade(0.4)
        ring_style_attr = f" style='{ring_style}'" if ring_style else ""
        fire_style = fade(0.6)
        fire_style_attr = f" style='{fire_style}'" if fire_style else ""
        parts.append(
            "<g style='isolation: isolate'>"
            f"<g transform='translate({fmt_num(current_off)}, {fmt_num(108 + h_off)})'>"
            f"{_text(0, 32, theme['currStreakLabel'], 14, 700, split_lines(labels['current'], max_label, -9), fade(0.9))}</g>"
            f"<g transform='translate({fmt_num(current_off)}, {fmt_num(145 + h_off)})'>"
            f"{_text(0, 21, theme['dates'], 12, 400, split_lines(cur_range_raw, max_date, 0), fade(0.9))}</g>"
            f"<g mask='url(#mask_out_ring_behind_fire)'><circle cx='{fmt_num(current_off)}' cy='{fmt_num(71 + h_off)}' r='40' fill='none' "
            f"stroke='{theme['ring']}' stroke-width='5'{ring_style_attr}></circle></g>"
            f"<g transform='translate({fmt_num(current_off)}, {fmt_num(19.5 + h_off)})' stroke-opacity='0'{fire_style_attr}>"
            f"<path d='M -12 -0.5 L 15 -0.5 L 15 23.5 L -12 23.5 L -12 -0.5 Z' fill='none'/>"
            f"<path d='{FIRE_PATH}' fill='{theme['fire']}' stroke-opacity='0'/></g>"
            f"<g transform='translate({fmt_num(current_off)}, {fmt_num(48 + h_off)})'>"
            f"{_text(0, 32, theme['currStreakNum'], 28, 700, escape_xml(format_number(stats['currentStreak']['length'], short)), curr_style)}</g>"
            "</g>"
        )

    if show_longest:
        parts.append(side_group(
            longest_off,
            format_number(stats["longestStreak"]["length"], short),
            labels["longest"], long_range_raw, 1.2,
        ))

    excluded = stats.get("excludedDays") or []
    if excluded:
        note = "* Excluding " + ", ".join(excluded)
        note_text = _text(0, 0, theme["excludeDaysLabel"], 10, 400, escape_xml(note), fade(0.9))
        # _text centers; corner note must be start-anchored:
        note_text = note_text.replace("text-anchor='middle'", "text-anchor='start'")
        parts.append(
            f"<g style='isolation: isolate'><g transform='translate(5,{fmt_num(card_h - 8)})'>{note_text}</g></g>"
        )

    parts.append("</g></svg>")
    return "".join(parts)


def render_error(message: str, params: dict = None) -> str:
    params = params or {}
    theme = resolve_theme(params)
    card_w = _card_width(params, 3)
    card_h = _card_height(params)
    radius = _border_radius(params)
    h_off = (card_h - 195) / 2
    center = card_w / 2
    label_y = card_h / 2 + 10.5
    msg = escape_xml(message)
    parts = []
    parts.append(
        f"<svg xmlns='http://www.w3.org/2000/svg' xmlns:xlink='http://www.w3.org/1999/xlink' "
        f"style='isolation: isolate' viewBox='0 0 {fmt_num(card_w)} {fmt_num(card_h)}' "
        f"width='{fmt_num(card_w)}px' height='{fmt_num(card_h)}px' role='img'>"
    )
    parts.append(f"<title>{msg}</title>")
    parts.append(
        "<defs>"
        f"<clipPath id='outer_rectangle'><rect width='{fmt_num(card_w)}' height='{fmt_num(card_h)}' rx='{fmt_num(radius)}'/></clipPath>"
        f"{_gradient_def(theme)}"
        "</defs>"
    )
    parts.append("<g clip-path='url(#outer_rectangle)'>")
    parts.append(
        f"<g style='isolation: isolate'><rect stroke='{theme['border']}' fill='{theme['background']}' "
        f"rx='{fmt_num(radius)}' x='0.5' y='0.5' width='{fmt_num(card_w - 1)}' height='{fmt_num(card_h - 1)}'/></g>"
    )
    parts.append(
        "<g style='isolation: isolate'>"
        f"<g transform='translate({fmt_num(center)}, {fmt_num(h_off)})'>"
        f"<circle cx='0' cy='80' r='42' fill='none' stroke='{theme['fire']}' stroke-width='5'/>"
        f"<circle cx='-15' cy='70' r='5' fill='{theme['fire']}'/>"
        f"<circle cx='15' cy='70' r='5' fill='{theme['fire']}'/>"
        f"<path d='M-17,100 Q0,88 17,100' fill='none' stroke='{theme['fire']}' stroke-width='5' stroke-linecap='round'/>"
        "</g>"
        f"<g transform='translate({fmt_num(center)}, {fmt_num(label_y)})'>"
        f"{_text(0, 50, theme['sideLabels'], 14, 400, msg)}"
        "</g>"
        "</g>"
    )
    parts.append("</g></svg>")
    return "".join(parts)
