"""Tests for request handler."""
import sys
import unittest
import json
from datetime import date, datetime, timezone

sys.path.insert(0, "src/python")

from commit_streak.handler import handle_request
from commit_streak.streak import demo_days


class TestHandler(unittest.TestCase):
    def setUp(self):
        self.today = date(2026, 12, 9)
        self.now = datetime(2026, 12, 9, 12, 0, 0, tzinfo=timezone.utc)
        self.fixture = demo_days(self.today)

    def test_handle_request_missing_user(self):
        status, headers, body = handle_request({"type": "json"}, fixture_days=self.fixture, now=self.now)
        self.assertEqual(status, 400)
        self.assertEqual(headers["Content-Type"], "application/json; charset=utf-8")
        data = json.loads(body)
        self.assertEqual(data["error"], "Missing user parameter. Add ?user=<username>")
        self.assertEqual(data["code"], 400)

    def test_handle_request_invalid_username(self):
        params = {"user": "invalid--user", "type": "json"}
        status, headers, body = handle_request(params, fixture_days=self.fixture, now=self.now)
        self.assertEqual(status, 400)
        data = json.loads(body)
        self.assertEqual(data["error"], "Invalid username.")

    def test_handle_request_invalid_timezone(self):
        params = {"user": "octocat", "timezone": "Invalid/Timezone", "type": "json"}
        status, headers, body = handle_request(params, fixture_days=self.fixture, now=self.now)
        self.assertEqual(status, 400)
        data = json.loads(body)
        self.assertEqual(data["error"], "Invalid timezone.")

    def test_handle_request_hide_all_sections(self):
        params = {
            "user": "octocat",
            "hide_total_contributions": "true",
            "hide_current_streak": "true",
            "hide_longest_streak": "true",
            "type": "json",
        }
        status, headers, body = handle_request(params, fixture_days=self.fixture, now=self.now)
        self.assertEqual(status, 400)
        data = json.loads(body)
        self.assertEqual(data["error"], "Nothing to display: all sections are hidden.")

    def test_handle_request_json_success(self):
        params = {"user": "octocat", "type": "json"}
        status, headers, body = handle_request(params, fixture_days=self.fixture, now=self.now)
        self.assertEqual(status, 200)
        self.assertEqual(headers["Content-Type"], "application/json; charset=utf-8")
        data = json.loads(body)
        self.assertEqual(data["totalContributions"], 290)
        self.assertEqual(data["currentStreak"]["length"], 16)
        self.assertEqual(data["longestStreak"]["length"], 86)

    def test_handle_request_svg_success(self):
        params = {"user": "octocat", "type": "svg"}
        status, headers, body = handle_request(params, fixture_days=self.fixture, now=self.now)
        self.assertEqual(status, 200)
        self.assertEqual(headers["Content-Type"], "image/svg+xml; charset=utf-8")
        self.assertIn("<svg", body)
        self.assertIn("<title>GitHub Streak</title>", body)

    def test_handle_request_png_unsupported(self):
        params = {"user": "octocat", "type": "png"}
        status, headers, body = handle_request(params, fixture_days=self.fixture, now=self.now)
        self.assertEqual(status, 200)  # SVG error card for png type
        self.assertEqual(headers["Content-Type"], "image/svg+xml; charset=utf-8")
        self.assertIn("PNG output is not supported", body)

    def test_handle_request_svg_error_returns_200(self):
        params = {"user": "", "type": "svg"}
        status, headers, body = handle_request(params, fixture_days=self.fixture, now=self.now)
        self.assertEqual(status, 200)
        self.assertEqual(headers["Content-Type"], "image/svg+xml; charset=utf-8")
        self.assertIn("<svg", body)
        self.assertIn("Missing user parameter", body)

    def test_handle_request_weekly_mode(self):
        params = {"user": "octocat", "type": "json", "mode": "weekly"}
        status, headers, body = handle_request(params, fixture_days=self.fixture, now=self.now)
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertEqual(data["mode"], "weekly")
        self.assertEqual(data["excludedDays"], [])

    def test_handle_request_exclude_days(self):
        params = {"user": "octocat", "type": "json", "exclude_days": "Sat,Sun"}
        status, headers, body = handle_request(params, fixture_days=self.fixture, now=self.now)
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertIn("Sat", data["excludedDays"])
        self.assertIn("Sun", data["excludedDays"])

    def test_handle_request_date_format(self):
        params = {"user": "octocat", "type": "svg", "date_format": "M j, Y"}
        status, headers, body = handle_request(params, fixture_days=self.fixture, now=self.now)
        self.assertEqual(status, 200)
        self.assertIn("Dec 9, 2026", body)

    def test_handle_request_theme_override(self):
        params = {"user": "octocat", "type": "svg", "theme": "dark"}
        status, headers, body = handle_request(params, fixture_days=self.fixture, now=self.now)
        self.assertEqual(status, 200)
        self.assertIn("#0D1117", body)  # dark theme background

    def test_handle_request_short_numbers(self):
        params = {"user": "octocat", "type": "json", "short_numbers": "true"}
        status, headers, body = handle_request(params, fixture_days=self.fixture, now=self.now)
        self.assertEqual(status, 200)
        data = json.loads(body)
        # short_numbers affects SVG rendering, not JSON stats

    def test_handle_request_card_width_clamped(self):
        params = {"user": "octocat", "type": "svg", "card_width": "5000"}
        status, headers, body = handle_request(params, fixture_days=self.fixture, now=self.now)
        self.assertEqual(status, 200)
        import xml.etree.ElementTree as ET
        root = ET.fromstring(body)
        viewbox = root.get("viewBox")
        width = int(viewbox.split()[2])
        self.assertLessEqual(width, 3000)

    def test_handle_request_card_height_clamped(self):
        params = {"user": "octocat", "type": "svg", "card_height": "5000"}
        status, headers, body = handle_request(params, fixture_days=self.fixture, now=self.now)
        self.assertEqual(status, 200)
        import xml.etree.ElementTree as ET
        root = ET.fromstring(body)
        viewbox = root.get("viewBox")
        height = int(viewbox.split()[3])
        self.assertLessEqual(height, 2000)
        self.assertGreaterEqual(height, 170)

    def test_handle_request_border_radius_clamped(self):
        params = {"user": "octocat", "type": "svg", "border_radius": "500"}
        status, headers, body = handle_request(params, fixture_days=self.fixture, now=self.now)
        self.assertEqual(status, 200)
        import xml.etree.ElementTree as ET
        root = ET.fromstring(body)
        rx = float(root.find(".//{http://www.w3.org/2000/svg}rect").get("rx"))
        self.assertLessEqual(rx, 248.0)


if __name__ == "__main__":
    unittest.main()