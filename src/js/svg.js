// SVG card rendering (original implementation).
// Produces identical output to src/python/commit_streak/svg.py for the
// same inputs (verified by parity tests).

import { resolveTheme } from "./themes.js";

const FONT = '"Segoe UI", Ubuntu, sans-serif';
const MONTHS_SHORT = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const MONTHS_FULL = [
  "January", "February", "March", "April", "May", "June",
  "July", "August", "September", "October", "November", "December",
];
const DAYS_SHORT_MON0 = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const DAYS_FULL_MON0 = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

const FIRE_PATH =
  "M2,0.5 C4.5,4 7.5,7.5 7.5,12.5 C7.5,17.5 4,22 0,22 " +
  "C-4,22 -7.5,17.8 -7.5,13 C-7.5,10.5 -6,8.5 -4.5,10 C-4.8,7 -3,3.5 2,0.5 Z " +
  "M0,19.5 C-1.8,19.5 -3.2,17.2 -2.8,14.6 C-2.5,12.8 -1.2,11.8 0,10.8 " +
  "C1.2,12.2 2.7,13.4 2.8,15.4 C2.9,17.8 1.6,19.5 0,19.5 Z";
export function escapeXml(text) {
  return String(text)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&apos;");
}

export function fmtNum(value) {
  const f = Number(value);
  if (Math.abs(f - Math.round(f)) < 1e-9) return String(Math.round(f));
  return f.toFixed(2).replace(/0+$/, "").replace(/\.$/, "");
}

function isTrue(value) {
  return ["true", "1", "yes"].includes(String(value || "").toLowerCase());
}

export function formatNumber(num, short = false) {
  const n = Math.trunc(Number(num));
  if (!short) return n.toLocaleString("en-US");
  const units = ["", "K", "M", "B", "T"];
  let v = n;
  let idx = 0;
  while (v >= 1000 && idx < units.length - 1) {
    v /= 1000;
    idx += 1;
  }
  const rounded = Math.round(v * 10) / 10; // half-up for positives (matches Python Decimal)
  // Carry-over: rounding may push the value to exactly 1000 at the current
  // unit (e.g. 999999 -> 1000.0K), which belongs in the next unit (1.0M).
  if (rounded >= 1000 && idx < units.length - 1) {
    const carried = rounded / 1000;
    idx += 1;
    const roundedAgain = Math.round(carried * 10) / 10;
    return roundedAgain.toFixed(1) + units[idx];
  }
  // Always show one decimal once a unit is applied; plain integer otherwise.
  if (idx === 0) return String(Math.trunc(rounded));
  return rounded.toFixed(1) + units[idx];
}

function parseYmd(dateStr) {
  const [y, m, d] = String(dateStr).split("-").map(Number);
  return { y, m, d, date: new Date(Date.UTC(y, m - 1, d)) };
}

function phpDateTokens({ y, m, d, date }, fmt) {
  const mon0 = (date.getUTCDay() + 6) % 7;
  const pad = (v, w) => String(v).padStart(w, "0");
  let out = "";
  for (let i = 0; i < fmt.length; i++) {
    const ch = fmt[i];
    if (ch === "\\" && i + 1 < fmt.length) {
      out += fmt[i + 1];
      i += 1;
      continue;
    }
    switch (ch) {
      case "d": out += pad(d, 2); break;
      case "j": out += String(d); break;
      case "D": out += DAYS_SHORT_MON0[mon0]; break;
      case "l": out += DAYS_FULL_MON0[mon0]; break;
      case "M": out += MONTHS_SHORT[m - 1]; break;
      case "F": out += MONTHS_FULL[m - 1]; break;
      case "m": out += pad(m, 2); break;
      case "n": out += String(m); break;
      case "Y": out += pad(y, 4); break;
      case "y": out += pad(y % 100, 2); break;
      default: out += ch;
    }
  }
  return out;
}

export function formatDate(dateStr, fmt = null, currentYear = null) {
  if (!dateStr) return "";
  const parsed = parseYmd(dateStr);
  const cy = currentYear ?? new Date().getFullYear();
  if (fmt) {
    let pattern = String(fmt);
    if (parsed.y === cy) {
      // Drop bracketed optional tokens (e.g. [Y]) plus any single adjacent
      // separator so no dangling punctuation remains: "M j [Y]" -> "M j",
      // "[Y]-M" -> "M".
      pattern = pattern.replace(/^\[.*?\][-:,\s]?/, "").replace(/[-:,\s]?\[.*?\]\s*$/, "");
    } else {
      pattern = pattern.replace(/[\[\]]/g, "");
    }
    return phpDateTokens(parsed, pattern);
  }
  if (parsed.y === cy) return `${MONTHS_SHORT[parsed.m - 1]} ${parsed.d}`;
  return `${MONTHS_SHORT[parsed.m - 1]} ${parsed.d}, ${parsed.y}`;
}

