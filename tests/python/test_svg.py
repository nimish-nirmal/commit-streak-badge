"""Tests for SVG rendering."""
import sys
import unittest
import xml.etree.ElementTree as ET
from datetime import date

sys.path.insert(0, "src/python")

from commit_streak.svg import (
    escape_xml,
    format_date,
    format_number,
    render_card,
    render_error,
    split_lines,
)


class TestSVG(unittest.TestCase):
    def setUp(self):
        self.today = date(2026, 12, 9)
        self.stats = {
            "mode": "daily",
            "totalContributions": 290,
            "firstContribution": "2024-01-01",
            "currentStreak": {"start": "2026-11-24", "end": "2026-12-09", "length": 16},
            "longestStreak": {"start": "2025-08-11", "end": "2025-11-04", "length": 86},
            "excludedDays": [],
        }

    def test_escape_xml(self):
        self.assertEqual(escape_xml("a & b < c > d"), "a &amp; b &lt; c &gt; d")
        self.assertEqual(escape_xml('hello "world"'), "hello &quot;world&quot;")
        self.assertEqual(escape_xml("it's"), "it&apos;s")

    def test_format_number_long(self):
        self.assertEqual(format_number(1234), "1,234")
        self.assertEqual(format_number(1234567), "1,234,567")

    def test_format_number_short(self):
        self.assertEqual(format_number(999, short=True), "999")
        self.assertEqual(format_number(1000, short=True), "1.0K")
        self.assertEqual(format_number(1250, short=True), "1.3K")
        self.assertEqual(format_number(999999, short=True), "1.0M")
        self.assertEqual(format_number(1500000, short=True), "1.5M")
        self.assertEqual(format_number(1234567890, short=True), "1.2B")
        self.assertEqual(format_number(1234567890123, short=True), "1.2T")

    def test_format_date_default(self):
        self.assertEqual(format_date("2026-12-09"), "Dec 9")
        self.assertEqual(format_date("2025-12-09"), "Dec 9, 2025")

    def test_format_date_php_tokens(self):
        self.assertEqual(format_date("2026-12-09", "Y-m-d"), "2026-12-09")
        self.assertEqual(format_date("2026-12-09", "M j, Y"), "Dec 9, 2026")
        self.assertEqual(format_date("2026-12-09", "F j, Y"), "December 9, 2026")
        self.assertEqual(format_date("2026-12-09", "l, F j"), "Wednesday, December 9")
        self.assertEqual(format_date("2026-12-09", "D, M j"), "Wed, Dec 9")

    def test_format_date_bracket_omission_current_year(self):
        # Brackets removed, year omitted -> "Dec 9 " (trailing space from format)
        self.assertEqual(format_date("2026-12-09", "M j [Y]").strip(), "Dec 9")
        self.assertEqual(format_date("2025-12-09", "M j [Y]"), "Dec 9 2025")

    def test_format_date_bracket_omission_not_current_year(self):
        # Brackets removed, year kept
        self.assertEqual(format_date("2025-12-09", "[Y]-M"), "2025-Dec")
        # Current year: brackets removed -> "Dec"
        self.assertEqual(format_date("2026-12-09", "[Y]-M"), "Dec")

    def test_split_lines_single_line(self):
        self.assertEqual(split_lines("hello", 20, 0), "hello")

    def test_split_lines_wraps(self):
        result = split_lines("a b c", 3, 0)
        self.assertIn("tspan", result)

    def test_render_card_well_formed_svg(self):
        svg = render_card(self.stats, {}, current_year=self.today.year)
        root = ET.fromstring(svg)
        self.assertEqual(root.tag, "{http://www.w3.org/2000/svg}svg")
        self.assertEqual(root.get("role"), "img")
        self.assertEqual(root.get("viewBox"), "0 0 495 195")

    def test_render_card_has_title(self):
        svg = render_card(self.stats, {}, current_year=self.today.year)
        self.assertIn("<title>GitHub Streak</title>", svg)

    def test_render_card_three_sections_by_default(self):
        svg = render_card(self.stats, {}, current_year=self.today.year)
        self.assertIn("Total Contributions", svg)
        self.assertIn("Current Streak", svg)
        self.assertIn("Longest Streak", svg)

    def test_render_card_hide_total_contributions(self):
        svg = render_card(self.stats, {"hide_total_contributions": "true"}, current_year=self.today.year)
        self.assertNotIn("Total Contributions", svg)
        self.assertIn("Current Streak", svg)
        self.assertIn("Longest Streak", svg)

    def test_render_card_hide_current_streak(self):
        svg = render_card(self.stats, {"hide_current_streak": "true"}, current_year=self.today.year)
        self.assertIn("Total Contributions", svg)
        self.assertNotIn("Current Streak", svg)
        self.assertIn("Longest Streak", svg)

    def test_render_card_hide_longest_streak(self):
        svg = render_card(self.stats, {"hide_longest_streak": "true"}, current_year=self.today.year)
        self.assertIn("Total Contributions", svg)
        self.assertIn("Current Streak", svg)
        self.assertNotIn("Longest Streak", svg)

    def test_render_card_hide_all_raises(self):
        params = {
            "hide_total_contributions": "true",
            "hide_current_streak": "true",
            "hide_longest_streak": "true",
        }
        with self.assertRaises(ValueError) as cm:
            render_card(self.stats, params, current_year=self.today.year)
        self.assertIn("Nothing to display", str(cm.exception))

    def test_render_card_short_numbers(self):
        svg = render_card(self.stats, {"short_numbers": "true"}, current_year=self.today.year)
        # 290 < 1000 so not shortened; but streak lengths 16 and 86 appear
        self.assertIn("16", svg)
        self.assertIn("86", svg)

    def test_render_card_weekly_mode_labels(self):
        weekly_stats = {**self.stats, "mode": "weekly"}
        svg = render_card(weekly_stats, {}, current_year=self.today.year)
        self.assertIn("Week Streak", svg)
        self.assertIn("Longest Week Streak", svg)

    def test_render_card_date_format(self):
        svg = render_card(self.stats, {"date_format": "M j, Y"}, current_year=self.today.year)
        self.assertIn("Dec 9, 2026", svg)

    def test_render_card_excluded_days_note(self):
        stats_with_excluded = {**self.stats, "excludedDays": ["Sat", "Sun"]}
        svg = render_card(stats_with_excluded, {}, current_year=self.today.year)
        self.assertIn("Excluding Sat, Sun", svg)

    def test_render_card_card_width_clamped(self):
        svg = render_card(self.stats, {"card_width": "5000"}, current_year=self.today.year)
        root = ET.fromstring(svg)
        viewbox = root.get("viewBox")
        width = int(viewbox.split()[2])
        self.assertLessEqual(width, 3000)

    def test_render_card_card_height_clamped(self):
        svg = render_card(self.stats, {"card_height": "5000"}, current_year=self.today.year)
        root = ET.fromstring(svg)
        viewbox = root.get("viewBox")
        height = int(viewbox.split()[3])
        self.assertLessEqual(height, 2000)
        self.assertGreaterEqual(height, 170)

    def test_render_card_border_radius_clamped(self):
        svg = render_card(self.stats, {"border_radius": "500"}, current_year=self.today.year)
        root = ET.fromstring(svg)
        rx = float(root.find(".//{http://www.w3.org/2000/svg}rect").get("rx"))
        self.assertLessEqual(rx, 248.0)

    def test_render_error_well_formed(self):
        svg = render_error("Test error", {})
        root = ET.fromstring(svg)
        self.assertEqual(root.tag, "{http://www.w3.org/2000/svg}svg")
        self.assertEqual(root.get("role"), "img")
        # title is in namespace
        title_elem = root.find("{http://www.w3.org/2000/svg}title")
        self.assertIsNotNone(title_elem)
        self.assertEqual(title_elem.text, "Test error")


if __name__ == "__main__":
    unittest.main()