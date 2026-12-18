from datetime import date, time


def check_text(value, name, minimum, maximum):
    value = (value or "").strip()

    if not minimum <= len(value) <= maximum:
        raise ValueError(
            f"{name} — от {minimum} до {maximum} символов"
        )

    return value


def check_event(row):
    title = check_text(row.get("title"), "Название", 3, 150)
    description = check_text(row.get("description"), "Описание", 10, 10000)
    venue_name = check_text(row.get("venue_name"), "Место", 2, 100)
    venue_address = check_text(row.get("venue_address"), "Адрес", 3, 255)

    try:
        event_date = date.fromisoformat(row.get("event_date") or "")
        event_time = time.fromisoformat(row.get("event_time") or "")
    except ValueError:
        raise ValueError("Укажите корректную дату и время")

    if event_date < date.today():
        raise ValueError("Дата мероприятия уже прошла")

    telegram = (row.get("telegram_url") or "").strip()

    if telegram:
        if not telegram.startswith(("https://t.me/", "https://telegram.me/")):
            raise ValueError("Укажите ссылку на Telegram")

        if len(telegram) > 255:
            raise ValueError("Ссылка слишком длинная")

    return {
        "title": title,
        "description": description,
        "event_date": event_date,
        "event_time": event_time,
        "venue_name": venue_name,
        "venue_address": venue_address,
        "telegram_url": telegram or None
    }


def check_email(email):
    if email.count("@") != 1 or " " in email:
        return False

    name, domain = email.split("@")

    return bool(name and "." in domain)