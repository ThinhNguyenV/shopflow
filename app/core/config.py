from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Shopflow"
    database_url: str = "postgresql+psycopg://shopflow:shopflow@localhost:5432/shopflow"
    redis_url: str = "redis://localhost:6379/0"
    auth_secret_key: str = "change-me-in-production"
    access_token_expire_minutes: int = 30

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
