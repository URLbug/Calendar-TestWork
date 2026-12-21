"""Exercise API routing without requiring network sockets."""

import io
import json
import tempfile
import unittest
from http import HTTPStatus
from pathlib import Path

from backend.database import CalendarDatabase
from backend.server import CalendarHandler


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        CalendarHandler.database = CalendarDatabase(
            Path(self.directory.name) / "test.db"
        )

    def tearDown(self):
        self.directory.cleanup()

    def request(self, method, path, payload=None):
        handler = CalendarHandler.__new__(CalendarHandler)
        handler.path = path
        encoded = json.dumps(payload).encode() if payload is not None else b""
        handler.rfile = io.BytesIO(encoded)
        handler.headers = {"Content-Length": str(len(encoded))}
        captured = {}

        def capture(data, status=HTTPStatus.OK):
            captured["status"] = status
            captured["data"] = data

        handler.send_json = capture
        if method == "GET":
            handler.respond_to(lambda: handler.get_api(path))
        else:
            handler.respond_to(getattr(handler, {
                "POST": "post_api", "PUT": "put_api", "DELETE": "delete_api"
            }[method]))
        return captured["status"], captured["data"]

    def test_profile_habit_and_daily_entertainment(self):
        status, _ = self.request("PUT", "/api/profile", {
            "name": "Аня", "birth_date": "2000-03-21",
            "interests": ["наука"]
        })
        self.assertEqual(status, 200)
        status, habit = self.request("POST", "/api/habits", {"name": "Чтение"})
        self.assertEqual(status, 201)
        status, _ = self.request(
            "PUT", f"/api/habits/{habit['id']}/completions",
            {"day": "2026-12-20", "completed": True},
        )
        self.assertEqual(status, 200)
        _, state = self.request("GET", "/api/state")
        self.assertEqual(state["profile"]["zodiac"], "Овен")
        self.assertEqual(state["habits"][0]["completed_days"],
                         ["2026-12-20"])
        _, first = self.request("POST", "/api/entertainment", {
            "day": "2026-12-20", "kind": "dice"
        })
        _, second = self.request("POST", "/api/entertainment", {
            "day": "2026-12-20", "kind": "dice"
        })
        self.assertEqual(first, second)

    def test_validation_and_missing_habit(self):
        status, _ = self.request("PUT", "/api/profile", {
            "name": "Аня", "birth_date": "2029-01-01", "interests": []
        })
        self.assertEqual(status, 400)
        status, _ = self.request("PUT", "/api/habits/999/completions", {
            "day": "2026-12-20", "completed": True
        })
        self.assertEqual(status, 404)
