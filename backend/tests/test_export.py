from agentcrash.experiments.export import sanitize


def test_secret_sanitization():
    result = sanitize(
        {
            "api_key": "secret",
            "nested": [{"text": "sk-or-v1-abc123"}],
            "session_token": "session",
        }
    )
    assert result["api_key"] == "[REDACTED]"
    assert "abc123" not in str(result)
    assert result["session_token"] == "[REDACTED]"
