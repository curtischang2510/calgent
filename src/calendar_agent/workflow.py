from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol

from calendar_agent.config import AppConfig
from calendar_agent.google_calendar import CalendarWriter
from calendar_agent.models import CreatedEvent, ParsedEvent
from calendar_agent.timezones import system_timezone
from calendar_agent.validation import validate_event


class EventParser(Protocol):
    def parse(self, text: str, *, now_date: date, system_timezone: str) -> ParsedEvent: ...


@dataclass(frozen=True)
class WorkflowResult:
    event: ParsedEvent
    created_event: CreatedEvent | None
    status: str


def prepare_event(text: str, parser: EventParser, *, now: datetime | None = None) -> ParsedEvent:
    current = now or datetime.now().astimezone()
    timezone = system_timezone()
    parsed = parser.parse(text, now_date=current.date(), system_timezone=timezone)
    return validate_event(parsed, now=current)


def run_workflow(
    text: str,
    parser: EventParser,
    writer: CalendarWriter,
    *,
    confirm: bool,
    confirmed: bool,
    dry_run: bool,
    now: datetime | None = None,
    config: AppConfig | None = None,
) -> WorkflowResult:
    del config
    event = prepare_event(text, parser, now=now)

    if event.needs_clarification:
        return WorkflowResult(event=event, created_event=None, status="needs_clarification")

    if confirm and not confirmed:
        return WorkflowResult(event=event, created_event=None, status="needs_confirmation")

    if dry_run:
        return WorkflowResult(event=event, created_event=None, status="dry_run")

    created = writer.create_event(event)
    return WorkflowResult(event=event, created_event=created, status="created")
