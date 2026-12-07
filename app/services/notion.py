"""Notion integration - OAuth flow and page import.

Uses httpx (already a dependency) instead of the notion_client SDK to avoid
adding a dependency. ponytail: single-token-per-workspace storage in a JSON
file. Swap for a DB when multi-user auth lands.
"""

import json
import logging
from pathlib import Path
from typing import Any

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

NOTION_VERSION = "2022-06-28"
NOTION_API = "https://api.notion.com/v1"


def _token_path() -> Path:
    settings.integration_data_dir.mkdir(parents=True, exist_ok=True)
    return settings.integration_data_dir / "notion.json"


def notion_configured() -> bool:
    """True when OAuth credentials are set via env."""
    return bool(
        settings.notion_client_id
        and settings.notion_client_secret
        and settings.notion_redirect_uri
    )


def _read_store() -> dict[str, Any]:
    path = _token_path()
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text())
    except (json.JSONDecodeError, OSError):
        return {}


def _write_store(data: dict[str, Any]) -> None:
    _token_path().write_text(json.dumps(data, indent=2))


def save_pending_state(state: str) -> None:
    store = _read_store()
    store["pending_state"] = state
    _write_store(store)


def pop_pending_state() -> str | None:
    store = _read_store()
    state = store.pop("pending_state", None)
    _write_store(store)
    return state


def load_token() -> str | None:
    """Return the stored access token, if any."""
    return _read_store().get("access_token")


def token_info() -> dict[str, Any]:
    store = _read_store()
    return {
        "connected": bool(store.get("access_token")),
        "workspace_name": store.get("workspace_name"),
        "workspace_id": store.get("workspace_id"),
    }


def save_token(token_payload: dict[str, Any]) -> None:
    store = _read_store()
    store.update(
        {
            "access_token": token_payload.get("access_token"),
            "workspace_id": token_payload.get("workspace_id"),
            "workspace_name": token_payload.get("workspace_name"),
            "bot_id": token_payload.get("bot_id"),
        }
    )
    store.pop("pending_state", None)
    _write_store(store)


def clear_token() -> None:
    _write_store({})


def build_authorize_url(state: str) -> str:
    """Build the Notion OAuth authorization URL."""
    from urllib.parse import urlencode

    params = {
        "client_id": settings.notion_client_id,
        "response_type": "code",
        "owner": "user",
        "redirect_uri": settings.notion_redirect_uri,
        "state": state,
    }
    return f"{NOTION_API}/oauth/authorize?{urlencode(params)}"


async def exchange_code(code: str) -> dict[str, Any]:
    """Exchange an OAuth code for an access token."""
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            f"{NOTION_API}/oauth/token",
            auth=(settings.notion_client_id, settings.notion_client_secret),
            json={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": settings.notion_redirect_uri,
            },
        )
        resp.raise_for_status()
        return resp.json()


def _headers(token: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "Notion-Version": NOTION_VERSION,
        "Content-Type": "application/json",
    }


async def search_pages(token: str, query: str = "") -> list[dict[str, Any]]:
    """List pages the integration has access to."""
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            f"{NOTION_API}/search",
            headers=_headers(token),
            json={
                "filter": {"value": "page", "property": "object"},
                "page_size": 100,
                **({"query": query} if query else {}),
            },
        )
        resp.raise_for_status()
        data = resp.json()

    pages = []
    for result in data.get("results", []):
        pages.append(
            {
                "id": result.get("id"),
                "title": _page_title(result),
                "url": result.get("url"),
                "last_edited_time": result.get("last_edited_time"),
            }
        )
    return pages


def _page_title(page: dict[str, Any]) -> str:
    """Extract a human title from a Notion page object."""
    props = page.get("properties", {})
    for prop in props.values():
        if prop.get("type") == "title":
            title = _rich_text_plain(prop.get("title", []))
            if title:
                return title
    # Fallback for pages returned by search
    if page.get("object") == "page":
        return "Untitled"
    return "Untitled"


def _rich_text_plain(rich_text: list[dict[str, Any]]) -> str:
    return "".join(t.get("plain_text", "") for t in rich_text)


