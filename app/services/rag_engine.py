"""RAG (Retrieval-Augmented Generation) engine service."""

import logging
import uuid
from dataclasses import dataclass
from typing import Any

from app.core import get_embeddings, get_query_embedding, get_vector_store
from app.core.config import settings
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

        # ponytail: ChromaDB metadata can't store lists/None, and has no substring
        # filter on string metadata. So tags are stored comma-joined and filtered in
        # Python. Over-fetch by 4x when filtering. Upgrade to a real metadata index
        # (e.g. a documents table) if this knowledge base grows past a few thousand docs.
        fetch_n = request.limit * 4 if (request.tags or request.collection) else request.limit
        results = self.vector_store.search(
            query_embedding=query_embedding,
            n_results=fetch_n,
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

        # Filter by collection in Python
        if request.collection:
            chunks = [
                c for c in chunks
                if str(c.metadata.get("collection", "")) == request.collection
            ]

        # Filter by tags in Python
        if request.tags:
            wanted = set(request.tags)
            chunks = [
                c for c in chunks
                if wanted & set(str(c.metadata.get("tags", "")).split(","))
            ]

        if request.tags or request.collection:
            chunks = chunks[: request.limit]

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

        # Normalize metadata for ChromaDB (no lists/None allowed in metadata values)
        def normalize(meta: dict[str, Any] | None) -> dict[str, Any]:
            out = {}
            if not meta:
                return out
            for k, v in meta.items():
                if v is None:
                    continue
                if isinstance(v, list):
                    out[k] = ",".join(str(x) for x in v)
                else:
                    out[k] = v
            return out

        base_meta = normalize(metadata)

        for chunk in chunks:
            chunk_id = str(uuid.uuid4())
            chunk_ids.append(chunk_id)
            chunk_texts.append(chunk.content)
            meta = {
                "title": title,
                "chunk_index": chunk.index,
                "start_char": chunk.start_char,
                "end_char": chunk.end_char,
                **base_meta,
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
        """Generate answer using an LLM via Ollama."""
        if not context.chunks:
            return (
                "I couldn't find any relevant information in your documents "
                "to answer this question."
            )

        if not settings.ollama_base_url or not settings.ollama_model:
            return (
                "Ollama not configured. Set OLLAMA_BASE_URL and OLLAMA_MODEL "
                "in .env, or use extractive mode (use_llm=false).\n\n"
                f"Relevant excerpts:\n\n{context.combined_text}"
            )

        # Build prompt with context
        system = (
            "You are a helpful assistant that answers questions based ONLY on "
            "the provided context. If the context doesn't contain the answer, "
            "say you don't know. Cite sources inline like [Source: Title]."
        )
        user = (
            f"Context:\n{context.combined_text}\n\n"
            f"Question: {question}\n\n"
            "Answer:"
        )

        import httpx

        try:
            resp = httpx.post(
                f"{settings.ollama_base_url.rstrip('/')}/api/chat",
                json={
                    "model": settings.ollama_model,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                    "stream": False,
                    "options": {"temperature": 0.1, "num_predict": 512},
                },
                timeout=60.0,
            )
            resp.raise_for_status()
            data = resp.json()
            return data.get("message", {}).get("content", "").strip()
        except Exception as e:
            logger.error(f"Ollama request failed: {e}")
            return (
                f"Ollama error: {e}. Falling back to extractive mode.\n\n"
                f"Relevant excerpts:\n\n{context.combined_text}"
            )


def get_rag_engine() -> RAGEngine:
    """Get RAG engine instance."""
    return RAGEngine()