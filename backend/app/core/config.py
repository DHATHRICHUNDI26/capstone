from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str
    app_env: str = "development"
    debug: bool = False

    db_host: str
    db_port: int = 5432
    db_name: str
    db_user: str
    db_password: str

    jwt_secret_key: str = Field(min_length=32)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=30, gt=0)

    gemini_api_key: str = ""

    # Gemini embedding configuration
    gemini_embedding_model: str = "gemini-embedding-001"
    gemini_embedding_dimensions: int = 768
    gemini_generation_model: str = "gemini-3.5-flash-lite"

    # Document chunking configuration
    document_chunk_size: int = 1000
    document_chunk_overlap: int = 200

    # ChromaDB configuration
    chroma_collection_name: str = "enterprise_documents"
    chroma_persist_directory: str = "./chroma_db"

    file_storage_path: str = str(
        Path(__file__).resolve().parents[2] / "uploads"
    )

    # Optional Langfuse configuration
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = ""

    @model_validator(mode="after")
    def validate_security_settings(self):
        if self.jwt_secret_key != self.jwt_secret_key.strip():
            raise ValueError("JWT secret must not contain surrounding whitespace.")

        if self.jwt_secret_key.lower() in {
            "secret",
            "changeme",
            "your-secret-key",
            "change-this-secret",
        }:
            raise ValueError("JWT secret must not use a placeholder value.")

        if self.jwt_algorithm != "HS256":
            raise ValueError("Only HS256 is supported.")

        if self.app_env.strip().lower() in {"production", "prod"}:
            if self.debug:
                raise ValueError("Debug mode must be disabled in production.")

        return self

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


settings = Settings()