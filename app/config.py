
from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path
from typing import Optional, List

BASE_DIR = Path(__file__).resolve().parent.parent

class Settings(BaseSettings):
    app_name: str 
    app_version: str 
    environment: str
    debug: bool = True
    secret_key: str 
    api_prefix: str 
   

    postgres_user: str 
    postgres_password: str
    postgres_host: str 
    postgres_port: int
    postgres_db: str 
    database_url: str

    redis_host: str 
    redis_port: int
    redis_db: int
    redis_url: str
    redis_url_broker: str
    redis_url_backend: str
    redis_password: Optional[str] = None

    reports_dir: Path = BASE_DIR / "reports"
    log_level: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        validate_default=True,
    )

# Singleton pattern for caching
from functools import lru_cache

@lru_cache()
def get_settings() -> Settings:
    return Settings()

settings = get_settings()
