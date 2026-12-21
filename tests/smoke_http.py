"""End-to-end HTTP smoke check for a running Compose container."""

import json
import os
import unittest
from urllib.request import Request, urlopen


BASE_URL = os.environ.get("CALENDAR_BASE_URL", "http://127.0.0.1:8000")


def call_api(method, path, payload=None):
    encoded = json.dumps(payload).encode() if payload is not None else None
    request = Request(
        BASE_URL + path,
        data=encoded,
        headers={"Content-Type": "application/json"},
        method=method,
    )
    with urlopen(request, timeout=10) as response:
        return response.status, response.read()


class RunningContainerTests(unittest.TestCase):
    def test_page_and_api_scenario(self):
        status, page = call_api("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("Мой день".encode(), page)
        status, _ = call_api("PUT", "/api/profile", {
            "name": "Тест", "birth_date": "2000-01-01",
            "interests": ["наука"],
        })
        self.assertEqual(status, 200)
        status, body = call_api("POST", "/api/habits", {"name": "Чтение"})
        self.assertEqual(status, 201)
        habit_id = json.loads(body)["id"]
        status, _ = call_api(
            "PUT", f"/api/habits/{habit_id}/completions",
            {"day": "2026-12-20", "completed": True},
        )
        self.assertEqual(status, 200)
        _, body = call_api("GET", "/api/state")
        state = json.loads(body)
        self.assertEqual(state["profile"]["name"], "Тест")
        self.assertIn(
            "2026-12-20", state["habits"][0]["completed_days"]
        )
        status, body = call_api("POST", "/api/entertainment", {
            "day": "2026-12-20", "kind": "dice",
        })
        self.assertEqual(status, 200)
        self.assertIn(json.loads(body)["result"], "123456")


if __name__ == "__main__":
    unittest.main()
