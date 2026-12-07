"""Vector store management using ChromaDB."""

import logging
from pathlib import Path
from typing import Any

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.core.config import settings

logger = logging.getLogger(__name__)


class VectorStore:
    """ChromaDB wrapper for vector storage and retrieval."""

    def __init__(self):
        """Initialize ChromaDB client."""
        persist_dir = Path(settings.chroma_persist_dir)
        persist_dir.mkdir(parents=True, exist_ok=True)

        self.client = chromadb.PersistentClient(
            path=str(persist_dir),
            settings=ChromaSettings(
                anonymized_telemetry=False,
                allow_reset=True,
            ),
        )
        logger.info(f"ChromaDB initialized at: {persist_dir}")

        # Create or get the main collection
        # Use cosine distance so similarity = 1 - distance stays in [-1, 1]
        self.collection = self.client.get_or_create_collection(
            name="documents",
            metadata={
                "description": "KnowledgeVault document embeddings",
                "hnsw:space": "cosine",
            },
        )
        logger.info(
            f"Collection 'documents' ready with {self.collection.count()} items"
        )

    def add_documents(
        self,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict[str, Any]] | None = None,
    ) -> None:
        """Add documents to the vector store."""
        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )
        logger.info(f"Added {len(ids)} documents to vector store")

    def search(
        self,
        query_embedding: list[float],
        n_results: int = 5,
        where: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Search for similar documents."""
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where,
            include=["documents", "metadatas", "distances"],
        )
        return results

    def get_all_documents(self) -> dict[str, Any]:
        """Get all documents in the store."""
        return self.collection.get(include=["documents", "metadatas"])

    def list_collections(self) -> list[dict[str, Any]]:
        """Return distinct collections with their document count (by title)."""
        from collections import defaultdict

        data = self.collection.get(include=["metadatas"])
        metas = data.get("metadatas") or []
        groups: dict[str, set[str]] = defaultdict(set)
        for m in metas:
            if not m:
                continue
            coll = m.get("collection")
            if not coll:
                continue
            groups[coll].add(m.get("title") or "untitled")
        return [
            {"name": name, "documents": len(titles)}
            for name, titles in sorted(groups.items())
        ]

    def delete_document(self, doc_id: str) -> None:
        """Delete a document by ID."""
        self.collection.delete(ids=[doc_id])
        logger.info(f"Deleted document: {doc_id}")

    def delete_all(self) -> None:
        """Delete all documents in the collection."""
        self.client.delete_collection("documents")
        self.collection = self.client.get_or_create_collection(
            name="documents",
            metadata={
                "description": "KnowledgeVault document embeddings",
                "hnsw:space": "cosine",
            },
        )
        logger.info("All documents deleted")

    def count(self) -> int:
        """Get the number of documents in the store."""
        return self.collection.count()


# Singleton instance
_vector_store: VectorStore | None = None


def get_vector_store() -> VectorStore:
    """Get or create singleton VectorStore instance."""
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
    return _vector_store