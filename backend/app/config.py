from pathlib import Path
from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Required: Folder containing original images
    LIBRARY_DIR: Path = (
        Path(__file__).resolve().parent.parent / "data" / "library"
        if not Path("./data/library").exists()
        else Path("./data/library")
    )

    # Directory for SQLite DB and generated thumbnails
    DATA_DIR: Path = (
        Path(__file__).resolve().parent.parent / "data"
        if not Path("./data").exists()
        else Path("./data")
    )

    # OpenCLIP model checkpoint configurations
    MODEL_NAME: str = "ViT-B-16"
    PRETRAINED: str = "openai"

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
