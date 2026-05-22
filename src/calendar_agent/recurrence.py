from __future__ import annotations

from datetime import date

from calendar_agent.models import Frequency, Recurrence


DAY_TO_RRULE = {
    "monday": "MO",
    "mon": "MO",
    "tuesday": "TU",
    "tue": "TU",
    "wednesday": "WE",
    "wed": "WE",
    "thursday": "TH",
    "thu": "TH",
    "friday": "FR",
    "fri": "FR",
    "saturday": "SA",
    "sat": "SA",
    "sunday": "SU",
    "sun": "SU",
}

FREQUENCY_TO_RRULE = {
    Frequency.daily: "DAILY",
    Frequency.weekly: "WEEKLY",
    Frequency.monthly: "MONTHLY",
    Frequency.yearly: "YEARLY",
}


def recurrence_to_rrule(recurrence: Recurrence) -> list[str]:
    if recurrence.frequency is Frequency.none:
        return []

    parts = [f"FREQ={FREQUENCY_TO_RRULE[recurrence.frequency]}"]
    if recurrence.interval != 1:
        parts.append(f"INTERVAL={recurrence.interval}")

    days = [DAY_TO_RRULE[day] for day in recurrence.days_of_week if day in DAY_TO_RRULE]
    if days:
        parts.append(f"BYDAY={','.join(days)}")

    if recurrence.end_date:
        parts.append(f"UNTIL={_until_value(recurrence.end_date)}")

    return [f"RRULE:{';'.join(parts)}"]


def _until_value(value: date) -> str:
    # Google Calendar accepts RFC5545 RRULE lines. For date-only recurrence ends,
    # use an inclusive UTC date boundary at the end of the local day.
    return value.strftime("%Y%m%dT235959Z")
