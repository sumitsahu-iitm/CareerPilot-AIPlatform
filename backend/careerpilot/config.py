from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="CAREERPILOT_", env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./storage/careerpilot.db"
    storage_dir: Path = Path("./storage")
    max_upload_mb: int = Field(default=15, ge=1, le=100)
    allowed_origins: str = "http://localhost:5173"
    llm_provider: str = "mock"
    llm_model: str = ""
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_temperature: float = Field(default=0.2, ge=0, le=2)
    llm_max_tokens: int = Field(default=4000, ge=1, le=100000)
    embedding_model: str = ""

    @property
    def allowed_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]


settings = Settings()
