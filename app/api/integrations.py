"""API routes for external integrations (Notion, etc.)."""

import logging
import uuid

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.core.config import settings
from app.models.schemas import (
    NotionImportRequest,
    NotionImportResponse,
    NotionImportResult,
    NotionPagesResponse,
    NotionPageInfo,
    NotionStatusResponse,
)
from app.services import get_rag_engine
from app.services import notion as notion_svc

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/integrations/notion", tags=["integrations"])


@router.get("/status", response_model=NotionStatusResponse)
async def notion_status() -> NotionStatusResponse:
    """Check Notion integration configuration and connection status."""
    configured = notion_svc.notion_configured()
    token = notion_svc.load_token()
    info = notion_svc.token_info()
    return NotionStatusResponse(
        configured=configured,
        connected=info["connected"],
        workspace_name=info.get("workspace_name"),
    )


@router.get("/connect")
async def notion_connect() -> Response:
    """Start OAuth flow — redirect user to Notion authorization page."""
    if not notion_svc.notion_configured():
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Notion integration not configured. Set NOTION_CLIENT_ID, NOTION_CLIENT_SECRET, NOTION_REDIRECT_URI in backend env.",
        )

    state = uuid.uuid4().hex
    notion_svc.save_pending_state(state)

    auth_url = notion_svc.build_authorize_url(state)
    return RedirectResponse(url=auth_url, status_code=303)


@router.get("/callback")
async def notion_callback(
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
) -> HTMLResponse:
    """OAuth callback — exchange code for token and store it."""
    if error:
        return HTMLResponse(
            f"<html><body><h1>Notion OAuth Error</h1><p>{error}</p></body></html>",
            status_code=400,
        )

    if not code or not state:
        raise HTTPException(status_code=400, detail="Missing code or state")

    expected = notion_svc.pop_pending_state()
    if not expected or expected != state:
        raise HTTPException(status_code=400, detail="Invalid OAuth state")

    try:
        token_data = await notion_svc.exchange_code(code)
        notion_svc.save_token(token_data)
    except Exception as e:
        logger.exception("Notion token exchange failed")
        return HTMLResponse(
            f"<html><body><h1>Token Exchange Failed</h1><p>{e}</p></body></html>",
            status_code=500,
        )

    return RedirectResponse(
        url=f"{settings.frontend_url}/?notion=connected", status_code=303
    )


@router.get("/pages", response_model=NotionPagesResponse)
async def notion_pages() -> NotionPagesResponse:
    """List pages accessible to the Notion integration."""
    token = notion_svc.load_token()
    if not token:
        raise HTTPException(status_code=401, detail="Notion not connected")

    try:
        pages = await notion_svc.search_pages(token)
        return NotionPagesResponse(
            pages=[
                NotionPageInfo(
                    id=p["id"],
                    title=p["title"],
                    url=p["url"],
                    last_edited_time=p["last_edited_time"],
                )
                for p in pages
            ]
        )
    except Exception as e:
        logger.exception("Notion page search failed")
        raise HTTPException(status_code=500, detail=f"Failed to list pages: {e}")


@router.post("/import", response_model=NotionImportResponse)
async def notion_import(request: NotionImportRequest) -> NotionImportResponse:
    """Import selected Notion pages into KnowledgeVault."""
    token = notion_svc.load_token()
    if not token:
        raise HTTPException(status_code=401, detail="Notion not connected")

    rag_engine = get_rag_engine()

    results: list[NotionImportResult] = []
    imported = 0
    failed = 0

    for page_id in request.page_ids:
        try:
            title, markdown = await notion_svc.fetch_page_markdown(token, page_id)

            chunks = rag_engine.add_document(
                title=title,
                content=markdown,
                metadata={
                    "filename": f"notion_{page_id}.md",
                    "file_size": len(markdown),
                    "tags": request.tags or ["notion"],
                    "collection": request.collection,
                },
            )

            results.append(
                NotionImportResult(
                    page_id=page_id,
                    title=title,
                    success=True,
                    chunks_created=chunks,
                )
            )
            imported += 1
        except Exception as e:
            logger.exception("Failed to import page %s", page_id)
            results.append(
                NotionImportResult(
                    page_id=page_id,
                    success=False,
                    error=str(e),
                )
            )
            failed += 1

    return NotionImportResponse(imported=imported, failed=failed, results=results)


@router.post("/disconnect")
async def notion_disconnect() -> dict[str, bool]:
    """Disconnect Notion integration (clear stored token)."""
    notion_svc.clear_token()
    return {"disconnected": True}
