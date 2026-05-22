from __future__ import annotations

import os
import re
from dataclasses import dataclass


GEMINI_KEY_PATTERN = re.compile(r"^[A-Za-z0-9_-]{20,}$")


@dataclass(frozen=True)
class GeminiKeyCheck:
    ok: bool
    message: str


def check_gemini_api_key() -> GeminiKeyCheck:
    value = os.environ.get("GEMINI_API_KEY")
    if value is None:
        return GeminiKeyCheck(False, "GEMINI_API_KEY is missing.")

    stripped = value.strip()
    if not stripped:
        return GeminiKeyCheck(False, "GEMINI_API_KEY is empty.")

    if stripped != value:
        return GeminiKeyCheck(False, "GEMINI_API_KEY has leading or trailing whitespace.")

    if stripped in {"your_key_here", "replace_with_your_gemini_api_key", "..."}:
        return GeminiKeyCheck(False, "GEMINI_API_KEY still looks like a placeholder.")

    if stripped[0] in {"'", '"'} or stripped[-1] in {"'", '"'}:
        return GeminiKeyCheck(False, "GEMINI_API_KEY should not include quote characters.")

    if not GEMINI_KEY_PATTERN.match(stripped):
        return GeminiKeyCheck(False, "GEMINI_API_KEY does not look like a Gemini API key.")

    return GeminiKeyCheck(True, "GEMINI_API_KEY format looks valid.")
