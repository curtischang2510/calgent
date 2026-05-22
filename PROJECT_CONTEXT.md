# Project Context

## What This Project Does

Calgent is a terminal-based natural-language calendar CLI. The user types an event description in plain English, including what is happening and when it is happening. The app interprets that input and adds the event to the user's calendar.

Example input:

```text
Lunch with Sam next Friday at 12:30pm
```

Expected behavior:

```text
Created: Lunch with Sam
When: Friday, [resolved date], 12:30 PM
Calendar: Curtis Chang
```

## Why This Project Exists

The project is meant to practice harness engineering. The important part is not only calling a calendar API, but building a reliable agent workflow around a real task:

- accepting natural-language input,
- extracting structured intent,
- validating uncertain details,
- handling recurring events,
- applying metadata such as importance and color,
- and safely writing to a calendar.

## Functional Requirements

1. Clearly detect the date and time of the activity.
2. Allow the user to specify recurring activities.
3. Support recurrence start dates and end dates.
4. Infer relative importance from the activity description.
5. Color code the event according to inferred importance.

## Initial Scope

The first version should focus on a terminal workflow:

```text
User input -> parse event -> validate event -> create calendar event -> show result
```

The project does not need a web UI at the start.

The implementation language should be Python.

## Example Usage

The user should invoke the assistant from the terminal by starting an input with `calendar` followed by the natural-language event description.

Examples:

```text
calendar lunch with damien tomorrow 6pm
```

Expected interpretation:

- title: `lunch with damien`
- date: tomorrow, resolved relative to the system date and timezone
- start time: 6:00 PM
- duration: 1 hour by default
- recurrence: none

```text
calendar CS3210 exam 26th June 2026 3-5pm
```

Expected interpretation:

- title: `CS3210 exam`
- date: June 26, 2026
- start time: 3:00 PM
- end time: 5:00 PM
- importance: high
- color: red
- recurrence: none

```text
calendar anniversary 30th January recurring yearly
```

Expected interpretation:

- title: `anniversary`
- date: January 30
- recurrence: yearly
- confirmation: not required unless another anomaly is detected

```text
calendar anniversary 30th Jan
```

Expected behavior:

Because anniversary-like events are commonly recurring, the terminal should ask a clarification question before creating the event:

```text
Should this be a yearly recurring event?
```

The user should be able to answer yes/no or provide a short natural-language clarification.

## Important Behaviors

### Date And Time Detection

The agent should detect concrete dates and times from natural language. If the date or time is ambiguous, missing, or conflicts with the user's locale/timezone assumptions, the agent should ask for clarification before creating the event.

When the user gives a start time but no end time or duration, the default event duration should be 1 hour.

The agent should assume the user's system timezone for inputs that do not specify a timezone. If the user explicitly provides a timezone, such as "Interview this Thursday at 1pm London time", the agent should use that timezone for the event so the calendar provider can display it correctly in the user's local timezone.

Implementation should determine the system timezone or UTC offset using available system APIs or commands where possible.

### Recurring Activities

The user should be able to describe repeating activities naturally, such as:

```text
Gym every Monday and Wednesday at 7am from June 1 to August 31
```

The agent should parse:

- event title,
- recurrence frequency,
- recurrence days,
- start date,
- end date,
- start time,
- and duration if available.

### Importance And Color Coding

The agent should infer relative importance from the event description and apply a calendar color. This can be model-based for the first version and does not need to be complicated.

The initial importance levels can be:

- `low`
- `normal`
- `high`
- `critical`

The color mapping should be configurable and kept separate from the parser.

Initial examples:

- Interviews and exams should be high priority and red.
- Leisure activities like dinner can be blue or green.
- Travel can be yellow or green.

## Calendar Defaults

- Default calendar: `Curtis Chang`
- Confirmation: only ask for confirmation when there is an anomaly or meaningful uncertainty, such as an event that appears to be in the past.
- Clarification questions can be yes/no or open-ended depending on what information is missing.

## Open Product Questions

- Should the first calendar integration target Google Calendar, Apple Calendar, or support both behind an adapter?
- What exact Google Calendar color IDs or Apple Calendar colors should map to each importance level?
- Should past events always require confirmation, or should some past-looking entries be rejected outright?

## Non-Goals For The First Pass

- Full graphical interface. The first version should have no GUI.
- Complex multi-calendar scheduling.
- Invitee availability checks.
- Automatic email or message parsing.
- Calendar event editing or deletion.
