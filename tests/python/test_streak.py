"""Tests for streak calculations."""
import sys
import unittest
from datetime import date, timedelta

sys.path.insert(0, "src/python")

from commit_streak.streak import (
    compute_stats,
    demo_stats,
    flatten_contributions,
    normalize_days,
    parse_date,
    validate_username,
)


class TestStreak(unittest.TestCase):
    def test_validate_username_valid(self):
        self.assertTrue(validate_username("octocat"))
        self.assertTrue(validate_username("a"))
        self.assertTrue(validate_username("a-b"))
        self.assertTrue(validate_username("a" * 39))

    def test_validate_username_invalid(self):
        self.assertFalse(validate_username(""))
        self.assertFalse(validate_username("-abc"))
        self.assertFalse(validate_username("abc-"))
        self.assertFalse(validate_username("ab--cd"))
        self.assertFalse(validate_username("a" * 40))
        self.assertFalse(validate_username(123))

    def test_normalize_days(self):
        self.assertEqual(normalize_days(["sunday", " mon", "TUE"]), ["Sun", "Mon", "Tue"])
        self.assertEqual(normalize_days("sunday,mon,tue"), ["Sun", "Mon", "Tue"])
        self.assertEqual(normalize_days(["invalid", "sunday"]), ["Sun"])
        self.assertEqual(normalize_days(["sun", "sun"]), ["Sun"])

    def test_parse_date(self):
        self.assertEqual(parse_date("2026-12-09"), date(2026, 12, 9))
        self.assertEqual(parse_date(date(2026, 12, 9)), date(2026, 12, 9))
        with self.assertRaises(ValueError):
            parse_date("invalid")
        with self.assertRaises(ValueError):
            parse_date("2026/12/09")

    def test_flatten_contributions_basic(self):
        today = date(2026, 12, 9)
        days = [("2026-12-07", 1), ("2026-12-08", 2), ("2026-12-09", 3)]
        flat = flatten_contributions(days, today)
        self.assertEqual(len(flat), 3)
        self.assertEqual(flat[0], (date(2026, 12, 7), 1))
        self.assertEqual(flat[-1], (date(2026, 12, 9), 3))

    def test_flatten_contributions_duplicate_dates_summed(self):
        today = date(2026, 12, 9)
        days = [("2026-12-07", 1), ("2026-12-07", 2), ("2026-12-08", 3)]
        flat = flatten_contributions(days, today)
        self.assertEqual(flat[0], (date(2026, 12, 7), 3))

    def test_flatten_contributions_future_dates_dropped(self):
        today = date(2026, 12, 9)
        tomorrow = date(2026, 12, 10)
        days = [("2026-12-09", 1), ("2026-12-10", 5), ("2026-12-11", 10)]
        flat = flatten_contributions(days, today)
        # tomorrow with count > 0 is kept
        self.assertEqual(len(flat), 2)
        self.assertEqual(flat[0], (date(2026, 12, 9), 1))
        self.assertEqual(flat[1], (tomorrow, 5))

    def test_flatten_contributions_tomorrow_with_count_kept(self):
        today = date(2026, 12, 9)
        tomorrow = date(2026, 12, 10)
        days = [("2026-12-09", 1), ("2026-12-10", 5)]
        flat = flatten_contributions(days, today)
        self.assertEqual(len(flat), 2)
        self.assertEqual(flat[-1], (tomorrow, 5))

    def test_flatten_contributions_tomorrow_zero_dropped(self):
        today = date(2026, 12, 9)
        tomorrow = date(2026, 12, 10)
        days = [("2026-12-09", 1), ("2026-12-10", 0)]
        flat = flatten_contributions(days, today)
        self.assertEqual(len(flat), 1)

    def test_flatten_contributions_malformed_date_raises(self):
        today = date(2026, 12, 9)
        days = [("invalid", 1)]
        with self.assertRaises(ValueError):
            flatten_contributions(days, today)

    def test_flatten_contributions_negative_count_raises(self):
        today = date(2026, 12, 9)
        days = [("2026-12-07", -1)]
        with self.assertRaises(ValueError):
            flatten_contributions(days, today)

    def test_flatten_contributions_bool_count_raises(self):
        today = date(2026, 12, 9)
        days = [("2026-12-07", True)]
        with self.assertRaises(ValueError):
            flatten_contributions(days, today)

    def test_flatten_contributions_float_integer_ok(self):
        today = date(2026, 12, 9)
        days = [("2026-12-07", 2.0)]
        flat = flatten_contributions(days, today)
        self.assertEqual(flat[0][1], 2)

    def test_flatten_contributions_float_non_integer_raises(self):
        today = date(2026, 12, 9)
        days = [("2026-12-07", 2.5)]
        with self.assertRaises(ValueError):
            flatten_contributions(days, today)

    def test_flatten_contributions_gap_filled(self):
        today = date(2026, 12, 9)
        days = [("2026-12-07", 1), ("2026-12-09", 2)]
        flat = flatten_contributions(days, today)
        self.assertEqual(len(flat), 3)
        self.assertEqual(flat[1], (date(2026, 12, 8), 0))

    def test_compute_stats_daily_basic(self):
        today = date(2026, 12, 9)
        days = [
            ("2026-12-01", 1),
            ("2026-12-02", 1),
            ("2026-12-03", 0),
            ("2026-12-04", 1),
            ("2026-12-05", 1),
            ("2026-12-06", 1),
            ("2026-12-07", 1),
            ("2026-12-08", 1),
            ("2026-12-09", 1),
        ]
        stats = compute_stats(days, today, mode="daily")
        self.assertEqual(stats["mode"], "daily")
        self.assertEqual(stats["totalContributions"], 8)
        self.assertEqual(stats["currentStreak"]["length"], 6)
        self.assertEqual(stats["longestStreak"]["length"], 6)
        self.assertEqual(stats["excludedDays"], [])

    def test_compute_stats_daily_with_excluded_days(self):
        today = date(2026, 12, 9)
        # Dec 1=Tue, Dec 2=Wed, Dec 3=Thu, Dec 4=Fri, Dec 5=Sat, Dec 6=Sun, Dec 7=Mon, Dec 8=Tue, Dec 9=Wed
        days = [
            ("2026-12-01", 1),  # Tue - streak starts
            ("2026-12-02", 0),  # Wed - breaks (not excluded)
            ("2026-12-03", 1),  # Thu - new streak
            ("2026-12-04", 0),  # Fri - breaks
            ("2026-12-05", 1),  # Sat - new streak
            ("2026-12-06", 0),  # Sun - breaks
            ("2026-12-07", 1),  # Mon - new streak
            ("2026-12-08", 0),  # Tue - excluded! extends
            ("2026-12-09", 1),  # Wed - extends
        ]
        stats = compute_stats(days, today, mode="daily", exclude_days=["Tue", "Thu", "Sat"])
        # Final streak: Dec 7, 8, 9 = length 3
        self.assertEqual(stats["currentStreak"]["length"], 3)
        self.assertEqual(stats["longestStreak"]["length"], 3)
        self.assertEqual(stats["excludedDays"], ["Tue", "Thu", "Sat"])

    def test_compute_stats_weekly_mode(self):
        today = date(2026, 12, 9)
        days = [("2026-11-20", 1), ("2026-11-27", 1), ("2026-12-04", 1), ("2026-12-09", 1)]
        stats = compute_stats(days, today, mode="weekly")
        self.assertEqual(stats["mode"], "weekly")
        self.assertEqual(stats["excludedDays"], [])

    def test_compute_stats_weekly_excluded_days_ignored(self):
        today = date(2026, 12, 9)
        days = [("2026-11-20", 1), ("2026-11-27", 1)]
        stats = compute_stats(days, today, mode="weekly", exclude_days=["Sun"])
        self.assertEqual(stats["excludedDays"], [])

    def test_compute_stats_empty_raises(self):
        today = date(2026, 12, 9)
        with self.assertRaises(ValueError):
            compute_stats([], today)

    def test_compute_stats_all_zero_contributions(self):
        today = date(2026, 12, 9)
        days = [("2026-12-01", 0), ("2026-12-02", 0)]
        # All zero counts don't raise; first_contrib falls back to first date
        stats = compute_stats(days, today)
        self.assertEqual(stats["totalContributions"], 0)
        self.assertEqual(stats["currentStreak"]["length"], 0)
        self.assertEqual(stats["longestStreak"]["length"], 0)

    def test_demo_stats_known_values(self):
        today = date(2026, 12, 9)
        stats = demo_stats(today, mode="daily")
        self.assertEqual(stats["totalContributions"], 290)
        self.assertEqual(stats["currentStreak"]["length"], 16)
        self.assertEqual(stats["currentStreak"]["start"], "2026-11-24")
        self.assertEqual(stats["currentStreak"]["end"], "2026-12-09")
        self.assertEqual(stats["longestStreak"]["length"], 86)
        self.assertEqual(stats["longestStreak"]["start"], "2025-08-11")
        self.assertEqual(stats["longestStreak"]["end"], "2025-11-04")

    def test_demo_stats_weekly(self):
        today = date(2026, 12, 9)
        stats = demo_stats(today, mode="weekly")
        self.assertEqual(stats["mode"], "weekly")


if __name__ == "__main__":
    unittest.main()