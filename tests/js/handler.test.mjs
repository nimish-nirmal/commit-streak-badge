import { describe, it, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { handleRequest } from "../../src/js/handler.js";
import { demoDays } from "../../src/js/streak.js";

const FIXED_TODAY = "2026-12-09";
const FIXED_NOW = new Date("2026-12-09T12:00:00Z");
const fixture = demoDays(FIXED_TODAY);

describe("handler.js", () => {
  const baseOpts = { fixtureDays: fixture, now: FIXED_NOW };

  it("rejects missing user", async () => {
    const result = await handleRequest({ type: "json" }, baseOpts);
    assert.equal(result.status, 400);
    assert.equal(result.headers["Content-Type"], "application/json; charset=utf-8");
    const body = JSON.parse(result.body);
    assert.equal(body.error, "Missing user parameter. Add ?user=<username>");
    assert.equal(body.code, 400);
  });

  it("rejects invalid username", async () => {
    const result = await handleRequest({ user: "invalid--user", type: "json" }, baseOpts);
    assert.equal(result.status, 400);
    const body = JSON.parse(result.body);
    assert.equal(body.error, "Invalid username.");
  });

  it("rejects invalid timezone", async () => {
    const result = await handleRequest({ user: "octocat", timezone: "Invalid/Timezone", type: "json" }, baseOpts);
    assert.equal(result.status, 400);
    const body = JSON.parse(result.body);
    assert.equal(body.error, "Invalid timezone.");
  });

  it("rejects hide all sections", async () => {
    const params = {
      user: "octocat",
      hide_total_contributions: "true",
      hide_current_streak: "true",
      hide_longest_streak: "true",
      type: "json",
    };
    const result = await handleRequest(params, baseOpts);
    assert.equal(result.status, 400);
    const body = JSON.parse(result.body);
    assert.equal(body.error, "Nothing to display: all sections are hidden.");
  });

  it("returns JSON success", async () => {
    const result = await handleRequest({ user: "octocat", type: "json" }, baseOpts);
    assert.equal(result.status, 200);
    assert.equal(result.headers["Content-Type"], "application/json; charset=utf-8");
    const body = JSON.parse(result.body);
    assert.equal(body.totalContributions, 290);
    assert.equal(body.currentStreak.length, 16);
    assert.equal(body.longestStreak.length, 86);
  });

  it("returns SVG success", async () => {
    const result = await handleRequest({ user: "octocat", type: "svg" }, baseOpts);
    assert.equal(result.status, 200);
    assert.equal(result.headers["Content-Type"], "image/svg+xml; charset=utf-8");
    assert.ok(result.body.includes("<svg"));
    assert.ok(result.body.includes("<title>GitHub Streak</title>"));
  });

    it("returns SVG error card for PNG", async () => {
      const result = await handleRequest({ user: "octocat", type: "png" }, baseOpts);
      assert.equal(result.status, 200);
      assert.equal(result.headers["Content-Type"], "image/svg+xml; charset=utf-8");
      assert.ok(result.body.includes("<svg"));
      assert.ok(result.body.includes("PNG output is not supported"));
    });

  it("returns SVG error as 200", async () => {
    const result = await handleRequest({ user: "", type: "svg" }, baseOpts);
    assert.equal(result.status, 200);
    assert.equal(result.headers["Content-Type"], "image/svg+xml; charset=utf-8");
    assert.ok(result.body.includes("<svg"));
    assert.ok(result.body.includes("Missing user parameter"));
  });

  it("supports weekly mode", async () => {
    const result = await handleRequest({ user: "octocat", type: "json", mode: "weekly" }, baseOpts);
    assert.equal(result.status, 200);
    const body = JSON.parse(result.body);
    assert.equal(body.mode, "weekly");
    assert.deepEqual(body.excludedDays, []);
  });

  it("supports exclude_days", async () => {
    const result = await handleRequest({ user: "octocat", type: "json", exclude_days: "Sat,Sun" }, baseOpts);
    assert.equal(result.status, 200);
    const body = JSON.parse(result.body);
    assert.ok(body.excludedDays.includes("Sat"));
    assert.ok(body.excludedDays.includes("Sun"));
  });

  it("applies theme override", async () => {
    const result = await handleRequest({ user: "octocat", type: "svg", theme: "dark" }, baseOpts);
    assert.equal(result.status, 200);
    assert.ok(result.body.includes("#0D1117"));
  });

  it("clamps card_width to 3000", async () => {
    const result = await handleRequest({ user: "octocat", type: "svg", card_width: "5000" }, baseOpts);
    assert.equal(result.status, 200);
    const viewBoxMatch = result.body.match(/viewBox='[^']+'/);
    assert.ok(viewBoxMatch);
    const width = parseInt(viewBoxMatch[0].split(" ")[2]);
    assert.ok(width <= 3000);
  });

  it("clamps card_height to 2000 minimum 170", async () => {
    const result = await handleRequest({ user: "octocat", type: "svg", card_height: "5000" }, baseOpts);
    assert.equal(result.status, 200);
    const viewBoxMatch = result.body.match(/viewBox='[^']+'/);
    assert.ok(viewBoxMatch);
    const height = parseInt(viewBoxMatch[0].split(" ")[3]);
    assert.ok(height <= 2000);
    assert.ok(height >= 170);
  });

  it("clamps border_radius to 248", async () => {
    const result = await handleRequest({ user: "octocat", type: "svg", border_radius: "500" }, baseOpts);
    assert.equal(result.status, 200);
    const rxMatch = result.body.match(/rx='([^']+)'/);
    assert.ok(rxMatch);
    const rx = parseFloat(rxMatch[1]);
    assert.ok(rx <= 248);
  });
});