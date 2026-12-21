"""HTTP API and static-file server for the personal calendar."""

import json
import logging
import os
import re
from datetime import date
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from backend.database import CalendarDatabase
from backend.entertainment import daily_text, draw_result
from backend.news import NewsService, news_response, rank_articles
from backend.profile import age_on_day, parse_day, validate_profile, zodiac_sign


LOGGER = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parent.parent
HABIT_ROUTE = re.compile(r"^/api/habits/(\d+)$")
COMPLETION_ROUTE = re.compile(r"^/api/habits/(\d+)/completions$")


class ApiError(Exception):
    def __init__(self, message: str, status: HTTPStatus = HTTPStatus.BAD_REQUEST):
        super().__init__(message)
        self.status = status


class CalendarHandler(SimpleHTTPRequestHandler):
    """Routes API requests; serves the frontend from a fixed directory."""

    database: CalendarDatabase
    news_service: NewsService

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT / "frontend"), **kwargs)

    def log_message(self, format_string: str, *args) -> None:
        LOGGER.info("%s %s", self.address_string(), format_string % args)

    def send_json(
        self, payload: dict | list, status: HTTPStatus = HTTPStatus.OK
    ) -> None:
        encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(encoded)

    def read_json(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length < 1 or length > 16_384:
                raise ValueError("Некорректный размер запроса")
            payload = json.loads(self.rfile.read(length))
        except (ValueError, json.JSONDecodeError) as error:
            raise ApiError("Некорректный JSON") from error
        if not isinstance(payload, dict):
            raise ApiError("Ожидается JSON-объект")
        return payload

    def respond_to(self, action) -> None:
        try:
            action()
        except ApiError as error:
            self.send_json({"error": str(error)}, error.status)
        except ValueError as error:
            self.send_json({"error": str(error)}, HTTPStatus.BAD_REQUEST)
        except Exception:
            LOGGER.exception("Unhandled request error")
            self.send_json({"error": "Внутренняя ошибка сервера"},
                           HTTPStatus.INTERNAL_SERVER_ERROR)

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if not path.startswith("/api/"):
            if path == "/":
                self.path = "/index.html"
            return super().do_GET()
        self.respond_to(lambda: self.get_api(path))

    def get_api(self, path: str) -> None:
        if path == "/api/state":
            profile = self.database.read_profile()
            if profile["birth_date"]:
                born = parse_day(profile["birth_date"])
                profile["age"] = age_on_day(born, date.today())
                profile["zodiac"] = zodiac_sign(born)
            else:
                profile.update(age=None, zodiac=None)
            self.send_json({
                "profile": profile,
                "habits": self.database.list_habits(),
                "feedback": self.database.feedback_by_url(),
            })
            return
        if path == "/api/news":
            profile = self.database.read_profile()
            articles = self.news_service.fetch(profile["interests"])
            ranked = rank_articles(
                articles, profile["interests"],
                self.database.feedback_by_url(),
            )
            self.send_json(news_response(ranked))
            return
        if path == "/api/entertainment":
            day = parse_day(self.query_value("day"))
            birth_text = self.database.read_profile()["birth_date"]
            born = parse_day(birth_text) if birth_text else None
            results = {
                kind: daily_text(day, kind, born)
                for kind in ("affirmation", "horoscope")
            }
            results.update({
                kind: self.database.get_entertainment(day.isoformat(), kind)
                for kind in ("tarot", "dice")
            })
            self.send_json(results)
            return
        raise ApiError("Маршрут не найден", HTTPStatus.NOT_FOUND)

    def query_value(self, key: str) -> str:
        from urllib.parse import parse_qs

        values = parse_qs(urlparse(self.path).query).get(key, [])
        if len(values) != 1:
            raise ApiError(f"Укажите параметр {key}")
        return values[0]

    def do_POST(self) -> None:
        self.respond_to(self.post_api)

    def post_api(self) -> None:
        path = urlparse(self.path).path
        data = self.read_json()
        if path == "/api/habits":
            name = data.get("name")
            if not isinstance(name, str) or not 1 <= len(name.strip()) <= 80:
                raise ApiError("Название привычки должно содержать 1–80 символов")
            habit_id = self.database.add_habit(name.strip())
            self.send_json({"id": habit_id, "name": name.strip(),
                            "completed_days": []}, HTTPStatus.CREATED)
            return
        if path == "/api/entertainment":
            day = parse_day(data.get("day"))
            kind = data.get("kind")
            if kind not in ("tarot", "dice"):
                raise ApiError("Выберите карту Таро или кубик")
            result = self.database.get_entertainment(day.isoformat(), kind)
            if result is None:
                result = draw_result(day, kind)
                self.database.save_entertainment(day.isoformat(), kind, result)
            self.send_json({"result": result, "day": day.isoformat(),
                            "kind": kind})
            return
        raise ApiError("Маршрут не найден", HTTPStatus.NOT_FOUND)

    def do_PUT(self) -> None:
        self.respond_to(self.put_api)

    def put_api(self) -> None:
        path = urlparse(self.path).path
        data = self.read_json()
        if path == "/api/profile":
            name, birth_date, interests = validate_profile(data, date.today())
            self.database.save_profile(name, birth_date, interests)
            self.send_json({"saved": True})
            return
        match = COMPLETION_ROUTE.fullmatch(path)
        if match:
            day = parse_day(data.get("day"))
            completed = data.get("completed")
            if not isinstance(completed, bool):
                raise ApiError("Укажите completed: true или false")
            if not self.database.set_completion(
                int(match.group(1)), day.isoformat(), completed
            ):
                raise ApiError("Привычка не найдена", HTTPStatus.NOT_FOUND)
            self.send_json({"saved": True})
            return
        if path == "/api/news/feedback":
            url = data.get("url")
            topic = data.get("topic")
            rating = data.get("rating")
            if (not isinstance(url, str) or
                    urlparse(url).scheme != "https" or len(url) > 2048 or
                    not isinstance(topic, str) or
                    not 1 <= len(topic) <= 40 or
                    type(rating) is not int or rating not in (-1, 1)):
                raise ApiError("Некорректная оценка новости")
            self.database.save_feedback(url, topic, rating)
            self.send_json({"saved": True})
            return
        raise ApiError("Маршрут не найден", HTTPStatus.NOT_FOUND)

    def do_DELETE(self) -> None:
        self.respond_to(self.delete_api)

    def delete_api(self) -> None:
        path = urlparse(self.path).path
        match = HABIT_ROUTE.fullmatch(path)
        if match:
            if not self.database.delete_habit(int(match.group(1))):
                raise ApiError("Привычка не найдена", HTTPStatus.NOT_FOUND)
            self.send_json({"deleted": True})
            return
        if path == "/api/adaptation":
            self.database.reset_feedback()
            self.send_json({"reset": True})
            return
        raise ApiError("Маршрут не найден", HTTPStatus.NOT_FOUND)


def create_server(host: str, port: int, database_path: str) -> ThreadingHTTPServer:
    CalendarHandler.database = CalendarDatabase(database_path)
    CalendarHandler.news_service = NewsService()
    return ThreadingHTTPServer((host, port), CalendarHandler)


def main() -> None:
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO").upper(),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    database_path = os.getenv("DATABASE_PATH", "calendar.db")
    server = create_server(host, port, database_path)
    LOGGER.info("Calendar listening on %s:%s", host, port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        LOGGER.info("Shutting down")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
