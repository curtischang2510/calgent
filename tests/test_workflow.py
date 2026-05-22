from datetime import date, datetime
from zoneinfo import ZoneInfo

from calendar_agent.google_calendar import FakeCalendarWriter
from calendar_agent.models import ParsedEvent
from calendar_agent.workflow import run_workflow


class StubParser:
    def __init__(self, event: ParsedEvent) -> None:
        self.event = event

    def parse(self, text: str, *, now_date: date, system_timezone: str) -> ParsedEvent:
        return self.event


def test_workflow_needs_confirmation_before_write() -> None:
    event = ParsedEvent(
        title="lunch with damien",
        start_datetime=datetime(2026, 5, 23, 18, 0),
        timezone="Asia/Singapore",
        original_input="calendar lunch with damien tomorrow 6pm",
    )
    writer = FakeCalendarWriter()

    result = run_workflow(
        "calendar lunch with damien tomorrow 6pm",
        StubParser(event),
        writer,
        confirm=True,
        confirmed=False,
        dry_run=False,
        now=datetime(2026, 5, 22, 12, 0, tzinfo=ZoneInfo("Asia/Singapore")),
    )

    assert result.status == "needs_confirmation"
    assert writer.created_payloads == []


def test_workflow_writes_after_confirmation() -> None:
    event = ParsedEvent(
        title="lunch with damien",
        start_datetime=datetime(2026, 5, 23, 18, 0),
        timezone="Asia/Singapore",
        original_input="calendar lunch with damien tomorrow 6pm",
    )
    writer = FakeCalendarWriter()

    result = run_workflow(
        "calendar lunch with damien tomorrow 6pm",
        StubParser(event),
        writer,
        confirm=True,
        confirmed=True,
        dry_run=False,
        now=datetime(2026, 5, 22, 12, 0, tzinfo=ZoneInfo("Asia/Singapore")),
    )

    assert result.status == "created"
    assert len(writer.created_payloads) == 1
