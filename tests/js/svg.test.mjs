import { describe, it, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { renderCard, renderError, formatNumber, formatDate, splitLines, escapeXml } from "../../src/js/svg.js";
import { loadThemeData } from "../../src/js/handler.js";

const themeData = loadThemeData();
const FIXED_TODAY_YEAR = 2026;

const baseStats = {
  mode: "daily",
  totalContributions: 290,
  firstContribution: "2024-01-01",
  currentStreak: { start: "2026-11-24", end: "2026-12-09", length: 16 },
  longestStreak: { start: "2025-08-11", end: "2025-11-04", length: 86 },
  excludedDays: [],
};

describe("svg.js", () => {
  describe("escapeXml", () => {
    it("escapes special characters", () => {
      assert.equal(escapeXml("a & b < c > d"), "a &amp; b &lt; c &gt; d");
      assert.equal(escapeXml('hello "world"'), "hello &quot;world&quot;");
      assert.equal(escapeXml("it's"), "it&apos;s");
    });
  });

  describe("formatNumber", () => {
    it("formats long numbers with commas", () => {
      assert.equal(formatNumber(1234), "1,234");
      assert.equal(formatNumber(1234567), "1,234,567");
    });

    it("formats short numbers with K/M/B/T", () => {
      assert.equal(formatNumber(999, true), "999");
      assert.equal(formatNumber(1000, true), "1.0K");
      assert.equal(formatNumber(1250, true), "1.3K");
      assert.equal(formatNumber(999999, true), "1.0M");
      assert.equal(formatNumber(1500000, true), "1.5M");
      assert.equal(formatNumber(1234567890, true), "1.2B");
      assert.equal(formatNumber(1234567890123, true), "1.2T");
    });
  });

  describe("formatDate", () => {
    it("formats default dates", () => {
      assert.equal(formatDate("2026-12-09"), "Dec 9");
      assert.equal(formatDate("2025-12-09"), "Dec 9, 2025");
    });

    it("formats with PHP tokens", () => {
      assert.equal(formatDate("2026-12-09", "Y-m-d"), "2026-12-09");
      assert.equal(formatDate("2026-12-09", "M j, Y"), "Dec 9, 2026");
      assert.equal(formatDate("2026-12-09", "F j, Y"), "December 9, 2026");
      assert.equal(formatDate("2026-12-09", "l, F j"), "Wednesday, December 9");
      assert.equal(formatDate("2026-12-09", "D, M j"), "Wed, Dec 9");
    });

    it("omits current year with brackets", () => {
      assert.equal(formatDate("2026-12-09", "M j [Y]"), "Dec 9");
      assert.equal(formatDate("2025-12-09", "M j [Y]"), "Dec 9 2025");
    });

    it("handles non-current year brackets", () => {
      assert.equal(formatDate("2025-12-09", "[Y]-M"), "2025-Dec");
      assert.equal(formatDate("2026-12-09", "[Y]-M"), "Dec");
    });
  });

  describe("splitLines", () => {
    it("returns single line unchanged", () => {
      assert.equal(splitLines("hello", 20, 0), "hello");
    });

    it("wraps long text", () => {
      const result = splitLines("a b c", 3, 0);
      assert.ok(result.includes("tspan"));
    });
  });

  describe("renderCard", () => {
    it("produces well-formed SVG", () => {
      const svg = renderCard(baseStats, {}, themeData, FIXED_TODAY_YEAR);
      assert.ok(svg.startsWith("<svg"));
      assert.ok(svg.includes('xmlns="http://www.w3.org/2000/svg"') || svg.includes("xmlns='http://www.w3.org/2000/svg'"));
      assert.ok(svg.includes("role='img'"));
      assert.ok(svg.includes("viewBox"));
    });

    it("includes title", () => {
      const svg = renderCard(baseStats, {}, themeData, FIXED_TODAY_YEAR);
      assert.ok(svg.includes("<title>GitHub Streak</title>"));
    });

    it("shows three sections by default", () => {
      const svg = renderCard(baseStats, {}, themeData, FIXED_TODAY_YEAR);
      assert.ok(svg.includes("Total Contributions"));
      assert.ok(svg.includes("Current Streak"));
      assert.ok(svg.includes("Longest Streak"));
    });

    it("hides total contributions", () => {
      const svg = renderCard(baseStats, { hide_total_contributions: "true" }, themeData, FIXED_TODAY_YEAR);
      assert.ok(!svg.includes("Total Contributions"));
      assert.ok(svg.includes("Current Streak"));
      assert.ok(svg.includes("Longest Streak"));
    });

    it("hides current streak", () => {
      const svg = renderCard(baseStats, { hide_current_streak: "true" }, themeData, FIXED_TODAY_YEAR);
      assert.ok(svg.includes("Total Contributions"));
      assert.ok(!svg.includes("Current Streak"));
      assert.ok(svg.includes("Longest Streak"));
    });

    it("hides longest streak", () => {
      const svg = renderCard(baseStats, { hide_longest_streak: "true" }, themeData, FIXED_TODAY_YEAR);
      assert.ok(svg.includes("Total Contributions"));
      assert.ok(svg.includes("Current Streak"));
      assert.ok(!svg.includes("Longest Streak"));
    });

    it("throws when all sections hidden", () => {
      const params = {
        hide_total_contributions: "true",
        hide_current_streak: "true",
        hide_longest_streak: "true",
      };
      assert.throws(() => renderCard(baseStats, params, themeData, FIXED_TODAY_YEAR), /Nothing to display/);
    });

    it("shows week streak labels in weekly mode", () => {
      const weeklyStats = { ...baseStats, mode: "weekly" };
      const svg = renderCard(weeklyStats, {}, themeData, FIXED_TODAY_YEAR);
      assert.ok(svg.includes("Week Streak"));
      assert.ok(svg.includes("Longest Week Streak"));
    });

    it("applies date format", () => {
      const svg = renderCard(baseStats, { date_format: "M j, Y" }, themeData, FIXED_TODAY_YEAR);
      assert.ok(svg.includes("Dec 9, 2026"));
    });

    it("shows excluded days note", () => {
      const stats = { ...baseStats, excludedDays: ["Sat", "Sun"] };
      const svg = renderCard(stats, {}, themeData, FIXED_TODAY_YEAR);
      assert.ok(svg.includes("Excluding Sat, Sun"));
    });

    it("clamps card_width to 3000", () => {
      const svg = renderCard(baseStats, { card_width: "5000" }, themeData, FIXED_TODAY_YEAR);
      const viewBoxMatch = svg.match(/viewBox='[^']+'/);
      assert.ok(viewBoxMatch);
      const width = parseInt(viewBoxMatch[0].split(" ")[2]);
      assert.ok(width <= 3000);
    });

    it("clamps card_height to 2000 and minimum 170", () => {
      const svg = renderCard(baseStats, { card_height: "5000" }, themeData, FIXED_TODAY_YEAR);
      const viewBoxMatch = svg.match(/viewBox='[^']+'/);
      assert.ok(viewBoxMatch);
      const height = parseInt(viewBoxMatch[0].split(" ")[3]);
      assert.ok(height <= 2000);
      assert.ok(height >= 170);
    });

    it("clamps border_radius to 248", () => {
      const svg = renderCard(baseStats, { border_radius: "500" }, themeData, FIXED_TODAY_YEAR);
      const rxMatch = svg.match(/rx='([^']+)'/);
      assert.ok(rxMatch);
      const rx = parseFloat(rxMatch[1]);
      assert.ok(rx <= 248);
    });
  });

  describe("renderError", () => {
    it("produces well-formed SVG", () => {
      const svg = renderError("Test error", {}, themeData);
      assert.ok(svg.startsWith("<svg"));
      assert.ok(svg.includes("role='img'"));
      assert.ok(svg.includes("<title>Test error</title>"));
    });
  });
});