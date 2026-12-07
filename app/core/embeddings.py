"""Core utilities for embedding generation."""

import logging
from typing import Any

from sentence_transformers import SentenceTransformer

from app.core.config import settings

logger = logging.getLogger(__name__)


class EmbeddingsGenerator:
    """Manages sentence transformer embeddings model."""

    _instance: SentenceTransformer | None = None

    @classmethod
    def get_model(cls) -> SentenceTransformer:
        """Get or create singleton embedding model."""
        if cls._instance is None:
            logger.info(
                f"Loading embedding model: {settings.embedding_model}"
            )
            cls._instance = SentenceTransformer(settings.embedding_model)
            logger.info("Embedding model loaded successfully")
        return cls._instance

    @classmethod
    def embed_texts(cls, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for a list of texts."""
        model = cls.get_model()
        embeddings = model.encode(texts, show_progress_bar=False)
        return embeddings.tolist()

    @classmethod
    def embed_query(cls, query: str) -> list[float]:
        """Generate embedding for a single query."""
        return cls.embed_texts([query])[0]


def get_embeddings(texts: list[str]) -> list[list[float]]:
    """Convenience function for embedding text."""
    return EmbeddingsGenerator.embed_texts(texts)


def get_query_embedding(query: str) -> list[float]:
    """Convenience function for embedding a query."""
    return EmbeddingsGenerator.embed_query(query)