from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent  # SmartGrievanceAI/


class Settings(BaseSettings):
    APP_NAME: str = "SmartGrievance AI"
    APP_ENV: str = "development"
    DEBUG: bool = True

    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'backend' / 'smartgrievance.db').as_posix()}"
    SECRET_KEY: str = "dev-only-change-in-production-smartgrievance-secret-key"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 720

    # Optional external keys (core app works without them)
    HUGGINGFACE_TOKEN: str = ""
    NYC_OPEN_DATA_APP_TOKEN: str = ""
    GOOGLE_TRANSLATE_API_KEY: str = ""

    # ML & Duplicate Detection
    CONFIDENCE_THRESHOLD: float = 0.45
    MARGIN_THRESHOLD: float = 0.10
    DUPLICATE_SIMILARITY_THRESHOLD: float = 0.78
    DUPLICATE_TIME_WINDOW_DAYS: int = 14

    # SLA (hours)
    SLA_HIGH_HOURS: int = 24
    SLA_MEDIUM_HOURS: int = 72
    SLA_LOW_HOURS: int = 168

    MAX_UPLOAD_SIZE_MB: int = 5
    UPLOAD_DIR: str = str(BASE_DIR / "backend" / "uploads")
    MODELS_DIR: str = str(BASE_DIR / "models")
    REPORTS_DIR: str = str(BASE_DIR / "reports")

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
