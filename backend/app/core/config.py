from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = 'ELEVENQUEST'
    database_url: str = 'sqlite+aiosqlite:///./elevenquest.db'
    cors_origins: str = 'http://localhost:5173'
    dev_api_token: str = 'dev-elevenquest-token'
    app_environment: str = "development"
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from_email: str | None = None
    frontend_base_url: str = "http://localhost:5173"
    pollinations_api_key: str | None = None
    pollinations_image_model: str = "black-forest-labs/flux.1-schnell"
    portrait_batch_size: int = 5
    portrait_request_interval_seconds: float = 3.0
    portrait_batch_pause_seconds: float = 5.0
    exchange_rates_api_url: str = "https://api.frankfurter.app"
    exchange_rates_cache_path: str = "exchange_rates.json"
    exchange_rates_cache_seconds: int = 3600
    admin_bootstrap_token: str | None = None

    model_config = SettingsConfigDict(env_file='.env', extra='ignore')


settings = Settings()
