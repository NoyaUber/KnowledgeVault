"""API routes for search and chat."""

import logging

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.models.schemas import (
    ChatRequest,
    ChatResponse,
    ChatSource,
    SearchRequest,
    SearchResponse,
    SearchResult,
)
from app.services.rag_engine import get_rag_engine, SearchContext
from app.core.embeddings import get_query_embedding

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/search", tags=["search"])


@router.post("", response_model=SearchResponse)
async def search_documents(request: SearchRequest) -> SearchResponse:
    """Search for relevant document chunks."""
    try:
        rag_engine = get_rag_engine()
        search_context = rag_engine.search(request)

        # Convert to response models
        results = [
            SearchResult(
                chunk_id=r.chunk_id,
                content=r.content,
                metadata=r.metadata,
                score=r.score,
                document_title=r.document_title,
            )
            for r in search_context.chunks
        ]

        return SearchResponse(
            query=request.query,
            results=results,
            total=len(results),
        )

    except Exception as e:
        logger.error(f"Search failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Search failed: {str(e)}",
        )


@router.post("/chat", response_model=ChatResponse)
async def chat_with_documents(request: ChatRequest) -> ChatResponse:
    """Chat with documents using RAG."""
    try:
        rag_engine = get_rag_engine()

        # Search for relevant context
        from app.models.schemas import SearchRequest

        search_result = rag_engine.search(SearchRequest(query=request.question))
        context: SearchContext = search_result  # type: ignore

        # Generate answer
        answer = rag_engine.generate_answer(
            question=request.question,
            context=context,
            use_llm=request.use_llm,
        )

        # Get sources
        sources = [
            ChatSource(
                chunk_id=source.chunk_id,
                content=source.content,
                document_title=source.document_title,
            )
            for source in context.chunks
        ]

        return ChatResponse(
            question=request.question,
            answer=answer,
            sources=sources,
            model_used=(
                settings.ollama_model if request.use_llm else "extractive"
            ),
        )

    except Exception as e:
        logger.error(f"Chat failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Chat failed: {str(e)}",
        )