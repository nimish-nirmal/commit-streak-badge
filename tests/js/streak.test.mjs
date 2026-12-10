import { describe, it, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { computeStats, demoStats, demoDays, flattenContributions, normalizeDays, parseDateMs, validateUsername, todayInTimezone } from "../../src/js/streak.js";

const FIXED_TODAY = "2026-12-09";

describe("streak.js", () => {
  describe("validateUsername", () => {
    it("validates correct usernames", () => {
      assert.equal(validateUsername("octocat"), true);
      assert.equal(validateUsername("a"), true);
      assert.equal(validateUsername("a-b"), true);
      assert.equal(validateUsername("a".repeat(39)), true);
    });

    it("rejects invalid usernames", () => {
      assert.equal(validateUsername(""), false);
      assert.equal(validateUsername("-abc"), false);
      assert.equal(validateUsername("abc-"), false);
      assert.equal(validateUsername("ab--cd"), false);
      assert.equal(validateUsername("a".repeat(40)), false);
      assert.equal(validateUsername(123), false);
    });
  });

  describe("normalizeDays", () => {
    it("normalizes weekday names", () => {
      assert.deepEqual(normalizeDays(["sunday", " mon", "TUE"]), ["Sun", "Mon", "Tue"]);
      assert.deepEqual(normalizeDays("sunday,mon,tue"), ["Sun", "Mon", "Tue"]);
      assert.deepEqual(normalizeDays(["invalid", "sunday"]), ["Sun"]);
      assert.deepEqual(normalizeDays(["sun", "sun"]), ["Sun"]);
    });
  });

  describe("parseDateMs", () => {
    it("parses valid dates", () => {
      assert.equal(parseDateMs("2026-12-09"), Date.UTC(2026, 11, 9));
    });

    it("throws on invalid dates", () => {
      assert.throws(() => parseDateMs("invalid"), /Invalid date/);
      assert.throws(() => parseDateMs("2026/12/09"), /Invalid date/);
      assert.throws(() => parseDateMs("2026-13-01"), /Invalid date/);
      assert.throws(() => parseDateMs("2026-02-30"), /Invalid date/);
    });
  });

  describe("flattenContributions", () => {
    it("flattens basic contributions", () => {
      const days = [["2026-12-07", 1], ["2026-12-08", 2], ["2026-12-09", 3]];
      const flat = flattenContributions(days, FIXED_TODAY);
      assert.equal(flat.length, 3);
      assert.equal(flat[0][0], Date.UTC(2026, 11, 7));
      assert.equal(flat[0][1], 1);
      assert.equal(flat[2][1], 3);
    });

    it("sums duplicate dates", () => {
      const days = [["2026-12-07", 1], ["2026-12-07", 2], ["2026-12-08", 3]];
      const flat = flattenContributions(days, FIXED_TODAY);
      assert.equal(flat[0][1], 3);
    });

    it("drops future dates", () => {
      const days = [["2026-12-09", 1], ["2026-12-10", 5], ["2026-12-11", 10]];
      const flat = flattenContributions(days, FIXED_TODAY);
      // 12-10 (tomorrow, count > 0) is kept; 12-11 (future) is dropped.
      assert.equal(flat.length, 2);
      assert.equal(flat[0][1], 1);
      assert.equal(flat[1][1], 5);
    });

    it("keeps tomorrow with count > 0", () => {
      const days = [["2026-12-09", 1], ["2026-12-10", 5]];
      const flat = flattenContributions(days, FIXED_TODAY);
      assert.equal(flat.length, 2);
      assert.equal(flat[1][1], 5);
    });

    it("drops tomorrow with zero count", () => {
      const days = [["2026-12-09", 1], ["2026-12-10", 0]];
      const flat = flattenContributions(days, FIXED_TODAY);
      assert.equal(flat.length, 1);
    });

    it("throws on malformed date", () => {
      assert.throws(() => flattenContributions([["invalid", 1]], FIXED_TODAY), /Invalid date/);
    });

    it("throws on negative count", () => {
      assert.throws(() => flattenContributions([["2026-12-07", -1]], FIXED_TODAY), /Invalid contribution count/);
    });

    it("throws on boolean count", () => {
      assert.throws(() => flattenContributions([["2026-12-07", true]], FIXED_TODAY), /Invalid contribution count/);
    });

    it("accepts integer floats", () => {
      const flat = flattenContributions([["2026-12-07", 2.0]], FIXED_TODAY);
      assert.equal(flat[0][1], 2);
    });

    it("throws on non-integer floats", () => {
      assert.throws(() => flattenContributions([["2026-12-07", 2.5]], FIXED_TODAY), /Invalid contribution count/);
    });

    it("fills gaps with zeros", () => {
      const days = [["2026-12-07", 1], ["2026-12-09", 2]];
      const flat = flattenContributions(days, FIXED_TODAY);
      assert.equal(flat.length, 3);
      assert.equal(flat[1][1], 0);
    });
  });

  describe("computeStats daily mode", () => {
    it("computes basic stats", () => {
      const days = [
        ["2026-12-01", 1], ["2026-12-02", 1], ["2026-12-03", 0],
        ["2026-12-04", 1], ["2026-12-05", 1], ["2026-12-06", 1],
        ["2026-12-07", 1], ["2026-12-08", 1], ["2026-12-09", 1],
      ];
      const stats = computeStats(days, FIXED_TODAY, { mode: "daily" });
      assert.equal(stats.mode, "daily");
      assert.equal(stats.totalContributions, 8);
      assert.equal(stats.currentStreak.length, 6);
      assert.equal(stats.longestStreak.length, 6);
      assert.deepEqual(stats.excludedDays, []);
    });

    it("extends streak on excluded days", () => {
      const days = [
        ["2026-12-01", 1], ["2026-12-02", 0], ["2026-12-03", 1],
        ["2026-12-04", 0], ["2026-12-05", 1], ["2026-12-06", 0],
        ["2026-12-07", 1], ["2026-12-08", 0], ["2026-12-09", 1],
      ];
      const stats = computeStats(days, FIXED_TODAY, { mode: "daily", excludeDays: ["Tue", "Thu", "Sat"] });
      assert.equal(stats.currentStreak.length, 3);
      assert.equal(stats.longestStreak.length, 3);
      assert.deepEqual(stats.excludedDays, ["Tue", "Thu", "Sat"]);
    });
  });

  describe("computeStats weekly mode", () => {
    it("computes weekly stats", () => {
      const days = [["2026-11-20", 1], ["2026-11-27", 1], ["2026-12-04", 1], ["2026-12-09", 1]];
      const stats = computeStats(days, FIXED_TODAY, { mode: "weekly" });
      assert.equal(stats.mode, "weekly");
      assert.deepEqual(stats.excludedDays, []);
    });

    it("ignores excluded days in weekly mode", () => {
      const days = [["2026-11-20", 1], ["2026-11-27", 1]];
      const stats = computeStats(days, FIXED_TODAY, { mode: "weekly", excludeDays: ["Sun"] });
      assert.deepEqual(stats.excludedDays, []);
    });
  });

  describe("computeStats edge cases", () => {
    it("throws on empty contributions", () => {
      assert.throws(() => computeStats([], FIXED_TODAY), /No contributions found/);
    });

    it("does not throw on all zero contributions", () => {
      const days = [["2026-12-01", 0], ["2026-12-02", 0]];
      const stats = computeStats(days, FIXED_TODAY);
      assert.equal(stats.currentStreak.length, 0);
      assert.equal(stats.longestStreak.length, 0);
    });
  });

  describe("demoStats", () => {
    it("matches known values for 2026-12-09 daily", () => {
      const stats = demoStats(FIXED_TODAY, { mode: "daily" });
      assert.equal(stats.totalContributions, 290);
      assert.equal(stats.currentStreak.length, 16);
      assert.equal(stats.currentStreak.start, "2026-11-24");
      assert.equal(stats.currentStreak.end, "2026-12-09");
      assert.equal(stats.longestStreak.length, 86);
      assert.equal(stats.longestStreak.start, "2025-08-11");
      assert.equal(stats.longestStreak.end, "2025-11-04");
    });

    it("works for weekly mode", () => {
      const stats = demoStats(FIXED_TODAY, { mode: "weekly" });
      assert.equal(stats.mode, "weekly");
    });
  });

  describe("demoDays", () => {
    it("returns array of [date, count]", () => {
      const days = demoDays(FIXED_TODAY);
      assert.ok(Array.isArray(days));
      assert.ok(days.length > 0);
      assert.ok(Array.isArray(days[0]));
      assert.equal(days[0].length, 2);
    });
  });

  describe("todayInTimezone", () => {
    it("returns today in local timezone when empty", () => {
      const now = new Date("2026-12-09T12:00:00Z");
      const result = todayInTimezone("", now);
      assert.ok(/^\d{4}-\d{2}-\d{2}$/.test(result));
    });

    it("returns today in specified timezone", () => {
      const now = new Date("2026-12-09T12:00:00Z");
      const result = todayInTimezone("America/Los_Angeles", now);
      assert.ok(/^\d{4}-\d{2}-\d{2}$/.test(result));
    });

    it("throws RangeError for invalid timezone", () => {
      assert.throws(() => todayInTimezone("Invalid/Timezone", new Date()), RangeError);
    });
  });
});