def _rich_text_md(rich_text: list[dict[str, Any]]) -> str:
    out = []
    for t in rich_text:
        text = t.get("plain_text", "")
        if not text:
            continue
        ann = t.get("annotations", {})
        if ann.get("code"):
            text = f"`{text}`"
        if ann.get("bold"):
            text = f"**{text}**"
        if ann.get("italic"):
            text = f"*{text}*"
        if ann.get("strikethrough"):
            text = f"~~{text}~~"
        href = t.get("href")
        if href:
            text = f"[{text}]({href})"
        out.append(text)
    return "".join(out)


async def fetch_blocks(token: str, block_id: str) -> list[dict[str, Any]]:
    """Fetch all child blocks of a block/page, paginated."""
    blocks: list[dict[str, Any]] = []
    cursor = None
    async with httpx.AsyncClient(timeout=30) as client:
        while True:
            params = {"page_size": 100}
            if cursor:
                params["start_cursor"] = cursor
            resp = await client.get(
                f"{NOTION_API}/blocks/{block_id}/children",
                headers=_headers(token),
                params=params,
            )
            resp.raise_for_status()
            data = resp.json()
            blocks.extend(data.get("results", []))
            if not data.get("has_more"):
                break
            cursor = data.get("next_cursor")
    return blocks


def _block_to_md(block: dict[str, Any], indent: int = 0) -> str:
    """Convert a single Notion block to markdown (without children)."""
    btype = block.get("type")
    data = block.get(btype, {})
    prefix = "  " * indent

    def rt(field: str = "rich_text") -> str:
        return _rich_text_md(data.get(field, []))

    if btype == "paragraph":
        text = rt()
        return f"{prefix}{text}" if text else ""
    if btype == "heading_1":
        return f"# {rt()}"
    if btype == "heading_2":
        return f"## {rt()}"
    if btype == "heading_3":
        return f"### {rt()}"
    if btype == "bulleted_list_item":
        return f"{prefix}- {rt()}"
    if btype == "numbered_list_item":
        return f"{prefix}1. {rt()}"
    if btype == "to_do":
        checked = data.get("checked", False)
        return f"{prefix}- [x] {rt()}" if checked else f"{prefix}- [ ] {rt()}"
    if btype == "quote":
        return f"> {rt()}"
    if btype == "callout":
        return f"> {rt()}"
    if btype == "code":
        lang = data.get("language", "")
        return f"```{lang}\n{_rich_text_plain(data.get('rich_text', []))}\n```"
    if btype == "divider":
        return "---"
    if btype == "toggle":
        return f"{prefix}- {rt()}"
    if btype == "bookmark":
        url = data.get("url", "")
        return f"[{url}]({url})"
    if btype == "image":
        img = data.get("external", {}).get("url") or data.get("file", {}).get("url", "")
        return f"![]({img})" if img else ""
    if btype == "child_page":
        return f"- {data.get('title', 'Untitled page')}"
    return ""


async def _blocks_to_markdown(token: str, blocks: list[dict[str, Any]], depth: int = 0) -> str:
    """Recursively convert blocks (and their children) to markdown."""
    parts = []
    for block in blocks:
        md = _block_to_md(block)
        if md:
            parts.append(md)
        if block.get("has_children") and depth < 5:
            # Skip fetching children of child pages/databases to stay bounded
            if block.get("type") in {"child_page", "child_database"}:
                continue
            children = await fetch_blocks(token, block["id"])
            child_md = await _blocks_to_markdown(token, children, depth + 1)
            if child_md:
                parts.append(child_md)
        if block.get("type") in {
            "paragraph",
            "heading_1",
            "heading_2",
            "heading_3",
            "quote",
            "callout",
            "code",
            "divider",
        }:
            parts.append("")  # blank line between blocks
    return "\n".join(parts)


async def fetch_page_markdown(token: str, page_id: str) -> tuple[str, str]:
    """Fetch a page's title and its content as markdown."""
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(
            f"{NOTION_API}/pages/{page_id}",
            headers=_headers(token),
        )
        resp.raise_for_status()
        page = resp.json()

    title = _page_title(page)
    blocks = await fetch_blocks(token, page_id)
    body = await _blocks_to_markdown(token, blocks)
    markdown = f"# {title}\n\n{body}".strip()
    return title, markdown
