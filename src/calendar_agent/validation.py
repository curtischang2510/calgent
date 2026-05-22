from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from calendar_agent.config import DEFAULT_DURATION_MINUTES
from calendar_agent.models import Frequency, ParsedEvent, Recurrence
from calendar_agent.timezones import resolve_timezone


def validate_event(event: ParsedEvent, *, now: datetime) -> ParsedEvent:
    updates: dict[str, object] = {}
    anomalies = list(event.anomalies)
    confidence_notes = list(event.confidence_notes)

    timezone = resolve_timezone(event.timezone, fallback=_timezone_name(now))
    updates["timezone"] = timezone

    start = _attach_timezone(event.start_datetime, timezone)
    end = _attach_timezone(event.end_datetime, timezone)

    if start and not end and not event.is_all_day:
        end = start + timedelta(minutes=DEFAULT_DURATION_MINUTES)
        confidence_notes.append("Applied default 1-hour duration.")

    if start and end and end <= start:
        anomalies.append("End time is not after start time.")

    if start and start < now.astimezone(ZoneInfo(timezone)):
        anomalies.append("Event appears to be in the past.")

    if not start and not event.is_all_day:
        updates["needs_clarification"] = True
        updates["clarification_question"] = event.clarification_question or (
            "What date and time should this event start?"
        )

    if _should_confirm_inferred_recurrence(event):
        updates["needs_clarification"] = True
        updates["clarification_question"] = (
            f"Should this be a {event.recurrence.frequency.value} recurring event?"
        )
        updates["recurrence"] = Recurrence(frequency=Frequency.none)
        confidence_notes.append("Gemini inferred recurrence; asking user to confirm.")

    updates["start_datetime"] = start
    updates["end_datetime"] = end
    updates["anomalies"] = _dedupe(anomalies)
    updates["confidence_notes"] = _dedupe(confidence_notes)
    return event.model_copy(update=updates)


def _attach_timezone(value: datetime | None, timezone: str) -> datetime | None:
    if value is None:
        return None
    tz = ZoneInfo(timezone)
    if value.tzinfo is None:
        return value.replace(tzinfo=tz)
    return value.astimezone(tz)


def _timezone_name(value: datetime) -> str:
    key = getattr(value.tzinfo, "key", None)
    if key:
        return key
    name = value.tzname()
    if not name:
        return "UTC"
    try:
        ZoneInfo(name)
        return name
    except ZoneInfoNotFoundError:
        return "UTC"


def _dedupe(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        if value not in seen:
            seen.add(value)
            result.append(value)
    return result


def _should_confirm_inferred_recurrence(event: ParsedEvent) -> bool:
    if event.recurrence.frequency is Frequency.none:
        return False

    original = event.original_input.lower()

    explicit_recurrence_words = {
        "recurring",
        "recur",
        "repeat",
        "repeating",
        "yearly",
        "annually",
        "annual",
        "every year",
        "every month",
        "every week",
        "every day",
        "each year",
        "each month",
        "each week",
        "each day",
        "per year",
        "per month",
        "per week",
        "per day",
        "daily",
        "weekly",
        "monthly",
    }
    return not any(word in original for word in explicit_recurrence_words)
