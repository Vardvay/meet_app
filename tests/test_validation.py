from datetime import date, timedelta
import pytest
from app.validation import check_event


def concert():
    return {
        "title": "  Джаз  ", "description": "Концерт в парке",
        "event_date": (date.today() + timedelta(days=1)).isoformat(),
        "event_time": "19:00", "venue_name": "Парк",
        "venue_address": "Центральная, 5"
    }


def test_trim_title():
    assert check_event(concert())["title"] == "Джаз"


def test_optional_chat():
    assert check_event(concert())["telegram_url"] is None


def test_private_chat():
    row = concert()
    row["telegram_url"] = "https://t.me/+Group_123"
    assert check_event(row)["telegram_url"] == row["telegram_url"]


def test_past_date():
    row = concert()
    row["event_date"] = (date.today() - timedelta(days=1)).isoformat()
    with pytest.raises(ValueError):
        check_event(row)


def test_wrong_time():
    row = concert()
    row["event_time"] = "25:00"
    with pytest.raises(ValueError):
        check_event(row)


def test_wrong_link():
    row = concert()
    row["telegram_url"] = "https://example.com/chat"
    with pytest.raises(ValueError):
        check_event(row)


@pytest.mark.parametrize("field", ["title", "description", "venue_name", "venue_address"])
def test_empty_field(field):
    row = concert()
    row[field] = "   "
    with pytest.raises(ValueError):
        check_event(row)
