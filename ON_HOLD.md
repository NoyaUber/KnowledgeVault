# ON HOLD — KnowledgeVault

Status: **paused** by user. Working tree clean, all work committed and pushed to `main`.

## Last commit

`163e062` feat: Ollama local LLM integration for RAG chat

## Done

| Item | Commit | Notes |
|---|---|---|
| Phase A — foundation (FastAPI, Chroma, embeddings, chunking, search, chat) | `eb5c19e` / `720d13c` | |
| Phase B — tags, collections, metadata filtering | `9f8045d` | tags/collection filter in Python, over-fetch 4× |
| Phase C — React/Vite/Tailwind frontend | `117e81e` | 4 tabs + `react-markdown` |
| Phase D — Notion import (OAuth) | `cb179c2` | `httpx`, no SDK; token JSON store |
| Phase E — export JSON/Markdown | `6d23ea1` | `GET /api/documents/export?format=json\|markdown` |
| Phase 4 — extension offline queue | `3ed59ce` | IndexedDB queue, 5-min alarm flush |
| Ollama local LLM | `163e062` | `use_llm` toggle in chat |

## Remaining

- [ ] Multi-user support (last roadmap item)
- [ ] `GET /api/documents/{doc_id}` + `DELETE /api/documents/{doc_id}` — still TODO/501
- [ ] Notion runtime test against real API (needs env below)
- [ ] Optional: retry backoff for extension queue, queue size cap

## Env needed before Notion works on Railway

```
NOTION_CLIENT_ID=...
NOTION_CLIENT_SECRET=...
NOTION_REDIRECT_URI=https://<backend>/api/integrations/notion/callback
FRONTEND_URL=https://<frontend>
OLLAMA_BASE_URL=http://localhost:11434   # local LLM
OLLAMA_MODEL=llama2
```

Deploy URLs:
- Backend: `https://knowledgevault-production-2d0d5f23.up.railway.app`
- Frontend: `https://frontend-omega-taupe-dzp66gzys2.vercel.app`

## Verification commands

```bash
python /home/hermes/.hermes/cache/scratch/test_notion.py
python /home/hermes/.hermes/cache/scratch/test_export.py
python /home/hermes/.hermes/cache/scratch/test_ollama.py
node browser-extension/test-queue.mjs
cd frontend && npm run build
```

## Resume checklist

1. `git pull` in `/home/hermes/KnowledgeVault`
2. Start with multi-user support (decide auth: JWT vs session; no existing auth layer)
3. Keep per-request user scoping out of Chroma metadata unless multi-user lands — tags/collections are the current isolation ceiling
