"""Application configuration loaded from environment variables."""

import os
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent
_mpl_dir = PROJECT_ROOT / "models" / "mpl_cache"
_mpl_dir.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(_mpl_dir))


class Settings(BaseSettings):
    """Runtime settings for the VESTIQ backend."""

    APP_NAME: str = "VESTIQ"
    APP_ENV: str = "development"
    SECRET_KEY: str = "vestiq-dev-secret-key-change-in-production-8f4d2c1b"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 720

    DATABASE_URL: str = f"sqlite:///{(PROJECT_ROOT / 'vestiq.db').as_posix()}"

    UPLOAD_DIR: str = str(PROJECT_ROOT / "uploads")
    GENERATED_DIR: str = str(PROJECT_ROOT / "generated")
    SAMPLE_DATA_DIR: str = str(PROJECT_ROOT / "sample_data")
    MODELS_DIR: str = str(PROJECT_ROOT / "models")

    MAX_UPLOAD_SIZE_MB: int = 10
    ALLOWED_IMAGE_EXTENSIONS: str = "jpg,jpeg,png,webp"

    VTON_PROVIDER: str = "auto"
    FASHION_EMBEDDING_MODEL: str = "patrickjohncyh/fashion-clip"
    ALLOW_MODEL_DOWNLOAD: bool = True

    PHOTOROOM_LIVE_KEY: str = ""
    PHOTOROOM_SANDBOX_KEY: str = ""
    PHOTOROOM_VESTIQ_LIVE_KEY: str = ""
    PHOTOROOM_VESTIQ_SANDBOX_KEY: str = ""
    PHOTOROOM_DEFAULT_MODE: str = "live"

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def upload_path(self) -> Path:
        p = Path(self.UPLOAD_DIR)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def generated_path(self) -> Path:
        p = Path(self.GENERATED_DIR)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def sample_data_path(self) -> Path:
        p = Path(self.SAMPLE_DATA_DIR)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def models_path(self) -> Path:
        p = Path(self.MODELS_DIR)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def allowed_extensions_set(self) -> set[str]:
        return {
            ext.strip().lower().lstrip(".")
            for ext in self.ALLOWED_IMAGE_EXTENSIONS.split(",")
            if ext.strip()
        }

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
