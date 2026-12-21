from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    database_url: str = "sqlite:///./data/agentcrash.db"
    live_api_enabled: bool = False
    openrouter_api_key: SecretStr = SecretStr("")
    max_concurrent_runs: int = Field(default=2, ge=1, le=8)
