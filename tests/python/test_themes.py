"""Tests for theme resolution."""
import sys
import unittest

sys.path.insert(0, "src/python")

from commit_streak.themes import resolve_theme, normalize_theme_name, COLOR_KEYS


class TestThemes(unittest.TestCase):
    def test_normalize_theme_name(self):
        self.assertEqual(normalize_theme_name("default"), "default")
        self.assertEqual(normalize_theme_name("DARK"), "dark")
        self.assertEqual(normalize_theme_name("warm_dark"), "warm-dark")
        self.assertEqual(normalize_theme_name(""), "default")
        self.assertEqual(normalize_theme_name(None), "default")

    def test_resolve_theme_default(self):
        theme = resolve_theme({})
        for key in COLOR_KEYS:
            self.assertIn(key, theme)
        self.assertEqual(theme["background"], "#FFFFFF")
        self.assertIsNone(theme["gradient"])

    def test_resolve_theme_case_insensitive(self):
        theme = resolve_theme({"theme": "DARK"})
        self.assertEqual(theme["background"], "#0D1117")
        theme = resolve_theme({"theme": "Warm_Dark"})
        self.assertEqual(theme["background"], "#262626")

    def test_resolve_theme_unknown_fallbacks_to_default(self):
        theme = resolve_theme({"theme": "nonexistent"})
        self.assertEqual(theme["background"], "#FFFFFF")

    def test_resolve_theme_hex_color_override(self):
        # Hex case is preserved; optional leading "#" is stripped
        theme = resolve_theme({"theme": "default", "background": "ff0000"})
        self.assertEqual(theme["background"], "#ff0000")
        theme = resolve_theme({"theme": "default", "background": "FF0000"})
        self.assertEqual(theme["background"], "#FF0000")
        theme = resolve_theme({"theme": "default", "background": "#ff0000"})
        self.assertEqual(theme["background"], "#ff0000")

    def test_resolve_theme_short_hex(self):
        theme = resolve_theme({"theme": "default", "background": "f00"})
        self.assertEqual(theme["background"], "#f00")
        theme = resolve_theme({"theme": "default", "background": "f00f"})
        self.assertEqual(theme["background"], "#f00f")
        theme = resolve_theme({"theme": "default", "background": "ff0000ff"})
        self.assertEqual(theme["background"], "#ff0000ff")

    def test_resolve_theme_invalid_hex_ignored(self):
        theme = resolve_theme({"theme": "default", "background": "gggggg"})
        self.assertEqual(theme["background"], "#FFFFFF")

    def test_resolve_theme_css_color_name(self):
        theme = resolve_theme({"theme": "default", "background": "red"})
        self.assertEqual(theme["background"], "red")
        theme = resolve_theme({"theme": "default", "background": "RED"})
        self.assertEqual(theme["background"], "red")

    def test_resolve_theme_invalid_css_color_ignored(self):
        theme = resolve_theme({"theme": "default", "background": "notacolor"})
        self.assertEqual(theme["background"], "#FFFFFF")

    def test_resolve_theme_gradient_background(self):
        theme = resolve_theme({"theme": "default", "background": "45,ff0000,00ff00"})
        self.assertEqual(theme["background"], "url(#gradient)")
        self.assertIsNotNone(theme["gradient"])
        self.assertEqual(theme["gradient"]["angle"], 45)
        self.assertEqual(theme["gradient"]["stops"], ["#ff0000", "#00ff00"])

    def test_resolve_theme_gradient_invalid_angle(self):
        # Invalid angle doesn't match gradient regex, so gradient stays None
        theme = resolve_theme({"theme": "default", "background": "invalid,ff0000,00ff00"})
        self.assertIsNone(theme["gradient"])

    def test_resolve_theme_hide_border(self):
        theme = resolve_theme({"theme": "default", "hide_border": "true"})
        self.assertEqual(theme["border"], "#0000")

    def test_all_26_themes_resolvable(self):
        theme_names = [
            "default", "dark", "highcontrast", "transparent", "ember", "midnight",
            "ocean", "forest", "violet", "rose", "gold", "cyber", "coffee",
            "nordic", "night", "warm-dark", "pastel", "mint", "lavender",
            "coral", "mono", "slate", "sunset-gradient", "sunrise-gradient",
            "ocean-gradient", "aurora"
        ]
        for name in theme_names:
            theme = resolve_theme({"theme": name})
            self.assertIsNotNone(theme)
            self.assertIn("background", theme)


if __name__ == "__main__":
    unittest.main()