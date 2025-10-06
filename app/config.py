"""
Configuration settings for StudyAssist.
"""

import logging
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

from .constants import ALLOWED_EXTENSIONS, MAX_UPLOAD_SIZE_MB


class Settings(BaseSettings):
    """Application settings."""

    # Directories for uploads, outputs, models, and jobs
    upload_dir: Path = Path("uploads")
    outputs_dir: Path = Path("outputs")
    models_dir: Path = Path("models")
    jobs_dir: Path = Path("jobs")

    # Path to Hugging Face Transformers model (local directory)
    llm_model_path: Path = Path("models/Llama-3.2-3B-Instruct")

    # Other configuration
    allowed_extensions: tuple = ALLOWED_EXTENSIONS
    max_upload_size_mb: int = MAX_UPLOAD_SIZE_MB

    # Logging
    log_level: str = "INFO"
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    model_config = SettingsConfigDict(env_file=".env")


# Create a singleton settings object
settings = Settings()


def setup_logging():
    """Set up logging configuration."""
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper()),
        format=settings.log_format,
    )


# Initialize logging
setup_logging()
