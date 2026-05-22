from datetime import datetime
from zoneinfo import ZoneInfo

from calendar_agent.google_calendar import google_event_payload
from calendar_agent.models import ColorLabel, Frequency, Importance, ParsedEvent, Recurrence


def test_exam_payload_uses_red_color_and_times() -> None:
    event = ParsedEvent(
        title="CS3210 exam",
        start_datetime=datetime(2026, 6, 26, 15, 0, tzinfo=ZoneInfo("Asia/Singapore")),
        end_datetime=datetime(2026, 6, 26, 17, 0, tzinfo=ZoneInfo("Asia/Singapore")),
        timezone="Asia/Singapore",
        importance=Importance.high,
        color_label=ColorLabel.red,
        original_input="calendar CS3210 exam 26th June 2026 3-5pm",
    )

    payload = google_event_payload(event)

    assert payload["summary"] == "CS3210 exam"
    assert payload["colorId"] == "11"
    assert payload["start"]["dateTime"] == "2026-06-26T15:00:00+08:00"
    assert payload["end"]["dateTime"] == "2026-06-26T17:00:00+08:00"


def test_anniversary_payload_has_yearly_recurrence() -> None:
    event = ParsedEvent(
        title="anniversary",
        start_datetime=datetime(2026, 1, 30, 9, 0, tzinfo=ZoneInfo("Asia/Singapore")),
        end_datetime=datetime(2026, 1, 30, 10, 0, tzinfo=ZoneInfo("Asia/Singapore")),
        timezone="Asia/Singapore",
        recurrence=Recurrence(frequency=Frequency.yearly),
        original_input="calendar anniversary 30th January recurring yearly",
    )

    payload = google_event_payload(event)

    assert payload["recurrence"] == ["RRULE:FREQ=YEARLY"]
