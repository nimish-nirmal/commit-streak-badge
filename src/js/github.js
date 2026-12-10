// GitHub GraphQL contribution-calendar fetching (Node/browser fetch).

export const GRAPHQL_URL = "https://api.github.com/graphql";

const QUERY = `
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
`.trim();

export class StreakError extends Error {
  constructor(message, code, publicMessage) {
    super(message);
    this.code = code;
    this.publicMessage = publicMessage;
  }
}

export class UserNotFoundError extends StreakError {
  constructor(message = "user not found") {
    super(message, 404, "Could not find a user with that name.");
  }
}

export class RateLimitedError extends StreakError {
  constructor(message = "rate limited") {
    super(message, 429, "GitHub API rate limit exceeded. Try again later.");
  }
}

export class ConfigError extends StreakError {
  constructor(message = "no token configured") {
    super(message, 500, "Server is not configured with a GitHub token.");
  }
}

export class GitHubApiError extends StreakError {
  constructor(message = "upstream error") {
    super(message, 502, "GitHub API error. Try again later.");
  }
}

function parseYearResponse(payload) {
  const errors = payload.errors || [];
  for (const err of errors) {
    if (err.type === "NOT_FOUND") throw new UserNotFoundError();
  }
  const data = payload.data && payload.data.user;
  if (!data) {
    if (errors.length) throw new GitHubApiError(JSON.stringify(errors));
    throw new UserNotFoundError();
  }
  const coll = data.contributionsCollection || {};
  const cal = coll.contributionCalendar || {};
  const days = [];
  for (const week of cal.weeks || []) {
    for (const day of week.contributionDays || []) {
      days.push([day.date, Number(day.contributionCount)]);
    }
  }
  return { createdAt: data.createdAt || "", firstContributionYear: coll.firstContributionYear ?? null, days };
}

export async function fetchYear(user, year, token, fetchFn = fetch) {
  const headers = {
    Accept: "application/vnd.github+json",
    "Content-Type": "application/json",
    "User-Agent": "commit-streak-badge",
  };
  if (token) headers.Authorization = `Bearer ${token}`;
  let resp;
  try {
    resp = await fetchFn(GRAPHQL_URL, {
      method: "POST",
      headers,
      body: JSON.stringify({
        query: QUERY,
        variables: { login: user, from: `${year}-01-01T00:00:00Z`, to: `${year}-12-31T23:59:59Z` },
      }),
    });
  } catch (e) {
    throw new GitHubApiError(String(e));
  }
  const text = await resp.text();
  if (resp.status === 403 || resp.status === 429) {
    if (resp.status === 429 || /rate limit/i.test(text)) throw new RateLimitedError(text.slice(0, 200));
    throw new GitHubApiError(text.slice(0, 200));
  }
  if (resp.status === 401) throw new ConfigError("GitHub token rejected (401).");
  if (resp.status !== 200) throw new GitHubApiError(`GitHub API HTTP ${resp.status}`);
  let payload;
  try {
    payload = JSON.parse(text);
  } catch (e) {
    throw new GitHubApiError("invalid GraphQL response");
  }
  return parseYearResponse(payload);
}

async function fetchYearRetry(user, year, token, fetchFn) {
  try {
    return await fetchYear(user, year, token, fetchFn);
  } catch (e) {
    if (e instanceof RateLimitedError) throw e;
    if (e instanceof GitHubApiError) return fetchYear(user, year, token, fetchFn); // retry once
    throw e;
  }
}

export async function fetchContributionDays(user, token, { startingYear = null, currentYear = null, fetchFn = fetch } = {}) {
  const year0 = currentYear ?? new Date().getUTCFullYear();
  const first = await fetchYearRetry(user, year0, token, fetchFn);
  let createdYear = year0;
  if (first.createdAt) {
    const y = Number(String(first.createdAt).slice(0, 4));
    if (Number.isInteger(y) && y > 0) createdYear = y;
  }
  const minYear = startingYear ? Math.max(2005, Math.trunc(Number(startingYear))) : createdYear;
  const years = [];
  for (let y = minYear; y < year0; y++) years.push(y);
  if (first.firstContributionYear !== null && Number(first.firstContributionYear) < minYear) {
    years.push(Number(first.firstContributionYear));
  }
  const uniqueYears = [...new Set(years)].sort((a, b) => a - b);
  let days = [...first.days];
  if (uniqueYears.length) {
    const results = await Promise.all(uniqueYears.map((y) => fetchYearRetry(user, y, token, fetchFn)));
    for (const r of results) days.push(...r.days);
  }
  days.sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0));
  return [days, createdYear];
}
