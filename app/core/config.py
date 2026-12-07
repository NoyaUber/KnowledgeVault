"""Configuration management for KnowledgeVault."""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Server
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000)
    debug: bool = Field(default=True)

    # ChromaDB
    chroma_persist_dir: str = Field(default="./data/chromadb")

    # Embeddings
    embedding_model: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2"
    )
    chunk_size: int = Field(default=500)
    chunk_overlap: int = Field(default=50)

    # Optional: OpenAI
    openai_api_key: str | None = Field(default=None)

    # Optional: Ollama
    ollama_base_url: str | None = Field(default=None)
    ollama_model: str | None = Field(default=None)

    # Notion integration (OAuth)
    notion_client_id: str | None = Field(default=None)
    notion_client_secret: str | None = Field(default=None)
    notion_redirect_uri: str | None = Field(default=None)

    # Frontend origin (for OAuth redirect back)
    frontend_url: str = Field(default="http://localhost:5173")

    # Paths
    upload_dir: Path = Field(default=Path("./data/uploads"))
    integration_data_dir: Path = Field(default=Path("./data/integrations"))

    def get_upload_dir(self) -> Path:
        """Ensure upload directory exists and return path."""
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        return self.upload_dir


settings = Settings()