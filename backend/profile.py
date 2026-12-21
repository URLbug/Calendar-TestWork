"""Profile validation and date-based facts."""

from datetime import date


ZODIAC = (
    ((1, 20), "Водолей"), ((2, 19), "Рыбы"),
    ((3, 21), "Овен"), ((4, 20), "Телец"),
    ((5, 21), "Близнецы"), ((6, 21), "Рак"),
    ((7, 23), "Лев"), ((8, 23), "Дева"),
    ((9, 23), "Весы"), ((10, 23), "Скорпион"),
    ((11, 22), "Стрелец"), ((12, 22), "Козерог"),
)


def parse_day(value: str) -> date:
    """Accept ISO dates only, including valid leap days."""
    if not isinstance(value, str) or len(value) != 10:
        raise ValueError("Дата должна быть в формате ГГГГ-ММ-ДД")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as error:
        raise ValueError("Укажите существующую дату") from error
    if parsed.isoformat() != value:
        raise ValueError("Дата должна быть в формате ГГГГ-ММ-ДД")
    return parsed


def age_on_day(birth_date: date, day: date) -> int:
    return day.year - birth_date.year - (
        (day.month, day.day) < (birth_date.month, birth_date.day)
    )


def zodiac_sign(birth_date: date) -> str:
    sign = "Козерог"
    for (month, day), candidate in ZODIAC:
        if (birth_date.month, birth_date.day) >= (month, day):
            sign = candidate
    return sign


def validate_profile(data: dict, today: date) -> tuple[str, str, list[str]]:
    name = data.get("name")
    birth_date_text = data.get("birth_date")
    interests = data.get("interests")
    if not isinstance(name, str) or len(name.strip()) > 80:
        raise ValueError("Имя должно содержать не более 80 символов")
    if not isinstance(birth_date_text, str):
        raise ValueError("Укажите дату рождения")
    birth_date = parse_day(birth_date_text)
    if birth_date > today:
        raise ValueError("Дата рождения не может быть в будущем")
    if birth_date.year < today.year - 120:
        raise ValueError("Проверьте дату рождения")
    if not isinstance(interests, list) or len(interests) > 12:
        raise ValueError("Выберите не более 12 интересов")
    if any(not isinstance(item, str) or not item.strip() or
           len(item) > 40 for item in interests):
        raise ValueError("Некорректный интерес")
    normalized = list(dict.fromkeys(item.strip() for item in interests))
    return name.strip(), birth_date.isoformat(), normalized
