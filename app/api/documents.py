"""API routes for document management."""

import json
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from fastapi.responses import JSONResponse, Response

from app.core.config import settings
from app.core.vector_store import get_vector_store
from app.models.schemas import (
    CollectionInfo,
    CollectionsResponse,
    DocumentInfo,
    DocumentListResponse,
    UploadResponse,
)
from app.services import extract_text, get_rag_engine

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.post("/upload", response_model=UploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    title: str | None = Form(None),
    tags: str | None = Form(None),
    collection: str | None = Form(None),
) -> UploadResponse:
    """
    Upload and process a document.

    Supported formats: PDF, TXT, Markdown
    Tags: comma-separated string (e.g., "python,tutorial,ml")
    """
    # Validate file type
    filename = file.filename or "unknown"
    ext = Path(filename).suffix.lower()

    if ext not in {".pdf", ".txt", ".md", ".markdown"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type: {ext}. Supported: .pdf, .txt, .md",
        )

    # Generate title if not provided
    doc_title = title or Path(filename).stem

    # Parse tags
    tag_list = []
    if tags:
        tag_list = [t.strip() for t in tags.split(',') if t.strip()]

    # Save file
    upload_dir = settings.get_upload_dir()
    file_id = str(uuid.uuid4())
    saved_path = upload_dir / f"{file_id}_{filename}"

    content = await file.read()
    saved_path.write_bytes(content)
    file_size = len(content)

    logger.info(f"Saved uploaded file: {saved_path} ({file_size} bytes)")

    try:
        # Extract text
        text = extract_text(saved_path)

        if not text or not text.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not extract any text from the document",
            )

        # Process with RAG engine
        rag = get_rag_engine()
        chunks_created = rag.add_document(
            title=doc_title,
            content=text,
            metadata={
                "filename": filename, 
                "file_size": file_size,
                "tags": tag_list,
                "collection": collection,
            },
        )

        doc_info = DocumentInfo(
            id=file_id,
            title=doc_title,
            filename=filename,
            file_size=file_size,
            chunk_count=chunks_created,
            uploaded_at=__import__("datetime").datetime.now(
                __import__("datetime").timezone.utc
            ),
            tags=tag_list,
            collection=collection,
        )

        return UploadResponse(
            success=True,
            message=f"Document '{doc_title}' processed successfully",
            document=doc_info,
            chunks_created=chunks_created,
        )

    except HTTPException:
        # Clean up on error
        if saved_path.exists():
            saved_path.unlink()
        raise
    except Exception as e:
        logger.error(f"Failed to process document: {e}")
        if saved_path.exists():
            saved_path.unlink()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process document: {str(e)}",
        )


@router.get("", response_model=DocumentListResponse)
async def list_documents() -> DocumentListResponse:
    """List all uploaded documents."""
    # This would require maintaining a document index
    # For now, return empty list - could be enhanced with a DB
    return DocumentListResponse(total=0, documents=[])


@router.get("/collections", response_model=CollectionsResponse)
async def list_collections() -> CollectionsResponse:
    """List all collections with document counts."""
    vs = get_vector_store()
    collections = vs.list_collections()
    return CollectionsResponse(
        collections=[
            CollectionInfo(name=c["name"], documents=c["documents"])
            for c in collections
        ]
    )


@router.get("/export")
async def export_documents(format: str = "json") -> Response:
    """Export the whole knowledge base as JSON or Markdown.

    Rebuilds documents from stored chunks (sorted by chunk_index). Chunks that
    share a title are merged — title is the document identity everywhere else.
    """
    data = get_vector_store().get_all_documents()
    ids = data.get("ids") or []
    texts = data.get("documents") or []
    metas = data.get("metadatas") or []

    grouped: dict[str, dict] = {}
    for i in range(len(ids)):
        meta = metas[i] or {}
        title = meta.get("title") or "untitled"
        entry = grouped.setdefault(
            title,
            {
                "title": title,
                "tags": [t for t in str(meta.get("tags", "")).split(",") if t],
                "collection": meta.get("collection"),
                "chunks": [],
            },
        )
        if meta.get("collection") and not entry["collection"]:
            entry["collection"] = meta.get("collection")
        entry["chunks"].append((int(meta.get("chunk_index", 0)), texts[i] or ""))

    documents = []
    for entry in grouped.values():
        entry["chunks"].sort(key=lambda c: c[0])
        documents.append(
            {
                "title": entry["title"],
                "tags": entry["tags"],
                "collection": entry["collection"],
                "content": "\n".join(c[1] for c in entry["chunks"]),
            }
        )
    documents.sort(key=lambda d: d["title"])

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M")

    if format == "markdown":
        parts = [f"# KnowledgeVault export ({stamp})\n"]
        for doc in documents:
            meta_bits = []
            if doc["collection"]:
                meta_bits.append(f"Collection: {doc['collection']}")
            if doc["tags"]:
                meta_bits.append("Tags: " + ", ".join(doc["tags"]))
            parts.append(f"\n## {doc['title']}\n")
            if meta_bits:
                parts.append(f"*{' · '.join(meta_bits)}*\n")
            parts.append(doc["content"] + "\n")
        return Response(
            content="\n".join(parts),
            media_type="text/markdown; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="knowledgevault-{stamp}.md"'
            },
        )

    payload = {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "documents": documents,
    }
    return Response(
        content=json.dumps(payload, indent=2, ensure_ascii=False),
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="knowledgevault-{stamp}.json"'
        },
    )


@router.get("/{doc_id}", response_model=DocumentInfo)
async def get_document(doc_id: str) -> DocumentInfo:
    """Get document info by ID."""
    # TODO: Implement document lookup
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Document not found",
    )


@router.delete("/{doc_id}")
async def delete_document(doc_id: str) -> JSONResponse:
    """Delete a document."""
    # TODO: Implement document deletion (from vector store + file)
    return JSONResponse(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        content={"message": "Delete not yet implemented"},
    )