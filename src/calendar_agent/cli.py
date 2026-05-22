from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Annotated

import typer
from dotenv import load_dotenv

from calendar_agent.config import AppConfig, load_config
from calendar_agent.conversation import ConversationState
from calendar_agent.env_checks import check_gemini_api_key
from calendar_agent.google_calendar import GoogleCalendarWriter
from calendar_agent.models import Frequency, ParsedEvent, Recurrence
from calendar_agent.parser import GeminiEventParser


app = typer.Typer(add_completion=False, help="Natural-language Google Calendar CLI.")
MAX_CLARIFICATION_ROUNDS = 3


@app.command()
def main(
    event_words: Annotated[
        list[str] | None,
        typer.Argument(help="Natural-language event text."),
    ] = None,
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run", help="Parse and validate without writing to Google Calendar."),
    ] = False,
    yes: Annotated[
        bool,
        typer.Option("--yes", "-y", help="Skip the v1 confirmation prompt."),
    ] = False,
    check_gemini_key: Annotated[
        bool,
        typer.Option(
            "--check-gemini-key",
            help="Validate GEMINI_API_KEY formatting without making an API call.",
        ),
    ] = False,
) -> None:
    load_dotenv(_project_dotenv_path())

    if check_gemini_key:
        result = check_gemini_api_key()
        typer.echo(result.message)
        raise typer.Exit(code=0 if result.ok else 1)

    text = _normalize_input(event_words or [])
    if not text:
        typer.echo('Usage: calgent "lunch with damien tomorrow 6pm"')
        raise typer.Exit(code=2)

    config = load_config()
    parser = GeminiEventParser(config)

    from calendar_agent.timezones import system_timezone
    from calendar_agent.validation import validate_event

    current_timezone = system_timezone()
    event = _parse_with_clarifications(
        parser=parser,
        text=text,
        current_timezone=current_timezone,
        validate_event=validate_event,
    )

    _print_event(event, config)

    if event.needs_clarification:
        typer.echo("")
        typer.echo(event.clarification_question or "Please clarify this event.")
        raise typer.Exit(code=1)

    if dry_run:
        typer.echo("")
        typer.echo("Dry run: no calendar event created.")
        return

    if not yes and not typer.confirm("Create this event?"):
        typer.echo("No event created.")
        return

    writer = GoogleCalendarWriter(config)
    try:
        created = writer.create_event(event)
    except RuntimeError as exc:
        typer.echo(f"Error: {exc}", err=True)
        raise typer.Exit(code=1) from exc

    typer.echo("")
    typer.echo(f"Created event: {created.event_id}")
    if created.html_link:
        typer.echo(created.html_link)


def _normalize_input(words: list[str]) -> str:
    if len(words) == 1:
        text = words[0].strip()
    else:
        text = " ".join(words).strip()
    if text.lower().startswith("calendar "):
        return text[9:].strip()
    if text.lower() == "calendar":
        return ""
    return text


def _project_dotenv_path() -> Path:
    return Path(__file__).resolve().parents[2] / ".env"


def _parse_with_clarifications(
    *,
    parser: GeminiEventParser,
    text: str,
    current_timezone: str,
    validate_event,
) -> ParsedEvent:
    state = ConversationState(original_input=text)
    state.add_user(text)
    last_event: ParsedEvent | None = None

    for round_index in range(MAX_CLARIFICATION_ROUNDS + 1):
        typer.echo("Parsing event with Gemini...")
        now = datetime.now().astimezone()
        try:
            event = parser.parse_conversation(state, now=now, system_timezone=current_timezone)
        except RuntimeError as exc:
            typer.echo(f"Error: {exc}", err=True)
            raise typer.Exit(code=1) from exc

        event = validate_event(event, now=now)
        if not event.timezone:
            event = event.model_copy(update={"timezone": current_timezone})

        last_event = event
        state.last_event = event
        if not event.needs_clarification:
            return event

        question = event.clarification_question or "Please clarify this event."
        state.add_agent(question)
        if round_index >= MAX_CLARIFICATION_ROUNDS:
            return event

        typer.echo("")
        answer = typer.prompt(question)
        state.add_user(answer)
        resolved_event = _resolve_yes_no_clarification(event, text, question, answer)
        if resolved_event:
            return resolved_event

    if last_event is None:
        raise typer.Exit(code=1)
    return last_event


def _resolve_yes_no_clarification(
    event: ParsedEvent,
    original_text: str,
    question: str,
    answer: str,
) -> ParsedEvent | None:
    normalized_answer = answer.strip().lower()
    frequency = _recurrence_frequency_from_question(question)
    if frequency is None:
        return None

    if event.start_datetime is None:
        return None

    if normalized_answer in {"yes", "y", "yeah", "yep", "sure", "true"}:
        event = _preserve_with_phrase(event, original_text)
        return event.model_copy(
            update={
                "needs_clarification": False,
                "clarification_question": None,
                "recurrence": Recurrence(frequency=frequency),
            }
        )

    if normalized_answer in {"no", "n", "nope", "false"}:
        event = _preserve_with_phrase(event, original_text)
        return event.model_copy(
            update={
                "needs_clarification": False,
                "clarification_question": None,
                "recurrence": Recurrence(frequency=Frequency.none),
            }
        )

    return None


def _recurrence_frequency_from_question(question: str) -> Frequency | None:
    normalized = question.lower()
    for frequency in (Frequency.daily, Frequency.weekly, Frequency.monthly, Frequency.yearly):
        if f"{frequency.value} recurring" in normalized:
            return frequency
    return None


def _preserve_with_phrase(event: ParsedEvent, original_text: str) -> ParsedEvent:
    lower_title = event.title.lower()
    lower_text = original_text.lower()
    marker = " with "
    if marker not in lower_text or marker in lower_title:
        return event

    phrase_start = lower_text.index(marker)
    with_phrase = original_text[phrase_start:].strip()
    date_words = {
        "today",
        "tomorrow",
        "recurring",
        "yearly",
        "daily",
        "weekly",
        "monthly",
    }
    words = []
    for word in with_phrase.split():
        if word.lower().strip(",.") in date_words:
            break
        words.append(word)

    if not words:
        return event

    return event.model_copy(update={"title": f"{event.title} {' '.join(words)}"})


def _print_event(event: ParsedEvent, config: AppConfig) -> None:
    typer.echo("Parsed event")
    typer.echo(f"Title: {event.title}")
    typer.echo(f"Calendar: {config.calendar_name}")
    typer.echo(f"Timezone: {event.timezone}")
    typer.echo(f"Start: {event.start_datetime}")
    typer.echo(f"End: {event.end_datetime}")
    typer.echo(f"Recurrence: {event.recurrence.frequency.value}")
    typer.echo(f"Importance: {event.importance.value}")
    typer.echo(f"Color: {event.color_label.value}")

    if event.confidence_notes:
        typer.echo("Notes:")
        for note in event.confidence_notes:
            typer.echo(f"- {note}")

    if event.anomalies:
        typer.echo("Anomalies:")
        for anomaly in event.anomalies:
            typer.echo(f"- {anomaly}")


if __name__ == "__main__":
    app()
