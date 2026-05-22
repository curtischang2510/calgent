# Calgent

## Project Purpose

This project is a terminal-based calendar CLI. A user types a natural-language description of an activity, including date and time information, and the app parses the request and adds the corresponding event to the user's calendar.

The project is also intended as practice for harness engineering: designing the surrounding workflow, tools, prompts, validation, and feedback loops that make an agent reliable in a constrained task.

## Working Principles

- Write the project in Python unless the user explicitly changes the stack.
- Keep the first version focused on a command-line flow.
- Prefer explicit parsing and validation over silent guessing when event details are ambiguous.
- Ask for confirmation only when the parsed event has an anomaly or meaningful uncertainty.
- Preserve the user's original natural-language input alongside any parsed structured event data.
- Treat calendar writes as high-impact actions: validate date, time, recurrence, and calendar target before creating or updating an event.
- Keep implementation choices simple until the core loop is reliable.

## Core User Flow

1. User enters a natural-language event description in the terminal.
2. Agent extracts structured event details.
3. Agent identifies missing or ambiguous information.
4. Agent optionally asks for clarification or confirmation.
5. Agent creates the event in the user's calendar.
6. Agent reports what was created in plain language.

## Functional Requirements

- Detect the date and time of the activity clearly.
- Support recurring activities.
- Allow the user to specify recurrence start and end dates.
- Infer the relative importance of an activity.
- Color code calendar events based on inferred importance.

## Early Design Notes

- Represent parsed events as structured data before calling any calendar API.
- Include confidence or validation state for date/time extraction.
- Recurrence should be represented explicitly rather than left as free text.
- Importance should start with a small, explainable set of levels such as low, normal, high, and critical.
- Color mapping should be centralized so it can be adjusted without changing parsing logic.
- Use a 1-hour default duration when the user gives a start time but no end time or duration.
- Use the user's system timezone by default, while supporting explicit timezone phrases such as "London time".
- Use Google Calendar's `primary` calendar by default unless the user specifies another calendar.
- Model-based importance inference is acceptable for the first version.

## Suggested Initial Files

- `README.md`: setup instructions and usage examples.
- `pyproject.toml`: Python project metadata, dependencies, and tool configuration.
- `PROJECT_CONTEXT.md`: product intent, requirements, and scope.
- `src/`: application code once implementation begins.
- `tests/`: parser and workflow tests once implementation begins.

## Verification Expectations

When implementation begins, include tests for:

- Single one-off events with explicit dates and times.
- Relative dates such as today, tomorrow, and next Friday.
- Events with missing or ambiguous times.
- Recurring events with start and end dates.
- Importance classification and color mapping.
- Default 1-hour duration when only a start time is provided.
- Timezone handling for system-local input and explicit timezone input.