function wordWrap(text, width) {
  if (width <= 0) return text;
  const lines = [];
  for (const paragraph of text.split("\n")) {
    let line = "";
    for (let word of paragraph.split(" ")) {
      while (word.length > width) {
        if (line) { lines.push(line); line = ""; }
        lines.push(word.slice(0, width));
        word = word.slice(width);
      }
      if (!line) line = word;
      else if (line.length + 1 + word.length <= width) line = line + " " + word;
      else { lines.push(line); line = word; }
    }
    lines.push(line);
  }
  return lines.join("\n");
}

export function splitLines(text, maxChars, line1Offset) {
  let s = String(text);
  if (maxChars > 0 && s.length > maxChars && !s.includes("\n")) {
    if (s.includes(" - ")) s = s.split(" - ").join("\n- ");
    else s = wordWrap(s, maxChars);
  }
  if (!s.includes("\n")) return escapeXml(s);
  const lines = s.split("\n");
  const first = lines[0];
  const rest = lines.slice(1).join(" ");
  return (
    `<tspan x='0' dy='${fmtNum(line1Offset)}'>${escapeXml(first)}</tspan>` +
    `<tspan x='0' dy='16'>${escapeXml(rest)}</tspan>`
  );
}

function parseTruncInt(raw, fallback) {
  if (raw === undefined || raw === null || raw === "") return fallback;
  const n = parseInt(parseFloat(raw), 10);
  return Number.isNaN(n) ? fallback : n;
}

function cardWidth(params, numColumns) {
  const w = Math.max(100 * numColumns, parseTruncInt(params.card_width, 495));
  return Math.min(w, 3000);
}

function cardHeight(params) {
  const h = Math.max(170, parseTruncInt(params.card_height, 195));
  return Math.min(h, 2000);
}

function borderRadius(params) {
  const raw = params.border_radius;
  let r = raw === undefined || raw === null || raw === "" ? 4.5 : parseFloat(raw);
  if (Number.isNaN(r)) r = 4.5;
  return Math.max(0, Math.min(248, r));
}

function gradientDef(theme) {
  const grad = theme.gradient;
  if (!grad) return "";
  const stops = grad.stops;
  let out = `<linearGradient id='gradient' gradientTransform='rotate(${grad.angle})' gradientUnits='userSpaceOnUse'>`;
  const count = stops.length;
  stops.forEach((color, i) => {
    const offset = count > 1 ? (i * 100) / (count - 1) : 0;
    out += `<stop offset='${fmtNum(offset)}%' stop-color='${color}' />`;
  });
  out += "</linearGradient>";
  return out;
}

function textEl(y, fill, size, weight, content, style = "") {
  const styleAttr = style ? ` style='${style}'` : "";
  return (
    `<text x='0' y='${fmtNum(y)}' stroke-width='0' text-anchor='middle' fill='${fill}' stroke='none' ` +
    `font-family='${FONT}' font-weight='${weight}' font-size='${fmtNum(size)}px' ` +
    `font-style='normal'${styleAttr}>${content}</text>`
  );
}

