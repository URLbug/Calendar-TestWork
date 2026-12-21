"""Browser flow and console check for the running application."""

import os
import unittest

from playwright.sync_api import sync_playwright


BASE_URL = os.environ.get("CALENDAR_BASE_URL", "http://127.0.0.1:8000")


class BrowserSmokeTests(unittest.TestCase):
    def test_profile_habits_and_clean_console(self):
        errors = []
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                channel=os.environ.get("PLAYWRIGHT_CHANNEL"), headless=True
            )
            page = browser.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on(
                "console",
                lambda message: errors.append(message.text)
                if message.type == "error" else None,
            )
            page.goto(BASE_URL, wait_until="domcontentloaded")
            page.wait_for_function(
                "document.querySelector('#habit-progress').textContent.includes('На ')"
            )
            page.locator("#profile-name").fill("Браузерный тест")
            page.locator("#birth-date").fill("2000-01-01")
            page.locator("#interests").fill("наука")
            page.locator("#profile-form button[type=submit]").click()
            page.get_by_text("Профиль сохранён").wait_for()
            page.locator("#habit-name").fill("Привычка браузера")
            page.locator("#habit-form button[type=submit]").click()
            page.get_by_text("Привычка браузера").wait_for()
            chosen_day = page.locator(
                "#calendar-days .day:not(.outside)"
            ).nth(1).get_attribute("data-day")
            page.locator(f'[data-day="{chosen_day}"]').click()
            page.get_by_role(
                "button", name="Отметить выполнение: Привычка браузера"
            ).click()
            page.get_by_role(
                "button", name="Снять отметку: Привычка браузера"
            ).wait_for()
            page.locator('[data-draw="tarot"]').click()
            page.wait_for_function(
                "!document.querySelector('#tarot-result')"
                ".textContent.includes('Откройте карту')"
            )
            page.locator('[data-draw="dice"]').click()
            page.get_by_text("Выпало", exact=False).wait_for()
            page.reload(wait_until="domcontentloaded")
            page.locator(f'[data-day="{chosen_day}"]').click()
            page.get_by_role(
                "button", name="Снять отметку: Привычка браузера"
            ).wait_for()
            page.wait_for_function(
                "!document.querySelector('#tarot-result')"
                ".textContent.includes('Откройте карту')"
            )
            self.assertEqual(errors, [])
            browser.close()


if __name__ == "__main__":
    unittest.main()
