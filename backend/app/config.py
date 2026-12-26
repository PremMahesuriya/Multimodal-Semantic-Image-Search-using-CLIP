from pathlib import Path
from typing import Literal
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parent.parent
# Found by location, not by the folder the server was started from. backend/.env wins over the root one.
ENV_FILE = next((f for f in (BACKEND_DIR / ".env", BACKEND_DIR.parent / ".env") if f.is_file()), None)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Required: Folder containing original images
    LIBRARY_DIR: Path = BACKEND_DIR / "data" / "library"

    # Directory for SQLite DB and generated thumbnails
    DATA_DIR: Path = BACKEND_DIR / "data"

    # OpenCLIP model checkpoint configurations
    MODEL_NAME: str = "ViT-B-32"
    PRETRAINED: str = "laion2b_s34b_b79k"

    # Execution device: cuda (NVIDIA GPU), cpu, or mps
    DEVICE: Literal["cpu", "cuda", "mps"] = "cuda"

    # Vector index backend: 'faiss' or 'numpy'
    INDEX_BACKEND: Literal["numpy", "faiss"] = "faiss"

    # Ingestion batch size for embedding
    BATCH_SIZE: int = 32

    # Maximum edge size for generated thumbnails in pixels
    THUMB_MAX_EDGE: int = 512

    # Maximum number of search results
    MAX_K: int = 100

    # Optional score threshold (calibrated from evaluation)
    SCORE_THRESHOLD: float | None = None

    # Logging level
    LOG_LEVEL: str = "INFO"

    @field_validator("LIBRARY_DIR", "DATA_DIR")
    @classmethod
    def resolve_from_env_file(cls, value: Path) -> Path:
        """Reads relative paths from the folder of the .env file they are written in."""
        return ((ENV_FILE.parent if ENV_FILE else BACKEND_DIR) / value).resolve()

    @property
    def model_id(self) -> str:
        return f"{self.MODEL_NAME}:{self.PRETRAINED}"

    @property
    def db_path(self) -> Path:
        return self.DATA_DIR / "app.db"

    @property
    def thumbs_dir(self) -> Path:
        return self.DATA_DIR / "thumbs"


settings = Settings()