export function renderCard(stats, params = {}, themeData, currentYear = null) {
  const theme = resolveTheme(params, themeData);
  const anim = !isTrue(params.disable_animations);
  const short = isTrue(params.short_numbers);
  const dateFmt = params.date_format || null;

  const showTotal = !isTrue(params.hide_total_contributions);
  const showCurrent = !isTrue(params.hide_current_streak);
  const showLongest = !isTrue(params.hide_longest_streak);
  const numColumns = [showTotal, showCurrent, showLongest].filter(Boolean).length;
  if (numColumns === 0) throw new Error("Nothing to display: all sections are hidden.");

  const cardW = cardWidth(params, numColumns);
  const cardH = cardHeight(params);
  const radius = borderRadius(params);
  const hOff = (cardH - 195) / 2;
  const colW = cardW / numColumns;
  const offsets = Array.from({ length: numColumns }, (_, i) => colW / 2 + colW * i);
  let vi = 0;
  let totalOff = null, currentOff = null, longestOff = null;
  if (showTotal) totalOff = offsets[vi++];
  if (showCurrent) currentOff = offsets[vi++];
  if (showLongest) longestOff = offsets[vi++];

  const weekly = stats.mode === "weekly";
  const labels = {
    total: "Total Contributions",
    current: weekly ? "Week Streak" : "Current Streak",
    longest: weekly ? "Longest Week Streak" : "Longest Streak",
  };
  const maxLabel = numColumns ? Math.trunc(colW / 7.5) : 0;
  const maxDate = numColumns ? Math.trunc(colW / 6) : 0;

  const totalNum = formatNumber(stats.totalContributions, short);
  const firstStr = formatDate(stats.firstContribution || "", dateFmt, currentYear);
  const totalRangeRaw = firstStr ? `${firstStr} - Present` : "Present";
  const rangeOf = (part) => {
    const s = formatDate(part.start, dateFmt, currentYear);
    const e = formatDate(part.end, dateFmt, currentYear);
    return s === e ? s : `${s} - ${e}`;
  };
  const curRangeRaw = rangeOf(stats.currentStreak);
  const longRangeRaw = rangeOf(stats.longestStreak);

  const fade = (delay) => (anim ? `opacity: 0; animation: fadein 0.5s linear forwards ${fmtNum(delay)}s` : "");
  const currStyle = anim ? "animation: currstreak 0.6s linear forwards" : "";
  const styleBlock = anim
    ? "<style>@keyframes currstreak { 0% { font-size: 3px; opacity: 0.2; } " +
      "80% { font-size: 34px; opacity: 1; } 100% { font-size: 28px; opacity: 1; } }" +
      "@keyframes fadein { 0% { opacity: 0; } 100% { opacity: 1; } }</style>"
    : "";

  const bars = [];
  for (let i = 0; i < numColumns - 1; i++) {
    const x = colW * (i + 1);
    bars.push(
      `<line x1='${fmtNum(x)}' y1='${fmtNum(28 + hOff / 2)}' x2='${fmtNum(x)}' y2='${fmtNum(170 + hOff)}' ` +
      `vector-effect='non-scaling-stroke' stroke-width='1' stroke='${theme.stroke}' ` +
      `stroke-linejoin='miter' stroke-linecap='square' stroke-miterlimit='3'/>`
    );
  }

  const sideGroup = (off, num, label, rangeRaw, delayNum) =>
    `<g style='isolation: isolate'>` +
    `<g transform='translate(${fmtNum(off)}, ${fmtNum(48 + hOff)})'>${textEl(32, theme.sideNums, 28, 700, escapeXml(num), fade(delayNum))}</g>` +
    `<g transform='translate(${fmtNum(off)}, ${fmtNum(84 + hOff)})'>${textEl(32, theme.sideLabels, 14, 400, splitLines(label, maxLabel, -9), fade(delayNum + 0.1))}</g>` +
    `<g transform='translate(${fmtNum(off)}, ${fmtNum(114 + hOff)})'>${textEl(32, theme.dates, 12, 400, splitLines(rangeRaw, maxDate, 0), fade(delayNum + 0.2))}</g>` +
    `</g>`;

  const parts = [];
  parts.push(
    `<svg xmlns='http://www.w3.org/2000/svg' xmlns:xlink='http://www.w3.org/1999/xlink' ` +
    `style='isolation: isolate' viewBox='0 0 ${fmtNum(cardW)} ${fmtNum(cardH)}' ` +
    `width='${fmtNum(cardW)}px' height='${fmtNum(cardH)}px' direction='ltr' role='img'>`
  );
  parts.push("<title>GitHub Streak</title>");
  if (styleBlock) parts.push(styleBlock);
  parts.push(
    "<defs>" +
    `<clipPath id='outer_rectangle'><rect width='${fmtNum(cardW)}' height='${fmtNum(cardH)}' rx='${fmtNum(radius)}'/></clipPath>` +
    `<mask id='mask_out_ring_behind_fire'><rect width='${fmtNum(cardW)}' height='${fmtNum(cardH)}' fill='white'/>` +
    `<ellipse id='mask-ellipse' cx='${fmtNum(currentOff || 0)}' cy='${fmtNum(32 + hOff)}' rx='13' ry='18' fill='black'/></mask>` +
    `${gradientDef(theme)}</defs>`
  );
  parts.push("<g clip-path='url(#outer_rectangle)'>");
  parts.push(
    `<g style='isolation: isolate'><rect stroke='${theme.border}' fill='${theme.background}' ` +
    `rx='${fmtNum(radius)}' x='0.5' y='0.5' width='${fmtNum(cardW - 1)}' height='${fmtNum(cardH - 1)}'/></g>`
  );
  if (bars.length) parts.push(`<g style='isolation: isolate'>${bars.join("")}</g>`);

  if (showTotal) parts.push(sideGroup(totalOff, totalNum, labels.total, totalRangeRaw, 0.6));

  if (showCurrent) {
    const ringStyle = fade(0.4);
    const fireStyle = fade(0.6);
    parts.push(
      "<g style='isolation: isolate'>" +
      `<g transform='translate(${fmtNum(currentOff)}, ${fmtNum(108 + hOff)})'>${textEl(32, theme.currStreakLabel, 14, 700, splitLines(labels.current, maxLabel, -9), fade(0.9))}</g>` +
      `<g transform='translate(${fmtNum(currentOff)}, ${fmtNum(145 + hOff)})'>${textEl(21, theme.dates, 12, 400, splitLines(curRangeRaw, maxDate, 0), fade(0.9))}</g>` +
      `<g mask='url(#mask_out_ring_behind_fire)'><circle cx='${fmtNum(currentOff)}' cy='${fmtNum(71 + hOff)}' r='40' fill='none' stroke='${theme.ring}' stroke-width='5'${ringStyle ? ` style='${ringStyle}'` : ""}></circle></g>` +
      `<g transform='translate(${fmtNum(currentOff)}, ${fmtNum(19.5 + hOff)})' stroke-opacity='0'${fireStyle ? ` style='${fireStyle}'` : ""}>` +
      `<path d='M -12 -0.5 L 15 -0.5 L 15 23.5 L -12 23.5 L -12 -0.5 Z' fill='none'/>` +
      `<path d='${FIRE_PATH}' fill='${theme.fire}' stroke-opacity='0'/></g>` +
      `<g transform='translate(${fmtNum(currentOff)}, ${fmtNum(48 + hOff)})'>${textEl(32, theme.currStreakNum, 28, 700, escapeXml(formatNumber(stats.currentStreak.length, short)), currStyle)}</g>` +
      "</g>"
    );
  }

  if (showLongest) {
    parts.push(sideGroup(longestOff, formatNumber(stats.longestStreak.length, short), labels.longest, longRangeRaw, 1.2));
  }

  const excluded = stats.excludedDays || [];
  if (excluded.length) {
    const note = "* Excluding " + excluded.join(", ");
    const noteText = textEl(0, theme.excludeDaysLabel, 10, 400, escapeXml(note), fade(0.9)).replace("text-anchor='middle'", "text-anchor='start'");
    parts.push(`<g style='isolation: isolate'><g transform='translate(5,${fmtNum(cardH - 8)})'>${noteText}</g></g>`);
  }

  parts.push("</g></svg>");
  return parts.join("");
}

