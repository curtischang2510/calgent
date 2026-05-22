from __future__ import annotations

import os
import subprocess
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


KNOWN_TIMEZONE_ALIASES = {
    "london": "Europe/London",
    "london time": "Europe/London",
    "singapore": "Asia/Singapore",
    "singapore time": "Asia/Singapore",
    "new york": "America/New_York",
    "new york time": "America/New_York",
    "san francisco": "America/Los_Angeles",
    "san francisco time": "America/Los_Angeles",
    "los angeles": "America/Los_Angeles",
    "los angeles time": "America/Los_Angeles",
    "utc": "UTC",
}


def system_timezone() -> str:
    if tz := os.environ.get("TZ"):
        return tz

    try:
        output = subprocess.run(
            ["systemsetup", "-gettimezone"],
            check=False,
            capture_output=True,
            text=True,
            timeout=2,
        )
        if "Time Zone:" in output.stdout:
            timezone = output.stdout.split("Time Zone:", 1)[1].strip()
            if timezone:
                return timezone
    except (OSError, subprocess.SubprocessError):
        pass

    tzinfo = datetime.now().astimezone().tzinfo
    return getattr(tzinfo, "key", None) or datetime.now().astimezone().tzname() or "UTC"


def resolve_timezone(value: str | None, fallback: str | None = None) -> str:
    if not value:
        return fallback or system_timezone()

    normalized = value.strip()
    alias = KNOWN_TIMEZONE_ALIASES.get(normalized.lower())
    candidate = alias or normalized

    try:
        ZoneInfo(candidate)
        return candidate
    except ZoneInfoNotFoundError:
        return fallback or system_timezone()
