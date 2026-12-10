// Transport-independent request handler (Node/Vercel).
// Mirrors src/python/commit_streak/handler.py:
// - type=svg (default): always HTTP 200; errors render an error card so
//   GitHub's README image proxy (Camo) shows a message, not a broken image.
// - type=json: proper status codes, {"error": msg, "code": n} on error.
// - type=png: not supported (error card / 501 JSON).

import { readFileSync } from "node:fs";
import {
  ConfigError,
  RateLimitedError,
  StreakError,
  UserNotFoundError,
  fetchContributionDays,
} from "./github.js";
import { computeStats, normalizeDays, todayInTimezone, validateUsername } from "./streak.js";
import { renderCard, renderError } from "./svg.js";

const SVG_TYPE = "image/svg+xml; charset=utf-8";
const JSON_TYPE = "application/json; charset=utf-8";

let _themeData = null;
export function loadThemeData() {
  if (!_themeData) {
    const url = new URL("../themes.json", import.meta.url);
    _themeData = JSON.parse(readFileSync(url, "utf-8"));
  }
  return _themeData;
}

function isTrue(value) {
  return ["true", "1", "yes"].includes(String(value || "").toLowerCase());
}

function parseStartingYear(params) {
  const raw = params.starting_year;
  if (raw === undefined || raw === null || raw === "") return null;
  const y = parseInt(parseFloat(raw), 10);
  if (Number.isNaN(y)) return null;
  return Math.max(2005, y);
}

function cacheSeconds(now) {
  const next = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate() + 1);
  return Math.max(60, Math.floor((next - now.getTime()) / 1000));
}

function makeHeaders(contentType, cacheMaxAge) {
  const h = {
    "Content-Type": contentType,
    "Access-Control-Allow-Origin": "*",
    "X-Content-Type-Options": "nosniff",
  };
  if (cacheMaxAge !== null && cacheMaxAge !== undefined) {
    h["Cache-Control"] = `public, max-age=${cacheMaxAge}, stale-while-revalidate=86400`;
  }
  return h;
}

export async function handleRequest(params = {}, opts = {}) {
  const themeData = opts.themeData || loadThemeData();
  const now = opts.now || new Date();
  const cacheSecs = cacheSeconds(now);
  const reqTypeRaw = String(params.type || "svg").toLowerCase();

  const error = (message, code) => {
    if (reqTypeRaw === "json") {
      return {
        status: code,
        headers: makeHeaders(JSON_TYPE, code >= 500 ? 300 : cacheSecs),
        body: JSON.stringify({ error: message, code }),
      };
    }
    return { status: 200, headers: makeHeaders(SVG_TYPE, 300), body: renderError(message, params, themeData) };
  };

  if (reqTypeRaw === "png") {
    return error("PNG output is not supported by this deployment. Use type=svg.", 501);
  }
  const reqType = reqTypeRaw === "json" ? "json" : "svg";

  const user = String(params.user || "").trim();
  if (!user) return error("Missing user parameter. Add ?user=<username>", 400);
  if (!validateUsername(user)) return error("Invalid username.", 400);

  let todayLabel;
  try {
    todayLabel = todayInTimezone(String(params.timezone || ""), now);
  } catch (e) {
    return error("Invalid timezone.", 400);
  }

  let mode = String(params.mode || "daily").toLowerCase();
  if (mode !== "weekly") mode = "daily";
  const exclude = normalizeDays(params.exclude_days || "");

  if (
    isTrue(params.hide_total_contributions) &&
    isTrue(params.hide_current_streak) &&
    isTrue(params.hide_longest_streak)
  ) {
    return error("Nothing to display: all sections are hidden.", 400);
  }

  let days;
  try {
    if (opts.fixtureDays !== undefined && opts.fixtureDays !== null) {
      days = opts.fixtureDays;
    } else {
      const token =
        opts.token ??
        (process.env.GITHUB_TOKEN || process.env.TOKEN || process.env.STREAK_TOKEN || "");
      if (!token) throw new ConfigError("no token configured");
      const fetchDays = opts.fetchDays || ((u, t, o) => fetchContributionDays(u, t, o));
      const result = await fetchDays(user, token, { startingYear: parseStartingYear(params) });
      days = Array.isArray(result[0]) ? result[0] : result;
    }
  } catch (e) {
    if (e instanceof UserNotFoundError) return error(e.publicMessage, 404);
    if (e instanceof RateLimitedError) return error(e.publicMessage, 429);
    if (e instanceof ConfigError) return error(e.publicMessage, 500);
    if (e instanceof StreakError) return error(e.publicMessage, e.code);
    return error("GitHub API error. Try again later.", 502);
  }

  let stats;
  try {
    stats = computeStats(days, todayLabel, { mode, excludeDays: exclude });
  } catch (e) {
    return error(e.message || "No contributions found.", 400);
  }

  if (reqType === "json") {
    return { status: 200, headers: makeHeaders(JSON_TYPE, cacheSecs), body: JSON.stringify(stats) };
  }
  try {
    const body = renderCard(stats, params, themeData, Number(todayLabel.slice(0, 4)));
    return { status: 200, headers: makeHeaders(SVG_TYPE, cacheSecs), body };
  } catch (e) {
    return error(e.message, 400);
  }
}
