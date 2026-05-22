from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CALENDAR_NAME = "primary"
DEFAULT_DURATION_MINUTES = 60
DEFAULT_MODEL = "gemini-2.5-flash-lite"
DEFAULT_FALLBACK_MODELS = ("gemini-2.0-flash-lite", "gemini-2.0-flash")
DEFAULT_GEMINI_TIMEOUT_SECONDS = 30.0


@dataclass(frozen=True)
class AppConfig:
    calendar_name: str = DEFAULT_CALENDAR_NAME
    credentials_path: Path = PROJECT_ROOT / "credentials.json"
    token_path: Path = PROJECT_ROOT / "token.json"
    model: str = DEFAULT_MODEL
    fallback_models: tuple[str, ...] = DEFAULT_FALLBACK_MODELS
    default_duration_minutes: int = DEFAULT_DURATION_MINUTES
    gemini_timeout_seconds: float = DEFAULT_GEMINI_TIMEOUT_SECONDS


def load_config() -> AppConfig:
    return AppConfig(
        calendar_name=os.environ.get("CALGENT_CALENDAR_NAME", DEFAULT_CALENDAR_NAME),
        model=_env_str("CALGENT_MODEL", DEFAULT_MODEL),
        fallback_models=_env_list("CALGENT_FALLBACK_MODELS", DEFAULT_FALLBACK_MODELS),
        gemini_timeout_seconds=_env_float(
            "CALGENT_GEMINI_TIMEOUT_SECONDS", DEFAULT_GEMINI_TIMEOUT_SECONDS
        ),
    )


def _env_str(name: str, default: str) -> str:
    return os.environ.get(name) or default


def _env_float(name: str, default: float) -> float:
    raw_value = os.environ.get(name)
    if raw_value is None:
        return default
    try:
        return float(raw_value)
    except ValueError:
        return default


def _env_list(name: str, default: tuple[str, ...]) -> tuple[str, ...]:
    raw_value = os.environ.get(name)
    if raw_value is None:
        return default
    values = tuple(value.strip() for value in raw_value.split(",") if value.strip())
    return values or default
