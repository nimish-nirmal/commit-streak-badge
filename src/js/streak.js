// Core streak calculations (pure functions, no I/O).
// Semantics mirror the Python implementation in
// src/python/commit_streak/streak.py:
// - days after `today` are ignored, except tomorrow with contributions;
// - a zero-contribution *today* does not break the current streak;
// - excluded weekdays extend (increment) an already-active streak.
// Excluded days do not apply to weekly mode.
// Dates are "YYYY-MM-DD" strings; internal math uses UTC day numbers.

export const WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const DATE_RE = /^(\d{4})-(\d{2})-(\d{2})$/;
const USERNAME_RE = /^(?!.*--)[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$/;
const DAY_MS = 86400000;

export function validateUsername(username) {
  return typeof username === "string" && USERNAME_RE.test(username);
}

export function normalizeDays(days) {
  const list = typeof days === "string" ? days.split(",") : days || [];
  const out = [];
  for (const day of list) {
    const norm = String(day).trim().toLowerCase();
    const cap = norm.charAt(0).toUpperCase() + norm.slice(1, 3);
    if (WEEKDAYS.includes(cap) && !out.includes(cap)) out.push(cap);
  }
  return out;
}

/** Parse "YYYY-MM-DD" -> UTC ms at midnight. Throws on malformed/impossible dates. */
export function parseDateMs(value) {
  const s = String(value);
  const m = DATE_RE.exec(s);
  if (!m) throw new Error(`Invalid date: ${value}`);
  const y = Number(m[1]);
  const mo = Number(m[2]);
  const d = Number(m[3]);
  const ms = Date.UTC(y, mo - 1, d);
  const check = new Date(ms);
  if (check.getUTCFullYear() !== y || check.getUTCMonth() !== mo - 1 || check.getUTCDate() !== d) {
    throw new Error(`Invalid date: ${value}`);
  }
  return ms;
}

export function msToLabel(ms) {
  return new Date(ms).toISOString().slice(0, 10);
}

function weekdayAbbr(ms) {
  return WEEKDAYS[new Date(ms).getUTCDay()]; // getUTCDay: Sun=0
}

export function previousSundayMs(ms) {
  return ms - new Date(ms).getUTCDay() * DAY_MS;
}

/** Current date label in an IANA timezone (empty = local). Throws RangeError for bad tz. */
export function todayInTimezone(tzName = "", now = new Date()) {
  if (!tzName) {
    const y = now.getFullYear();
    const m = String(now.getMonth() + 1).padStart(2, "0");
    const d = String(now.getDate()).padStart(2, "0");
    return `${y}-${m}-${d}`;
  }
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone: tzName,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).formatToParts(now);
  const get = (t) => parts.find((p) => p.type === t).value;
  return `${get("year")}-${get("month")}-${get("day")}`;
}

export function flattenContributions(days, todayLabel) {
  const todayMs = parseDateMs(todayLabel);
  const tomorrowMs = todayMs + DAY_MS;
  const entries = Array.isArray(days) ? days : Object.entries(days || {});
  const summed = new Map();
  for (const [rawDate, rawCount] of entries) {
    const ms = parseDateMs(rawDate);
    if (typeof rawCount === "boolean") throw new Error(`Invalid contribution count: ${rawCount}`);
    const count = Number(rawCount);
    if (!Number.isInteger(count) || count < 0) {
      throw new Error(`Invalid contribution count: ${rawCount}`);
    }
    if (ms <= todayMs || (ms === tomorrowMs && count > 0)) {
      summarizedSet(summed, ms, count);
    }
  }
  if (summed.size === 0) return [];
  const keys = [...summed.keys()].sort((a, b) => a - b);
  const out = [];
  for (let cur = keys[0]; cur <= keys[keys.length - 1]; cur += DAY_MS) {
    out.push([cur, summed.get(cur) || 0]);
  }
  return out;
}

function summarizedSet(map, ms, count) {
  map.set(ms, (map.get(ms) || 0) + count);
}

function streakPart(ms) {
  const label = msToLabel(ms);
  return { start: label, end: label, length: 0 };
}

export function computeStats(days, todayLabel, { mode = "daily", excludeDays = [] } = {}) {
  const exclude = normalizeDays(excludeDays);
  const flat = flattenContributions(days, todayLabel);
  if (flat.length === 0) throw new Error("No contributions found.");
  const total = flat.reduce((s, [, c]) => s + c, 0);
  const firstHit = flat.find(([, c]) => c > 0);
  const firstContrib = firstHit ? firstHit[0] : flat[0][0];

  if (mode === "weekly") return weeklyStats(flat, total, firstContrib, exclude);
  return dailyStats(flat, total, firstContrib, exclude);
}

function dailyStats(flat, total, firstContribMs, exclude) {
  const first = flat[0][0];
  const todayKey = flat[flat.length - 1][0];
  let longest = streakPart(first);
  let current = streakPart(first);
  for (const [ms, count] of flat) {
    if (count > 0 || (current.length > 0 && exclude.includes(weekdayAbbr(ms)))) {
      current.length += 1;
      current.end = msToLabel(ms);
      if (current.length === 1) current.start = msToLabel(ms);
      if (current.length > longest.length) longest = { ...current };
    } else if (ms !== todayKey) {
      current = { start: msToLabel(todayKey), end: msToLabel(todayKey), length: 0 };
    }
  }
  return {
    mode: "daily",
    totalContributions: total,
    firstContribution: msToLabel(firstContribMs),
    longestStreak: longest,
    currentStreak: current,
    excludedDays: [...exclude],
  };
}

function weeklyStats(flat, total, firstContribMs, exclude) {
  const firstWeek = previousSundayMs(flat[0][0]);
  const thisWeek = previousSundayMs(flat[flat.length - 1][0]);
  let longest = streakPart(firstWeek);
  let current = streakPart(firstWeek);
  const weeks = new Map();
  for (const [ms, count] of flat) {
    const w = previousSundayMs(ms);
    weeks.set(w, (weeks.get(w) || 0) + count);
  }
  for (const week of [...weeks.keys()].sort((a, b) => a - b)) {
    if (weeks.get(week) > 0) {
      current.length += 1;
      current.end = msToLabel(week);
      if (current.length === 1) current.start = msToLabel(week);
      if (current.length > longest.length) longest = { ...current };
    } else if (week !== thisWeek) {
      current = { start: msToLabel(thisWeek), end: msToLabel(thisWeek), length: 0 };
    }
  }
  return {
    mode: "weekly",
    totalContributions: total,
    firstContribution: msToLabel(firstContribMs),
    longestStreak: longest,
    currentStreak: current,
    excludedDays: [],
  };
}

/** Deterministic sample calendar ending today (demo/offline use).
 *  Plants an 86-day longest streak and a 16-day current streak. */
export function demoDays(todayLabel) {
  const todayMs = parseDateMs(todayLabel);
  const days = [];
  for (let i = 729; i >= 0; i--) {
    const ms = todayMs - i * DAY_MS;
    days.push([msToLabel(ms), (729 - i) % 37 === 0 ? 3 : 0]);
  }
  const longEndIdx = days.length - 401;
  for (let idx = longEndIdx - 85; idx <= longEndIdx; idx++) {
    if (idx >= 0 && idx < days.length) days[idx][1] = 2;
  }
  for (let idx = days.length - 16; idx < days.length; idx++) {
    days[idx][1] = 4;
  }
  return days;
}

export function demoStats(todayLabel, opts = {}) {
  return computeStats(demoDays(todayLabel), todayLabel, opts);
}
