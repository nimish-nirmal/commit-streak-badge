import { describe, it, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { resolveTheme, normalizeThemeName, COLOR_KEYS } from "../../src/js/themes.js";
import { loadThemeData } from "../../src/js/handler.js";

const themeData = loadThemeData();

describe("themes.js", () => {
  describe("normalizeThemeName", () => {
    it("normalizes theme names", () => {
      assert.equal(normalizeThemeName("default"), "default");
      assert.equal(normalizeThemeName("DARK"), "dark");
      assert.equal(normalizeThemeName("warm_dark"), "warm-dark");
      assert.equal(normalizeThemeName(""), "default");
      assert.equal(normalizeThemeName(null), "default");
      assert.equal(normalizeThemeName(undefined), "default");
    });
  });

  describe("resolveTheme", () => {
    it("returns default theme with all color keys", () => {
      const theme = resolveTheme({}, themeData);
      for (const key of COLOR_KEYS) {
        assert.ok(key in theme, `Missing key: ${key}`);
      }
      assert.equal(theme.background, "#FFFFFF");
      assert.equal(theme.gradient, null);
    });

    it("is case insensitive", () => {
      const theme = resolveTheme({ theme: "DARK" }, themeData);
      assert.equal(theme.background, "#0D1117");
      const theme2 = resolveTheme({ theme: "Warm_Dark" }, themeData);
      assert.equal(theme2.background, "#262626");
    });

    it("falls back to default for unknown theme", () => {
      const theme = resolveTheme({ theme: "nonexistent" }, themeData);
      assert.equal(theme.background, "#FFFFFF");
    });

    it("applies hex color overrides", () => {
      const theme = resolveTheme({ theme: "default", background: "ff0000" }, themeData);
      assert.equal(theme.background, "#ff0000");
      const theme2 = resolveTheme({ theme: "default", background: "FF0000" }, themeData);
      assert.equal(theme2.background, "#FF0000");
      const theme3 = resolveTheme({ theme: "default", background: "#ff0000" }, themeData);
      assert.equal(theme3.background, "#ff0000");
    });

    it("applies short hex overrides", () => {
      const theme = resolveTheme({ theme: "default", background: "f00" }, themeData);
      assert.equal(theme.background, "#f00");
      const theme2 = resolveTheme({ theme: "default", background: "f00f" }, themeData);
      assert.equal(theme2.background, "#f00f");
      const theme3 = resolveTheme({ theme: "default", background: "ff0000ff" }, themeData);
      assert.equal(theme3.background, "#ff0000ff");
    });

    it("ignores invalid hex", () => {
      const theme = resolveTheme({ theme: "default", background: "gggggg" }, themeData);
      assert.equal(theme.background, "#FFFFFF");
    });

    it("applies CSS color names", () => {
      const theme = resolveTheme({ theme: "default", background: "red" }, themeData);
      assert.equal(theme.background, "red");
      const theme2 = resolveTheme({ theme: "default", background: "RED" }, themeData);
      assert.equal(theme2.background, "red");
    });

    it("ignores invalid CSS color names", () => {
      const theme = resolveTheme({ theme: "default", background: "notacolor" }, themeData);
      assert.equal(theme.background, "#FFFFFF");
    });

    it("applies gradient background", () => {
      const theme = resolveTheme({ theme: "default", background: "45,ff0000,00ff00" }, themeData);
      assert.equal(theme.background, "url(#gradient)");
      assert.ok(theme.gradient !== null);
      assert.equal(theme.gradient.angle, 45);
      assert.deepEqual(theme.gradient.stops, ["#ff0000", "#00ff00"]);
    });

    it("handles invalid gradient angle", () => {
      const theme = resolveTheme({ theme: "default", background: "invalid,ff0000,00ff00" }, themeData);
      assert.equal(theme.gradient, null);
    });

    it("applies hide_border", () => {
      const theme = resolveTheme({ theme: "default", hide_border: "true" }, themeData);
      assert.equal(theme.border, "#0000");
    });

    it("resolves all 26 themes", () => {
      const themeNames = [
        "default", "dark", "highcontrast", "transparent", "ember", "midnight",
        "ocean", "forest", "violet", "rose", "gold", "cyber", "coffee",
        "nordic", "night", "warm-dark", "pastel", "mint", "lavender",
        "coral", "mono", "slate", "sunset-gradient", "sunrise-gradient",
        "ocean-gradient", "aurora"
      ];
      for (const name of themeNames) {
        const theme = resolveTheme({ theme: name }, themeData);
        assert.ok(theme, `Theme ${name} should resolve`);
        assert.ok("background" in theme, `Theme ${name} should have background`);
      }
    });
  });
});