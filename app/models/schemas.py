"""Pydantic models for API request/response schemas."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


# ==========================================
# Document Models
# ==========================================


class DocumentChunk(BaseModel):
    """A chunk of a document."""

    id: str
    content: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class DocumentInfo(BaseModel):
    """Information about a document."""

    id: str
    title: str
    filename: str
    file_size: int
    chunk_count: int
    uploaded_at: datetime
    tags: list[str] = Field(default_factory=list)
    collection: str | None = None


class UploadResponse(BaseModel):
    """Response after uploading a document."""

    success: bool
    message: str
    document: DocumentInfo | None = None
    chunks_created: int = 0


class DocumentListResponse(BaseModel):
    """Response for listing documents."""

    total: int
    documents: list[DocumentInfo]
    tags: list[str] = Field(default_factory=list)


# ==========================================
# Search Models
# ==========================================


class SearchRequest(BaseModel):
    """Request to search documents."""

    query: str = Field(..., min_length=1, max_length=1000)
    limit: int = Field(default=5, ge=1, le=50)
    tags: list[str] | None = Field(default=None, description="Filter results to any of these tags")
    collection: str | None = Field(default=None, description="Filter results to this collection")


class CollectionInfo(BaseModel):
    """Collection metadata."""

    name: str
    documents: int


class CollectionsResponse(BaseModel):
    """Response for listing collections."""

    collections: list[CollectionInfo]


class SearchResult(BaseModel):
    """A single search result."""

    chunk_id: str
    content: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    score: float
    document_title: str | None = None


class SearchResponse(BaseModel):
    """Response for search."""

    query: str
    results: list[SearchResult]
    total: int


# ==========================================
# Chat Models
# ==========================================


class ChatRequest(BaseModel):
    """Request to chat with documents (RAG)."""

    question: str = Field(..., min_length=1, max_length=2000)
    n_context: int = Field(default=5, ge=1, le=20)
    use_llm: bool = Field(default=False, description="Use LLM for answer generation")


class ChatSource(BaseModel):
    """A source cited in the chat answer."""

    chunk_id: str
    content: str
    document_title: str | None = None


class ChatResponse(BaseModel):
    """Response for chat (RAG)."""

    question: str
    answer: str
    sources: list[ChatSource]
    model_used: str | None = None


# ==========================================
# Health Models
# ==========================================


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    version: str
    documents_count: int
    embedding_model: str


class StatsResponse(BaseModel):
    """Statistics response."""

    total_documents: int
    total_chunks: int
    embedding_model: str
    chunk_size: int
    chunk_overlap: int


# ==========================================
# Notion Integration Models
# ==========================================


class NotionStatusResponse(BaseModel):
    """Connection status of the Notion integration."""

    configured: bool
    connected: bool
    workspace_name: str | None = None


class NotionPageInfo(BaseModel):
    """A Notion page available for import."""

    id: str
    title: str
    url: str | None = None
    last_edited_time: str | None = None


class NotionPagesResponse(BaseModel):
    """List of importable Notion pages."""

    pages: list[NotionPageInfo]


class NotionImportRequest(BaseModel):
    """Request to import selected Notion pages."""

    page_ids: list[str] = Field(..., min_length=1)
    collection: str | None = None
    tags: list[str] | None = Field(default_factory=lambda: ["notion"])


class NotionImportResult(BaseModel):
    """Result of importing one page."""

    page_id: str
    title: str | None = None
    success: bool
    chunks_created: int = 0
    error: str | None = None


class NotionImportResponse(BaseModel):
    """Result of a Notion import batch."""

    imported: int
    failed: int
    results: list[NotionImportResult]