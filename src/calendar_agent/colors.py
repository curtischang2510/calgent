from __future__ import annotations

from calendar_agent.models import ColorLabel, Importance


# Google Calendar event color IDs:
# 5 banana/yellow, 9 blueberry/blue, 10 basil/green, 11 tomato/red.
GOOGLE_EVENT_COLOR_IDS: dict[ColorLabel, str | None] = {
    ColorLabel.default: None,
    ColorLabel.blue: "9",
    ColorLabel.green: "10",
    ColorLabel.yellow: "5",
    ColorLabel.red: "11",
}

IMPORTANCE_COLOR_DEFAULTS: dict[Importance, ColorLabel] = {
    Importance.low: ColorLabel.green,
    Importance.normal: ColorLabel.blue,
    Importance.high: ColorLabel.red,
    Importance.critical: ColorLabel.red,
}


def resolve_color_label(importance: Importance, requested: ColorLabel) -> ColorLabel:
    if requested is not ColorLabel.default:
        return requested
    return IMPORTANCE_COLOR_DEFAULTS[importance]


def google_color_id(color_label: ColorLabel) -> str | None:
    return GOOGLE_EVENT_COLOR_IDS[color_label]
