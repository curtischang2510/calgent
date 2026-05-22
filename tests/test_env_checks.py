from calendar_agent.env_checks import check_gemini_api_key


def test_missing_gemini_key(monkeypatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    result = check_gemini_api_key()

    assert result.ok is False
    assert result.message == "GEMINI_API_KEY is missing."


def test_placeholder_gemini_key(monkeypatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "replace_with_your_gemini_api_key")

    result = check_gemini_api_key()

    assert result.ok is False
    assert "placeholder" in result.message


def test_valid_gemini_key_shape(monkeypatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "A" * 39)

    result = check_gemini_api_key()

    assert result.ok is True
    assert result.message == "GEMINI_API_KEY format looks valid."


def test_key_with_quotes_is_invalid(monkeypatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", '"' + "A" * 39 + '"')

    result = check_gemini_api_key()

    assert result.ok is False
    assert "quote" in result.message
