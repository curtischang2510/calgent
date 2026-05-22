from datetime import date

from calendar_agent.models import Frequency, Recurrence
from calendar_agent.recurrence import recurrence_to_rrule


def test_yearly_recurrence_to_rrule() -> None:
    recurrence = Recurrence(frequency=Frequency.yearly)

    assert recurrence_to_rrule(recurrence) == ["RRULE:FREQ=YEARLY"]


def test_weekly_recurrence_with_days_and_end_date() -> None:
    recurrence = Recurrence(
        frequency=Frequency.weekly,
        days_of_week=["monday", "wednesday"],
        end_date=date(2026, 8, 31),
    )

    assert recurrence_to_rrule(recurrence) == [
        "RRULE:FREQ=WEEKLY;BYDAY=MO,WE;UNTIL=20260831T235959Z"
    ]
