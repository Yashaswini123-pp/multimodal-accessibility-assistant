"""
Backend configuration settings module using Pydantic.
"""
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration settings."""

    # Server Settings
    APP_NAME: str = "Multimodal Accessibility Assistant Backend"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    PORT: int = 8000
    HOST: str = "0.0.0.0"

    # CORS Settings
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    # AI Provider Settings
    AI_PROVIDER_TYPE: str = Field(
        default="offline",
        description="Provider for reasoning: 'offline', 'gemini', 'openai', or 'mock'"
    )
    AI_PROVIDER_API_KEY: str = Field(default="", description="API key if cloud VLM is enabled")
    AI_PROVIDER_BASE_URL: str = Field(default="", description="Base URL for cloud AI endpoint")
    AI_MODEL_NAME: str = Field(default="offline-grounded-v1", description="Model identifier")

    # Safety and Hallucination Prevention
    HALLUCINATION_STRICT_MODE: bool = True
    MIN_CONFIDENCE_THRESHOLD: float = 0.40
    GROUNDING_VERIFICATION_ENABLED: bool = True

    # OCR Settings
    OCR_ENGINE: str = "auto"  # 'auto', 'tesseract', 'fallback'

    # Security & File Upload limits (10MB)
    MAX_IMAGE_SIZE_BYTES: int = 10 * 1024 * 1024
    ALLOWED_IMAGE_TYPES: List[str] = ["image/jpeg", "image/png", "image/webp"]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
