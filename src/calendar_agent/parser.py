from __future__ import annotations

from datetime import date, datetime
from time import sleep

from pydantic import BaseModel, Field

from calendar_agent.config import AppConfig
from calendar_agent.conversation import ConversationState
from calendar_agent.models import ColorLabel, Frequency, Importance, ParsedEvent, Recurrence


SYSTEM_PROMPT = """You parse natural-language calendar commands into structured event data.

Rules:
- Return only data matching the schema.
- The user input may start with the word "calendar"; remove it from the event title.
- Preserve meaningful event title details such as people's names and phrases like "with Naomi".
- Resolve relative dates using the provided current date and timezone.
- Use ISO 8601 datetime strings for start_datetime and end_datetime.
- If only a start time is present, set end_datetime to one hour after start_datetime.
- If the user specifies a timezone phrase, put the IANA timezone name in timezone.
- If no timezone is specified, use the provided system timezone.
- Infer importance and color_label simply: exams/interviews are high or critical and red;
  meals/social events are usually normal and blue or green; travel is yellow or green.
- If an anniversary-like event has a month/day but no explicit recurrence, set
  needs_clarification true and ask "Should this be a yearly recurring event?"
- If the prompt includes a clarification question and user answer, use that answer to
  produce the final event. For example, if the user answers yes to yearly recurrence,
  set recurrence.frequency to yearly and needs_clarification to false.
- If important date/time details are missing or ambiguous, set needs_clarification true
  with a targeted clarification question.
- Do not create calendar events. You only parse.
"""


class GeminiRecurrence(BaseModel):
    frequency: Frequency = Frequency.none
    interval: int = Field(default=1, ge=1)
    days_of_week: list[str] = Field(default_factory=list)
    end_date: str | None = None


class GeminiParsedEvent(BaseModel):
    title: str
    start_datetime: str | None = None
    end_datetime: str | None = None
    timezone: str
    is_all_day: bool = False
    recurrence: GeminiRecurrence = Field(default_factory=GeminiRecurrence)
    importance: Importance = Importance.normal
    color_label: ColorLabel = ColorLabel.default
    needs_clarification: bool = False
    clarification_question: str | None = None
    anomalies: list[str] = Field(default_factory=list)
    confidence_notes: list[str] = Field(default_factory=list)
    original_input: str


class GeminiEventParser:
    def __init__(self, config: AppConfig | None = None) -> None:
        self.config = config or AppConfig()

    def parse(self, text: str, *, now_date: date, system_timezone: str) -> ParsedEvent:
        prompt = (
            f"{SYSTEM_PROMPT}\n\n"
            f"Current date: {now_date.isoformat()}\n"
            f"System timezone: {system_timezone}\n"
            f"Calendar command: {text}"
        )
        return self._generate(prompt)

    def parse_conversation(
        self,
        state: ConversationState,
        *,
        now: datetime,
        system_timezone: str,
    ) -> ParsedEvent:
        last_event = _event_snapshot(state.last_event)
        prompt = (
            f"{SYSTEM_PROMPT}\n\n"
            f"Current date: {now.date().isoformat()}\n"
            f"Current time: {now.isoformat()}\n"
            f"System timezone: {system_timezone}\n"
            f"Original calendar command: {state.original_input}\n"
            f"Previous parsed event: {last_event}\n"
            f"Conversation so far:\n{state.transcript()}\n\n"
            "Return the best current structured event. Preserve already-known event details unless "
            "the user explicitly corrected them."
        )
        return self._generate(prompt)

    def _generate(self, prompt: str) -> ParsedEvent:
        try:
            from google import genai
            from google.genai import errors
        except ImportError as exc:
            raise RuntimeError(
                "The google-genai package is not installed. Run `uv sync --extra dev`."
            ) from exc

        client = genai.Client()
        response = None
        errors_seen: list[str] = []
        for model in self._candidate_models():
            for attempt in range(2):
                try:
                    response = client.models.generate_content(
                        model=model,
                        contents=prompt,
                        config={
                            "response_mime_type": "application/json",
                            "response_schema": GeminiParsedEvent,
                        },
                    )
                    break
                except errors.APIError as exc:
                    errors_seen.append(f"{model}: {exc}")
                    if not _is_retryable_error(exc) or attempt == 1:
                        break
                    sleep(1)
                except Exception as exc:
                    errors_seen.append(f"{model}: {exc}")
                    break
            if response is not None:
                break

        if response is None:
            raise RuntimeError("Gemini parser request failed: " + " | ".join(errors_seen))

        try:
            gemini_event = GeminiParsedEvent.model_validate_json(response.text)
        except Exception as exc:
            raise RuntimeError(f"Gemini parser returned invalid structured data: {exc}") from exc

        return _to_parsed_event(gemini_event)

    def _candidate_models(self) -> tuple[str, ...]:
        models = (self.config.model, *self.config.fallback_models)
        seen: set[str] = set()
        ordered: list[str] = []
        for model in models:
            if model not in seen:
                seen.add(model)
                ordered.append(model)
        return tuple(ordered)


def _is_retryable_error(exc: Exception) -> bool:
    text = str(exc).lower()
    return "503" in text or "unavailable" in text or "high demand" in text


def _to_parsed_event(event: GeminiParsedEvent) -> ParsedEvent:
    recurrence_end = _parse_date(event.recurrence.end_date)
    return ParsedEvent(
        title=event.title,
        start_datetime=_parse_datetime(event.start_datetime),
        end_datetime=_parse_datetime(event.end_datetime),
        timezone=event.timezone,
        is_all_day=event.is_all_day,
        recurrence=Recurrence(
            frequency=event.recurrence.frequency,
            interval=event.recurrence.interval,
            days_of_week=event.recurrence.days_of_week,
            end_date=recurrence_end,
        ),
        importance=event.importance,
        color_label=event.color_label,
        needs_clarification=event.needs_clarification,
        clarification_question=event.clarification_question,
        anomalies=event.anomalies,
        confidence_notes=event.confidence_notes,
        original_input=event.original_input,
    )


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    return date.fromisoformat(value)


def _event_snapshot(event: ParsedEvent | None) -> str:
    if event is None:
        return "none"
    return event.model_dump_json()
