from app.core.config import Settings


def test_settings_are_unconfigured_without_secrets(monkeypatch):
    for key in (
        "OPENROUTER_API_KEY",
        "OPENROUTER_MODEL",
        "TAVILY_API_KEY",
        "SUPABASE_URL",
        "SUPABASE_SERVICE_ROLE_KEY",
    ):
        monkeypatch.delenv(key, raising=False)

    settings = Settings.from_env()

    assert settings.supabase_configured is False
    assert settings.openrouter_configured is False


def test_settings_detect_configured_services(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setenv("OPENROUTER_MODEL", "test/model")
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co/")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "server-only-test-key")

    settings = Settings.from_env()

    assert settings.supabase_configured is True
    assert settings.openrouter_configured is True
    assert settings.supabase_url == "https://example.supabase.co"


def test_tavily_key_is_optional(monkeypatch):
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)
    assert Settings.from_env().tavily_api_key is None


def test_tavily_key_is_loaded_from_environment(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "test-tavily-key")
    assert Settings.from_env().tavily_api_key == "test-tavily-key"
