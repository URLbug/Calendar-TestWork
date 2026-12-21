"""Validation of profile dates and zodiac boundaries."""

import unittest
from datetime import date

from backend.profile import age_on_day, validate_profile, zodiac_sign


class ProfileTests(unittest.TestCase):
    def test_age_changes_on_birthday(self):
        born = date(2000, 12, 22)
        self.assertEqual(age_on_day(born, date(2026, 12, 21)), 25)
        self.assertEqual(age_on_day(born, date(2026, 12, 22)), 26)

    def test_zodiac_boundary(self):
        self.assertEqual(zodiac_sign(date(2000, 3, 20)), "Рыбы")
        self.assertEqual(zodiac_sign(date(2000, 3, 21)), "Овен")

    def test_rejects_future_and_invalid_birth_dates(self):
        for birth_date in ("2030-01-01", "2024-02-30", "01-01-2000"):
            with self.subTest(birth_date=birth_date):
                with self.assertRaises(ValueError):
                    validate_profile(
                        {"name": "Аня", "birth_date": birth_date,
                         "interests": []}, date(2026, 12, 21)
                    )

    def test_normalizes_interests(self):
        self.assertEqual(
            validate_profile(
                {"name": " Аня ", "birth_date": "2000-01-01",
                 "interests": [" Наука ", "Наука"]}, date(2026, 12, 21)
            ),
            ("Аня", "2000-01-01", ["Наука"]),
        )
