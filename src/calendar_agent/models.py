from __future__ import annotations

from datetime import date, datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Frequency(str, Enum):
    none = "none"
    daily = "daily"
    weekly = "weekly"
    monthly = "monthly"
    yearly = "yearly"


class Importance(str, Enum):
    low = "low"
    normal = "normal"
    high = "high"
    critical = "critical"


class ColorLabel(str, Enum):
    blue = "blue"
    green = "green"
    red = "red"
    yellow = "yellow"
    default = "default"


class Recurrence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    frequency: Frequency = Frequency.none
    interval: int = Field(default=1, ge=1)
    days_of_week: list[str] = Field(default_factory=list)
    end_date: date | None = None

    @field_validator("days_of_week")
    @classmethod
    def normalize_days(cls, value: list[str]) -> list[str]:
        return [day.strip().lower() for day in value if day.strip()]


class ParsedEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str
    start_datetime: datetime | None = None
    end_datetime: datetime | None = None
    timezone: str
    is_all_day: bool = False
    recurrence: Recurrence = Field(default_factory=Recurrence)
    importance: Importance = Importance.normal
    color_label: ColorLabel = ColorLabel.default
    needs_clarification: bool = False
    clarification_question: str | None = None
    anomalies: list[str] = Field(default_factory=list)
    confidence_notes: list[str] = Field(default_factory=list)
    original_input: str

    @field_validator("title")
    @classmethod
    def title_must_not_be_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("title must not be empty")
        return cleaned


class CreatedEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str
    html_link: str | None = None
    calendar_id: str