export function renderError(message, params = {}, themeData) {
  const theme = resolveTheme(params, themeData);
  const cardW = cardWidth(params, 3);
  const cardH = cardHeight(params);
  const radius = borderRadius(params);
  const hOff = (cardH - 195) / 2;
  const center = cardW / 2;
  const labelY = cardH / 2 + 10.5;
  const msg = escapeXml(message);
  const parts = [];
  parts.push(
    `<svg xmlns='http://www.w3.org/2000/svg' xmlns:xlink='http://www.w3.org/1999/xlink' ` +
    `style='isolation: isolate' viewBox='0 0 ${fmtNum(cardW)} ${fmtNum(cardH)}' ` +
    `width='${fmtNum(cardW)}px' height='${fmtNum(cardH)}px' role='img'>`
  );
  parts.push(`<title>${msg}</title>`);
  parts.push(
    "<defs>" +
    `<clipPath id='outer_rectangle'><rect width='${fmtNum(cardW)}' height='${fmtNum(cardH)}' rx='${fmtNum(radius)}'/></clipPath>` +
    `${gradientDef(theme)}</defs>`
  );
  parts.push("<g clip-path='url(#outer_rectangle)'>");
  parts.push(
    `<g style='isolation: isolate'><rect stroke='${theme.border}' fill='${theme.background}' ` +
    `rx='${fmtNum(radius)}' x='0.5' y='0.5' width='${fmtNum(cardW - 1)}' height='${fmtNum(cardH - 1)}'/></g>`
  );
  parts.push(
    "<g style='isolation: isolate'>" +
    `<g transform='translate(${fmtNum(center)}, ${fmtNum(hOff)})'>` +
    `<circle cx='0' cy='80' r='42' fill='none' stroke='${theme.fire}' stroke-width='5'/>` +
    `<circle cx='-15' cy='70' r='5' fill='${theme.fire}'/>` +
    `<circle cx='15' cy='70' r='5' fill='${theme.fire}'/>` +
    `<path d='M-17,100 Q0,88 17,100' fill='none' stroke='${theme.fire}' stroke-width='5' stroke-linecap='round'/>` +
    "</g>" +
    `<g transform='translate(${fmtNum(center)}, ${fmtNum(labelY)})'>${textEl(50, theme.sideLabels, 14, 400, msg)}</g>` +
    "</g>"
  );
  parts.push("</g></svg>");
  return parts.join("");
}
