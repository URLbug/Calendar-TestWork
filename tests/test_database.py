"""Persistence of profile, day-specific habits and adaptation."""

import tempfile
import unittest
from pathlib import Path

from backend.database import CalendarDatabase


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = Path(self.directory.name) / "test.db"
        self.database = CalendarDatabase(self.path)

    def tearDown(self):
        self.directory.cleanup()

    def test_habit_history_survives_reopen_and_is_day_specific(self):
        habit_id = self.database.add_habit("Прогулка")
        self.database.set_completion(habit_id, "2026-12-20", True)
        reopened = CalendarDatabase(self.path)
        self.assertEqual(
            reopened.list_habits()[0]["completed_days"], ["2026-12-20"]
        )
        reopened.set_completion(habit_id, "2026-12-20", False)
        self.assertEqual(reopened.list_habits()[0]["completed_days"], [])

    def test_deleting_habit_clears_history(self):
        habit_id = self.database.add_habit("Чтение")
        self.database.set_completion(habit_id, "2026-12-20", True)
        self.assertTrue(self.database.delete_habit(habit_id))
        self.assertEqual(self.database.list_habits(), [])

    def test_profile_feedback_and_daily_result_persist(self):
        self.database.save_profile("Аня", "2000-01-01", ["наука"])
        self.database.save_feedback("https://example.org/story", "наука", 1)
        self.database.save_entertainment("2026-12-20", "dice", "5")
        reopened = CalendarDatabase(self.path)
        self.assertEqual(reopened.read_profile()["interests"], ["наука"])
        self.assertEqual(len(reopened.feedback_by_url()), 1)
        self.assertEqual(reopened.get_entertainment("2026-12-20", "dice"), "5")
        reopened.reset_feedback()
        self.assertEqual(reopened.feedback_by_url(), {})
