"""Clearly labeled daily entertainment, never presented as facts."""

import hashlib
from datetime import date

from backend.profile import zodiac_sign


AFFIRMATIONS = (
    "Сегодня можно двигаться маленькими шагами — они тоже важны.",
    "Вы вправе сделать паузу и вернуться к делу с новыми силами.",
    "Ваши усилия имеют значение, даже если результат пока незаметен.",
    "Один осознанный выбор может улучшить весь день.",
)
HOROSCOPES = (
    "Выберите одно дело, которому уделите спокойное внимание.",
    "Подходящий день, чтобы пересмотреть планы и оставить главное.",
    "Разговор с близким человеком может подарить новую идею.",
    "Найдите время для отдыха между повседневными задачами.",
)
TAROT_CARDS = (
    ("Шут", "Попробуйте посмотреть на привычную задачу по-новому."),
    ("Маг", "Вспомните, какие ресурсы уже есть у вас под рукой."),
    ("Звезда", "Оставьте место надежде и долгосрочным планам."),
    ("Солнце", "Заметьте то, что уже получилось сегодня."),
    ("Умеренность", "Ищите удобный для себя ритм."),
    ("Колесница", "Определите направление следующего небольшого шага."),
)


def daily_index(day: date, label: str, count: int) -> int:
    digest = hashlib.sha256(f"{day.isoformat()}:{label}".encode()).digest()
    return int.from_bytes(digest[:8], "big") % count


def daily_text(day: date, kind: str, birth_date: date | None) -> str:
    if kind == "affirmation":
        return AFFIRMATIONS[daily_index(day, kind, len(AFFIRMATIONS))]
    if kind == "horoscope":
        sign = zodiac_sign(birth_date) if birth_date else "Для всех знаков"
        message = HOROSCOPES[daily_index(day, sign, len(HOROSCOPES))]
        return f"{sign}: {message}"
    raise ValueError("Неизвестный вид развлечения")


def draw_result(day: date, kind: str) -> str:
    if kind == "tarot":
        card, meaning = TAROT_CARDS[
            daily_index(day, kind, len(TAROT_CARDS))
        ]
        return f"{card} — {meaning}"
    if kind == "dice":
        return str(daily_index(day, kind, 6) + 1)
    raise ValueError("Неизвестный вид развлечения")
