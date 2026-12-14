from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "CredResolve AI Sales Agent"
    app_version: str = "1.0.0"

    # AI Provider Config
    groq_api_key: str = ""
    groq_reasoning_model: str = "llama-3.3-70b-versatile"
    groq_fast_model: str = "llama-3.1-8b-instant"

    ollama_base_url: str = "http://localhost:11434"
    ollama_reasoning_model: str = "llama3.1:8b"
    ollama_fast_model: str = "qwen2.5:3b"
    ollama_embed_model: str = "nomic-embed-text"

    ai_provider_mode: str = "auto"  # auto | groq | ollama | resilient_fallback
    ai_request_timeout_seconds: float = 15.0

    # Database
    database_url: str = "sqlite:///./credresolve_sales.db"

    # Scheduler
    enable_background_scheduler: bool = True
    followup_check_interval_seconds: int = 60
    daily_report_cron_hour: int = 18
    daily_report_cron_minute: int = 0

    # CORS
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]


settings = Settings()
