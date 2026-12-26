import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    app_env: str
    log_level: str
    openrouter_api_key: str | None
    openrouter_model: str | None
    openrouter_base_url: str
    openrouter_timeout: float
    tavily_api_key: str | None
    supabase_url: str | None
    supabase_service_role_key: str | None
    rubika_token: str | None
    webhook_secret: str | None
    rubika_setup_secret: str | None
    nano_owner_rubika_id: str | None
    base_url: str | None
    max_history_messages: int
    max_output_tokens: int
    memory_retention_days: int

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            app_env=os.getenv("APP_ENV", "development"),
            log_level=os.getenv("LOG_LEVEL", "INFO"),
            openrouter_api_key=os.getenv("OPENROUTER_API_KEY"),
            openrouter_model=os.getenv("OPENROUTER_MODEL"),
            openrouter_base_url=os.getenv(
                "OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"
            ).rstrip("/"),
            openrouter_timeout=float(os.getenv("OPENROUTER_TIMEOUT", "45")),
            tavily_api_key=os.getenv("TAVILY_API_KEY") or None,
            supabase_url=os.getenv("SUPABASE_URL", "").rstrip("/") or None,
            supabase_service_role_key=os.getenv("SUPABASE_SERVICE_ROLE_KEY"),
            rubika_token=os.getenv("RUBIKA_TOKEN"),
            webhook_secret=os.getenv("WEBHOOK_SECRET"),
            rubika_setup_secret=os.getenv("RUBIKA_SETUP_SECRET"),
            nano_owner_rubika_id=os.getenv("NANO_OWNER_RUBIKA_ID") or None,
            base_url=(os.getenv("BASE_URL") or (f"https://{os.getenv('VERCEL_URL')}" if os.getenv("VERCEL_URL") else "")).rstrip("/") or None,
            max_history_messages=int(os.getenv("MAX_HISTORY_MESSAGES", "12")),
            max_output_tokens=int(os.getenv("MAX_OUTPUT_TOKENS", "1200")),
            memory_retention_days=int(os.getenv("MEMORY_RETENTION_DAYS", "30")),
        )

    @property
    def supabase_configured(self) -> bool:
        return bool(self.supabase_url and self.supabase_service_role_key)

    @property
    def openrouter_configured(self) -> bool:
        return bool(self.openrouter_api_key and self.openrouter_model)

    @property
    def rubika_configured(self) -> bool:
        return bool(self.rubika_token and self.webhook_secret)
