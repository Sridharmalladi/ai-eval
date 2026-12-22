from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str = "sqlite:///./data/ai_eval.db"
    live_api_enabled: bool = False
    openrouter_api_key: SecretStr = SecretStr("")
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    live_model_allowlist: str = ""
    max_output_tokens: int = Field(default=1600, ge=100, le=4000)
    max_answer_tokens: int = Field(default=800, ge=100, le=2000)
