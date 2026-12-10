#!/usr/bin/env python3
"""Generate src/themes.json from the original theme catalog defined below.

The themes and CSS color keyword list in this file are authored for
commit-streak-badge. Run: python3 scripts/gen_themes.py
Output: src/themes.json (single source of truth for Python, JavaScript
and the demo site).
"""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "src" / "themes.json"

# Each theme: background, border, stroke, ring, fire, currStreakNum,
# sideNums, currStreakLabel, sideLabels, dates, excludeDaysLabel.
# `background` may also be a gradient spec: "angle,start,end[,more]".
THEMES = {
    "default": {
        "background": "#FFFFFF", "border": "#D8DEE4", "stroke": "#D8DEE4",
        "ring": "#E8590C", "fire": "#E8590C", "currStreakNum": "#1F2328",
        "sideNums": "#1F2328", "currStreakLabel": "#E8590C", "sideLabels": "#1F2328",
        "dates": "#59636E", "excludeDaysLabel": "#59636E",
    },
    "dark": {
        "background": "#0D1117", "border": "#30363D", "stroke": "#30363D",
        "ring": "#F0883E", "fire": "#F0883E", "currStreakNum": "#E6EDF3",
        "sideNums": "#E6EDF3", "currStreakLabel": "#F0883E", "sideLabels": "#E6EDF3",
        "dates": "#8B949E", "excludeDaysLabel": "#8B949E",
    },
    "highcontrast": {
        "background": "#000000", "border": "#F5F5F5", "stroke": "#F5F5F5",
        "ring": "#FFD60A", "fire": "#FFD60A", "currStreakNum": "#FFFFFF",
        "sideNums": "#FFFFFF", "currStreakLabel": "#FFD60A", "sideLabels": "#FFFFFF",
        "dates": "#D9D9D9", "excludeDaysLabel": "#D9D9D9",
    },
    "transparent": {
        "background": "#0000", "border": "#D0D7DE", "stroke": "#D0D7DE",
        "ring": "#0969DA", "fire": "#0969DA", "currStreakNum": "#0969DA",
        "sideNums": "#0969DA", "currStreakLabel": "#0969DA", "sideLabels": "#0969DA",
        "dates": "#57606A", "excludeDaysLabel": "#57606A",
    },
    "ember": {
        "background": "#1C1917", "border": "#44403C", "stroke": "#44403C",
        "ring": "#FB923C", "fire": "#F97316", "currStreakNum": "#FDBA74",
        "sideNums": "#FED7AA", "currStreakLabel": "#FB923C", "sideLabels": "#FDBA74",
        "dates": "#A8A29E", "excludeDaysLabel": "#A8A29E",
    },
    "midnight": {
        "background": "#0B1220", "border": "#1E3A5F", "stroke": "#1E3A5F",
        "ring": "#38BDF8", "fire": "#38BDF8", "currStreakNum": "#BAE6FD",
        "sideNums": "#E0F2FE", "currStreakLabel": "#38BDF8", "sideLabels": "#E0F2FE",
        "dates": "#7DD3FC", "excludeDaysLabel": "#7DD3FC",
    },
    "ocean": {
        "background": "#06202B", "border": "#155E75", "stroke": "#155E75",
        "ring": "#22D3EE", "fire": "#22D3EE", "currStreakNum": "#A5F3FC",
        "sideNums": "#CFFAFE", "currStreakLabel": "#22D3EE", "sideLabels": "#CFFAFE",
        "dates": "#67E8F9", "excludeDaysLabel": "#67E8F9",
    },
    "forest": {
        "background": "#0C1F16", "border": "#14532D", "stroke": "#14532D",
        "ring": "#4ADE80", "fire": "#4ADE80", "currStreakNum": "#BBF7D0",
        "sideNums": "#DCFCE7", "currStreakLabel": "#4ADE80", "sideLabels": "#DCFCE7",
        "dates": "#86EFAC", "excludeDaysLabel": "#86EFAC",
    },
    "violet": {
        "background": "#17102B", "border": "#3B2A63", "stroke": "#3B2A63",
        "ring": "#A78BFA", "fire": "#A78BFA", "currStreakNum": "#DDD6FE",
        "sideNums": "#EDE9FE", "currStreakLabel": "#A78BFA", "sideLabels": "#EDE9FE",
        "dates": "#C4B5FD", "excludeDaysLabel": "#C4B5FD",
    },
    "rose": {
        "background": "#2B0F1D", "border": "#6D213C", "stroke": "#6D213C",
        "ring": "#FB7185", "fire": "#FB7185", "currStreakNum": "#FECDD3",
        "sideNums": "#FFE4E6", "currStreakLabel": "#FB7185", "sideLabels": "#FFE4E6",
        "dates": "#FDA4AF", "excludeDaysLabel": "#FDA4AF",
    },
    "gold": {
        "background": "#1A1405", "border": "#713F12", "stroke": "#713F12",
        "ring": "#FACC15", "fire": "#FACC15", "currStreakNum": "#FEF08A",
        "sideNums": "#FEF9C3", "currStreakLabel": "#FACC15", "sideLabels": "#FEF9C3",
        "dates": "#FDE047", "excludeDaysLabel": "#FDE047",
    },
    "cyber": {
        "background": "#050807", "border": "#134E4A", "stroke": "#134E4A",
        "ring": "#2DD4BF", "fire": "#FF2E88", "currStreakNum": "#5EEAD4",
        "sideNums": "#99F6E4", "currStreakLabel": "#FF2E88", "sideLabels": "#5EEAD4",
        "dates": "#2DD4BF", "excludeDaysLabel": "#2DD4BF",
    },
    "coffee": {
        "background": "#1B120B", "border": "#5B3A24", "stroke": "#5B3A24",
        "ring": "#D97706", "fire": "#D97706", "currStreakNum": "#F5D7AE",
        "sideNums": "#FBE8C8", "currStreakLabel": "#D97706", "sideLabels": "#FBE8C8",
        "dates": "#C8A276", "excludeDaysLabel": "#C8A276",
    },
    "nordic": {
        "background": "#2E3440", "border": "#4C566A", "stroke": "#4C566A",
        "ring": "#88C0D0", "fire": "#88C0D0", "currStreakNum": "#ECEFF4",
        "sideNums": "#E5E9F0", "currStreakLabel": "#88C0D0", "sideLabels": "#E5E9F0",
        "dates": "#D8DEE9", "excludeDaysLabel": "#D8DEE9",
    },
    "night": {
        "background": "#282A36", "border": "#44475A", "stroke": "#44475A",
        "ring": "#FF79C6", "fire": "#FF79C6", "currStreakNum": "#F8F8F2",
        "sideNums": "#F8F8F2", "currStreakLabel": "#FF79C6", "sideLabels": "#F8F8F2",
        "dates": "#BD93F9", "excludeDaysLabel": "#BD93F9",
    },
    "warm-dark": {
        "background": "#262626", "border": "#504945", "stroke": "#504945",
        "ring": "#E8B93E", "fire": "#FE8019", "currStreakNum": "#F2E5BC",
        "sideNums": "#EBDBB2", "currStreakLabel": "#FE8019", "sideLabels": "#EBDBB2",
        "dates": "#B8BB26", "excludeDaysLabel": "#B8BB26",
    },
    "pastel": {
        "background": "#FFF7ED", "border": "#FDBA74", "stroke": "#FDBA74",
        "ring": "#EA580C", "fire": "#EA580C", "currStreakNum": "#9A3412",
        "sideNums": "#7C2D12", "currStreakLabel": "#EA580C", "sideLabels": "#7C2D12",
        "dates": "#C2410C", "excludeDaysLabel": "#C2410C",
    },
    "mint": {
        "background": "#ECFDF5", "border": "#6EE7B7", "stroke": "#6EE7B7",
        "ring": "#059669", "fire": "#059669", "currStreakNum": "#064E3B",
        "sideNums": "#065F46", "currStreakLabel": "#059669", "sideLabels": "#065F46",
        "dates": "#047857", "excludeDaysLabel": "#047857",
    },
    "lavender": {
        "background": "#F3F0FF", "border": "#C4B5FD", "stroke": "#C4B5FD",
        "ring": "#7C3AED", "fire": "#7C3AED", "currStreakNum": "#4C1D95",
        "sideNums": "#5B21B6", "currStreakLabel": "#7C3AED", "sideLabels": "#5B21B6",
        "dates": "#6D28D9", "excludeDaysLabel": "#6D28D9",
    },
    "coral": {
        "background": "#FFF1F2", "border": "#FDA4AF", "stroke": "#FDA4AF",
        "ring": "#E11D48", "fire": "#E11D48", "currStreakNum": "#881337",
        "sideNums": "#9F1239", "currStreakLabel": "#E11D48", "sideLabels": "#9F1239",
        "dates": "#BE123C", "excludeDaysLabel": "#BE123C",
    },
    "mono": {
        "background": "#111111", "border": "#404040", "stroke": "#404040",
        "ring": "#FFFFFF", "fire": "#FFFFFF", "currStreakNum": "#FFFFFF",
        "sideNums": "#FFFFFF", "currStreakLabel": "#FFFFFF", "sideLabels": "#FFFFFF",
        "dates": "#A3A3A3", "excludeDaysLabel": "#A3A3A3",
    },
    "slate": {
        "background": "#0F172A", "border": "#334155", "stroke": "#334155",
        "ring": "#94A3B8", "fire": "#E2E8F0", "currStreakNum": "#F8FAFC",
        "sideNums": "#E2E8F0", "currStreakLabel": "#94A3B8", "sideLabels": "#E2E8F0",
        "dates": "#CBD5E1", "excludeDaysLabel": "#CBD5E1",
    },
    "sunset-gradient": {
        "background": "45,8338EC,FF006E,FB5607", "border": "#3A0CA3", "stroke": "#FFFFFF",
        "ring": "#FFBE0B", "fire": "#FFBE0B", "currStreakNum": "#FFFFFF",
        "sideNums": "#FFFFFF", "currStreakLabel": "#FFBE0B", "sideLabels": "#FFFFFF",
        "dates": "#FFE8D6", "excludeDaysLabel": "#FFE8D6",
    },
    "sunrise-gradient": {
        "background": "90,FFD166,F78C6B,EF476F", "border": "#B23A48", "stroke": "#FFFFFF",
        "ring": "#FFD166", "fire": "#FFD166", "currStreakNum": "#FFFFFF",
        "sideNums": "#FFFFFF", "currStreakLabel": "#FFD166", "sideLabels": "#FFFFFF",
        "dates": "#FFF3D6", "excludeDaysLabel": "#FFF3D6",
    },
    "ocean-gradient": {
        "background": "90,118AB2,06D6A0,8ECAE6", "border": "#073B4C", "stroke": "#FFFFFF",
        "ring": "#06D6A0", "fire": "#06D6A0", "currStreakNum": "#FFFFFF",
        "sideNums": "#FFFFFF", "currStreakLabel": "#06D6A0", "sideLabels": "#FFFFFF",
        "dates": "#E0FBFC", "excludeDaysLabel": "#E0FBFC",
    },
    "aurora": {
        "background": "135,0F2027,203A43,2C5364", "border": "#3A6073", "stroke": "#5BC0EB",
        "ring": "#5BC0EB", "fire": "#F1C40F", "currStreakNum": "#FFFFFF",
        "sideNums": "#EAF6FF", "currStreakLabel": "#5BC0EB", "sideLabels": "#EAF6FF",
        "dates": "#9AD1EA", "excludeDaysLabel": "#9AD1EA",
    },
}

