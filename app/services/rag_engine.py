"""RAG (Retrieval-Augmented Generation) engine service."""

import logging
import uuid
from dataclasses import dataclass
from typing import Any

from app.core import get_embeddings, get_query_embedding, get_vector_store
from app.models.schemas import ChatResponse, ChatSource, SearchRequest, SearchResult
from app.services.chunker import chunk_text

logger = logging.getLogger(__name__)


@dataclass
class SearchContext:
    """Context retrieved for RAG."""

    chunks: list[SearchResult]
    combined_text: str


class RAGEngine:
    """Handles RAG query processing."""

    def __init__(self):
        self.vector_store = get_vector_store()

    def search(self, request: SearchRequest) -> SearchContext:
        """Search for relevant document chunks."""
        # Generate query embedding
        query_embedding = get_query_embedding(request.query)

        # Search vector store
        results = self.vector_store.search(
            query_embedding=query_embedding,
            n_results=request.limit,
        )

        # Parse results
        chunks = []
        if results.get("documents") and results["documents"][0]:
            for i, doc in enumerate(results["documents"][0]):
                metadata = results.get("metadatas", [[]])[0][i] if results.get("metadatas") else {}
                distance = results.get("distances", [[]])[0][i] if results.get("distances") else 0.0

                chunk_id = results.get("ids", [[]])[0][i] if results.get("ids") else f"chunk_{i}"

                chunks.append(
                    SearchResult(
                        chunk_id=chunk_id,
                        content=doc,
                        metadata=metadata,
                        score=1.0 - distance,  # Convert distance to similarity score
                        document_title=metadata.get("title") if metadata else None,
                    )
                )

        combined_text = "\n\n---\n\n".join([c.content for c in chunks])

        return SearchContext(chunks=chunks, combined_text=combined_text)

    def add_document(
        self,
        title: str,
        content: str,
        metadata: dict[str, Any] | None = None,
    ) -> int:
        """Process and add a document to the vector store."""
        # Chunk the text
        chunks = chunk_text(content)

        if not chunks:
            logger.warning("No chunks generated from document")
            return 0

        # Prepare data for vector store
        chunk_ids = []
        chunk_texts = []
        chunk_metadatas = []
        chunk_embeddings = []

        for chunk in chunks:
            chunk_id = str(uuid.uuid4())
            chunk_ids.append(chunk_id)
            chunk_texts.append(chunk.content)
            meta = {
                "title": title,
                "chunk_index": chunk.index,
                "start_char": chunk.start_char,
                "end_char": chunk.end_char,
                **(metadata or {}),
            }
            chunk_metadatas.append(meta)

        # Generate embeddings
        logger.info(f"Generating embeddings for {len(chunk_texts)} chunks...")
        chunk_embeddings = get_embeddings(chunk_texts)

        # Add to vector store
        self.vector_store.add_documents(
            ids=chunk_ids,
            embeddings=chunk_embeddings,
            documents=chunk_texts,
            metadatas=chunk_metadatas,
        )

        logger.info(f"Added {len(chunks)} chunks for document: {title}")
        return len(chunks)

    def generate_answer(
        self,
        question: str,
        context: SearchContext,
        use_llm: bool = False,
    ) -> str:
        """Generate an answer based on retrieved context."""
        if use_llm:
            # TODO: Integrate with LLM (Ollama, OpenAI, etc.)
            return self._generate_with_llm(question, context)

        # Simple extractive answer: return most relevant chunks
        return self._generate_extractive(question, context)

    def _generate_extractive(
        self, question: str, context: SearchContext
    ) -> str:
        """Generate answer by extracting relevant parts."""
        if not context.chunks:
            return (
                "I couldn't find any relevant information in your documents "
                "to answer this question."
            )

        # Return top chunks as answer
        top_chunks = context.chunks[:3]
        parts = []
        for i, chunk in enumerate(top_chunks):
            source = f"[Source: {chunk.document_title or 'Unknown'}]"
            parts.append(f"**Excerpt {i+1}** {source}\n{chunk.content}")

        answer = "\n\n".join(parts)
        answer += (
            f"\n\n---\n*Found {len(context.chunks)} relevant chunk(s). "
            f"Top {len(top_chunks)} shown above.*"
        )
        return answer

    def _generate_with_llm(
        self, question: str, context: SearchContext
    ) -> str:
        """Generate answer using an LLM (placeholder)."""
        # TODO: Implement with Ollama/OpenAI
        return (
            f"LLM integration not yet implemented. "
            f"Here are the relevant excerpts:\n\n{context.combined_text}"
        )


def get_rag_engine() -> RAGEngine:
    """Get RAG engine instance."""
    return RAGEngine()