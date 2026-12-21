from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Конфигурация приложения строго через переменные окружения / .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://app:app_secret_password@db:5432/customer_portal"
    data_dir: str = "/app/data"
    sentry_dsn: str | None = None


settings = Settings()