# Standard CSS named colors (CSS Color Module keyword list).
CSS_COLORS = """aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond blue
blueviolet brown burlywood cadetblue chartreuse chocolate coral cornflowerblue cornsilk cyan
darkblue darkcyan darkgoldenrod darkgray darkgreen darkgrey darkkhaki darkmagenta darkolivegreen
darkorange darkorchid darkred darksalmon darkseagreen darkslateblue darkslategray darkslategrey
darkturquoise darkviolet deeppink deepskyblue dimgray dimgrey dodgerblue firebrick floralwhite
forestgreen fuchsia gainsboro ghostwhite gold goldenrod gray green greenyellow grey honeydew
hotpink indianred indigo ivory khaki lavender lavenderblush lawngreen lemonchiffon lightblue
lightcoral lightcyan lightgoldenrodyellow lightgray lightgreen lightgrey lightpink lightsalmon
lightseagreen lightskyblue lightslategray lightslategrey lightsteelblue lightyellow lime limegreen
linen magenta maroon mediumaquamarine mediumblue mediumorchid mediumpurple mediumseagreen
mediumslateblue mediumspringgreen mediumturquoise mediumvioletred midnightblue mintcream mistyrose
moccasin navajowhite navy oldlace olive olivedrab orange orangered orchid palegoldenrod palegreen
paleturquoise palevioletred papayawhip peachpuff peru pink plum powderblue purple rebeccapurple red
rosybrown royalblue saddlebrown salmon sandybrown seagreen seashell sienna silver skyblue slateblue
slategray slategrey snow springgreen steelblue tan teal thistle tomato turquoise violet wheat white
whitesmoke yellow yellowgreen transparent""".split()


def main() -> int:
    for name, theme in THEMES.items():
        assert len(theme) == 11, f"theme {name} must define exactly 11 color keys"
    data = {
        "_meta": {
            "generatedBy": "scripts/gen_themes.py",
            "themeCount": len(THEMES),
        },
        "themes": THEMES,
        "cssColors": CSS_COLORS,
    }
    OUT.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    print(f"wrote {OUT}: {len(THEMES)} themes, {len(CSS_COLORS)} css colors")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
