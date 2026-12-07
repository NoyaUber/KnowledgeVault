const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";
export { API_BASE };

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, options);
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch {
      /* ignore non-JSON error bodies */
    }
    throw new Error(detail);
  }
  return res.json();
}

export const api = {
  health: () => request("/api/health"),
  stats: () => request("/api/stats"),
  collections: () => request("/api/documents/collections"),

  upload: (file, title, tags, collection) => {
    const form = new FormData();
    form.append("file", file);
    if (title) form.append("title", title);
    if (tags) form.append("tags", tags);
    if (collection) form.append("collection", collection);
    return request("/api/documents/upload", { method: "POST", body: form });
  },

  search: (query, limit = 5, tags = null, collection = null) =>
    request("/api/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query, limit, tags, collection }),
    }),

  chat: (question, { useLlm = false, nContext = 5 } = {}) =>
    request("/api/search/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, n_context: nContext, use_llm: useLlm }),
    }),

  // Notion
  notionStatus: () => request("/api/integrations/notion/status"),
  notionPages: () => request("/api/integrations/notion/pages"),
  notionImport: (pageIds, collection, tags) =>
    request("/api/integrations/notion/import", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ page_ids: pageIds, collection, tags }),
    }),
  notionDisconnect: () =>
    request("/api/integrations/notion/disconnect", { method: "POST" }),
};
