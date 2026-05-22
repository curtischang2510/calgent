from datetime import datetime
from zoneinfo import ZoneInfo

from calendar_agent.models import Frequency, ParsedEvent, Recurrence
from calendar_agent.validation import validate_event


def test_default_one_hour_duration_when_only_start_time() -> None:
    event = ParsedEvent(
        title="lunch with damien",
        start_datetime=datetime(2026, 5, 23, 18, 0),
        timezone="Asia/Singapore",
        original_input="calendar lunch with damien tomorrow 6pm",
    )

    validated = validate_event(
        event, now=datetime(2026, 5, 22, 12, 0, tzinfo=ZoneInfo("Asia/Singapore"))
    )

    assert validated.end_datetime == datetime(2026, 5, 23, 19, 0, tzinfo=ZoneInfo("Asia/Singapore"))
    assert "Applied default 1-hour duration." in validated.confidence_notes


def test_missing_start_time_requests_clarification() -> None:
    event = ParsedEvent(
        title="meeting",
        timezone="Asia/Singapore",
        original_input="calendar meeting",
    )

    validated = validate_event(
        event, now=datetime(2026, 5, 22, 12, 0, tzinfo=ZoneInfo("Asia/Singapore"))
    )

    assert validated.needs_clarification is True
    assert validated.clarification_question == "What date and time should this event start?"


def test_past_event_adds_anomaly() -> None:
    event = ParsedEvent(
        title="old meeting",
        start_datetime=datetime(2026, 5, 21, 9, 0),
        timezone="Asia/Singapore",
        original_input="calendar old meeting yesterday 9am",
    )

    validated = validate_event(
        event, now=datetime(2026, 5, 22, 12, 0, tzinfo=ZoneInfo("Asia/Singapore"))
    )

    assert "Event appears to be in the past." in validated.anomalies


def test_inferred_recurrence_without_explicit_recurrence_forces_clarification() -> None:
    event = ParsedEvent(
        title="Anniversary 30th Janurary with Naomi",
        start_datetime=datetime(2027, 1, 30, 0, 0),
        end_datetime=datetime(2027, 1, 30, 1, 0),
        timezone="Asia/Singapore",
        recurrence=Recurrence(frequency=Frequency.yearly),
        original_input="Anniversary 30th Janurary with Naomi",
    )

    validated = validate_event(
        event, now=datetime(2026, 5, 22, 12, 0, tzinfo=ZoneInfo("Asia/Singapore"))
    )

    assert validated.needs_clarification is True
    assert validated.clarification_question == "Should this be a yearly recurring event?"
    assert validated.recurrence.frequency is Frequency.none
    assert "Gemini inferred recurrence; asking user to confirm." in validated.confidence_notes


def test_monthly_inferred_recurrence_without_explicit_recurrence_forces_clarification() -> None:
    event = ParsedEvent(
        title="Pay bills",
        start_datetime=datetime(2026, 5, 30, 9, 0),
        end_datetime=datetime(2026, 5, 30, 10, 0),
        timezone="Asia/Singapore",
        recurrence=Recurrence(frequency=Frequency.monthly),
        original_input="Pay bills on 30th of month",
    )

    validated = validate_event(
        event, now=datetime(2026, 5, 22, 12, 0, tzinfo=ZoneInfo("Asia/Singapore"))
    )

    assert validated.needs_clarification is True
    assert validated.clarification_question == "Should this be a monthly recurring event?"
    assert validated.recurrence.frequency is Frequency.none


def test_explicit_recurrence_does_not_force_clarification() -> None:
    event = ParsedEvent(
        title="Pay bills",
        start_datetime=datetime(2026, 5, 30, 9, 0),
        end_datetime=datetime(2026, 5, 30, 10, 0),
        timezone="Asia/Singapore",
        recurrence=Recurrence(frequency=Frequency.monthly),
        original_input="Pay bills every month on the 30th",
    )

    validated = validate_event(
        event, now=datetime(2026, 5, 22, 12, 0, tzinfo=ZoneInfo("Asia/Singapore"))
    )

    assert validated.needs_clarification is False
    assert validated.recurrence.frequency is Frequency.monthly
