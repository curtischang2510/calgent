from __future__ import annotations

from pathlib import Path
from typing import Any, Protocol

from calendar_agent.colors import google_color_id, resolve_color_label
from calendar_agent.config import AppConfig
from calendar_agent.models import CreatedEvent, ParsedEvent
from calendar_agent.recurrence import recurrence_to_rrule


SCOPES = [
    "https://www.googleapis.com/auth/calendar.events",
    "https://www.googleapis.com/auth/calendar.calendarlist.readonly",
]


class CalendarWriter(Protocol):
    def create_event(self, event: ParsedEvent) -> CreatedEvent: ...


class GoogleCalendarWriter:
    def __init__(self, config: AppConfig | None = None) -> None:
        self.config = config or AppConfig()

    def create_event(self, event: ParsedEvent) -> CreatedEvent:
        service = self._service()
        calendar_id = self._find_calendar_id(service, self.config.calendar_name)
        payload = google_event_payload(event)
        created = service.events().insert(calendarId=calendar_id, body=payload).execute()
        return CreatedEvent(
            event_id=created["id"],
            html_link=created.get("htmlLink"),
            calendar_id=calendar_id,
        )

    def _service(self) -> Any:
        try:
            from google.auth.transport.requests import Request
            from google.oauth2.credentials import Credentials
            from google_auth_oauthlib.flow import InstalledAppFlow
            from googleapiclient.discovery import build
        except ImportError as exc:
            raise RuntimeError(
                'Google Calendar dependencies are not installed. Run `pip install -e ".[dev]"`.'
            ) from exc

        creds = None
        token_path = self.config.token_path
        credentials_path = self.config.credentials_path

        if token_path.exists():
            creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not credentials_path.exists():
                    raise RuntimeError(
                        f"Missing Google OAuth credentials at {credentials_path}. "
                        "Download a desktop OAuth client JSON file and save it there."
                    )
                flow = InstalledAppFlow.from_client_secrets_file(str(credentials_path), SCOPES)
                creds = flow.run_local_server(port=0)

            token_path.write_text(creds.to_json(), encoding="utf-8")

        return build("calendar", "v3", credentials=creds)

    def _find_calendar_id(self, service: Any, calendar_name: str) -> str:
        page_token = None
        visible_names: list[str] = []
        while True:
            response = service.calendarList().list(pageToken=page_token).execute()
            for calendar in response.get("items", []):
                summary = calendar.get("summary")
                if summary:
                    visible_names.append(summary)
                if calendar.get("summary") == calendar_name:
                    return calendar["id"]
                if calendar.get("primary") and calendar_name == "primary":
                    return calendar["id"]
            page_token = response.get("nextPageToken")
            if not page_token:
                break

        if calendar_name == "Curtis Chang":
            return "primary"

        names = ", ".join(sorted(visible_names)) or "none"
        raise RuntimeError(
            f"Could not find a Google Calendar named {calendar_name!r}. Visible calendars: {names}"
        )


def google_event_payload(event: ParsedEvent) -> dict[str, Any]:
    if not event.start_datetime:
        raise ValueError("Cannot build Google event payload without a start_datetime.")

    color_label = resolve_color_label(event.importance, event.color_label)
    color_id = google_color_id(color_label)
    payload: dict[str, Any] = {
        "summary": event.title,
        "description": _description(event),
        "start": _event_time(event.start_datetime, event.timezone),
        "end": _event_time(event.end_datetime, event.timezone),
    }

    recurrence = recurrence_to_rrule(event.recurrence)
    if recurrence:
        payload["recurrence"] = recurrence

    if color_id:
        payload["colorId"] = color_id

    return payload


def _event_time(value: Any, timezone: str) -> dict[str, str]:
    if value is None:
        raise ValueError("Timed events require both start and end datetimes.")
    return {"dateTime": value.isoformat(), "timeZone": timezone}


def _description(event: ParsedEvent) -> str:
    lines = [
        "Created by Calgent.",
        f"Original input: {event.original_input}",
        f"Importance: {event.importance.value}",
    ]
    if event.confidence_notes:
        lines.append("Notes: " + "; ".join(event.confidence_notes))
    if event.anomalies:
        lines.append("Anomalies: " + "; ".join(event.anomalies))
    return "\n".join(lines)


class FakeCalendarWriter:
    def __init__(self) -> None:
        self.created_payloads: list[dict[str, Any]] = []

    def create_event(self, event: ParsedEvent) -> CreatedEvent:
        self.created_payloads.append(google_event_payload(event))
        return CreatedEvent(
            event_id="fake-event-id", html_link=None, calendar_id="fake-calendar-id"
        )


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
