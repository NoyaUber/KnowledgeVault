"""FastAPI application entry point for KnowledgeVault."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.documents import router as documents_router
from app.api.integrations import router as integrations_router
from app.api.search import router as search_router
from app.core.config import settings
from app.core.vector_store import get_vector_store
from app.models.schemas import HealthResponse, StatsResponse

# Configure logging
logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan - initialize resources on startup."""
    logger.info("Starting KnowledgeVault...")
    # Initialize vector store (load embeddings model)
    try:
        vector_store = get_vector_store()
        logger.info(
            f"Vector store ready with {vector_store.count()} chunks"
        )
    except Exception as e:
        logger.error(f"Failed to initialize vector store: {e}")

    yield

    logger.info("Shutting down KnowledgeVault...")


app = FastAPI(
    title="KnowledgeVault",
    description="Local-first RAG Knowledge Base - private semantic search and chat with your documents",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware for frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO: Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(documents_router)
app.include_router(search_router)
app.include_router(integrations_router)


@app.get("/", response_model=dict)
async def root() -> dict:
    """Root endpoint with API info."""
    return {
        "name": "KnowledgeVault",
        "version": "0.1.0",
        "description": "Local-first RAG Knowledge Base",
        "docs": "/docs",
        "endpoints": {
            "health": "/api/health",
            "stats": "/api/stats",
            "upload": "/api/documents/upload",
            "search": "/api/search",
            "chat": "/api/search/chat",
        },
    }


@app.get("/api/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Health check endpoint."""
    try:
        count = get_vector_store().count()
    except Exception:
        count = 0

    return HealthResponse(
        status="healthy",
        version="0.1.0",
        documents_count=count,
        embedding_model=settings.embedding_model,
    )


@app.get("/api/stats", response_model=StatsResponse)
async def stats() -> StatsResponse:
    """Get statistics about the knowledge base."""
    try:
        count = get_vector_store().count()
    except Exception:
        count = 0

    return StatsResponse(
        total_documents=0,  # TODO: track document count
        total_chunks=count,
        embedding_model=settings.embedding_model,
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )