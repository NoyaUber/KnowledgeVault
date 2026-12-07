import { useState, useEffect } from "react";
import { api, API_BASE } from "../api";

export function NotionTab() {
  const [status, setStatus] = useState(null);
  const [pages, setPages] = useState([]);
  const [selectedPages, setSelectedPages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [collection, setCollection] = useState("");
  const [tags, setTags] = useState(["notion"]);
  const [importResult, setImportResult] = useState(null);

  useEffect(() => {
    api.notionStatus().then(setStatus).catch(() => setStatus({}));
    // Check for OAuth return param
    if (window.location.search.includes("notion=connected")) {
      const url = new URL(window.location.href);
      url.searchParams.delete("notion");
      window.history.replaceState({}, "", url);
      // Re-check status + pages
      api.notionStatus().then(setStatus).catch(() => setStatus({}));
    }
  }, []);

  async function handleRefreshPages() {
    setLoading(true);
    setError(null);
    try {
      const res = await api.notionPages();
      setPages(res.pages || []);
      setSelectedPages([]);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleImport() {
    if (selectedPages.length === 0) return;

    setLoading(true);
    setError(null);
    try {
      const res = await api.notionImport(
        selectedPages.map((p) => p.id),
        collection || undefined,
        tags || ["notion"],
      );
      setImportResult(res);
      await handleRefreshPages();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="max-w-2xl mx-auto">
      {/* Status bar */}
      {status && (
        <div className="mb-4 p-3 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg text-green-800 dark:text-green-200">
          <strong>{status.connected ? "Notion Connected" : "Notion Not Connected"}</strong>
          {status.workspace_name && <div>Workspace: {status.workspace_name}</div>}
          {!status.connected && (
            <a
              href={`${API_BASE}/api/integrations/notion/connect`}
              className="mt-2 inline-block px-3 py-1 bg-indigo-600 text-white rounded text-sm hover:bg-indigo-700"
            >
              Connect Notion
            </a>
          )}
          {status.connected && (
            <button
              onClick={handleRefreshPages}
              disabled={loading}
              className="mt-2 ml-2 px-3 py-1 bg-gray-200 dark:bg-gray-700 text-gray-700 dark:text-gray-200 rounded text-sm hover:bg-gray-300 disabled:opacity-50"
            >
              {loading ? "Loading..." : "Refresh Pages"}
            </button>
          )}
        </div>
      )}

      {!status?.connected && (
        <p className="text-sm text-gray-600 dark:text-gray-400 mb-4">
            <a href="https://www.notion.so/my-integrations" target="_blank" rel="noopener noreferrer"
               className="text-indigo-600 underline">Create a Notion integration</a>
            at Notion, then set <code>NOTION_CLIENT_ID</code>,
            <code>NOTION_CLIENT_SECRET</code> and
            <code>NOTION_REDIRECT_URI</code> in your backend .env.
        </p>
      )}

      {/* Pages list */}
      {status?.connected && (
        <div className="mb-6">
          <h3 className="text-lg font-bold text-gray-900 dark:text-white mb-3">
            Importable Pages
          </h3>
          {loading ? (
            <p className="text-gray-500">Loading pages...</p>
          ) : pages.length === 0 ? (
            <p className="text-gray-500 dark:text-gray-400">
              No pages found. The integration may need access to specific pages
              in the OAuth flow.
            </p>
          ) : (
            <div className="space-y-1 max-h-80 overflow-y-auto">
              {pages.map((page) => (
                <label key={page.id} className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    checked={selectedPages.some((p) => p.id === page.id)}
                    onChange={(e) =>
                      setSelectedPages(
                        e.target.checked
                          ? [...selectedPages, page]
                          : selectedPages.filter((p) => p.id !== page.id)
                      )
                    }
                    className="w-4 h-4 text-indigo-600 border-gray-300 rounded focus:ring-indigo-500"
                  />
                  <div className="flex-1 truncate">
                    <span className="font-medium text-gray-700 dark:text-gray-300">
                      {page.title}
                    </span>
                    {page.url && (
                      <a
                        href={page.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-indigo-500 text-sm underline"
                      >
                        {page.url}
                      </a>
                    )}
                  </div>
                </label>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Import form */}
      {status?.connected && selectedPages.length > 0 && (
        <div className="mb-6">
          <h4 className="text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Import Options
          </h4>
          <div className="grid grid-cols-2 gap-3 mb-3">
            <div>
              <label className="block text-sm text-gray-600 dark:text-gray-300 mb-1">
                Collection (optional)
              </label>
              <input
                type="text"
                value={collection}
                onChange={(e) => setCollection(e.target.value)}
                placeholder="e.g. work"
                className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100 focus:ring-2 focus:ring-indigo-500"
              />
            </div>

            <div>
              <label className="block text-sm text-gray-600 dark:text-gray-300 mb-1">
                Tags (optional)
              </label>
              <input
                type="text"
                value={tags.join(", ")}
                onChange={(e) => setTags(e.target.value.split(",").map(t => t.trim()).filter(Boolean))}
                placeholder="e.g. notion, work"
                className="w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100 focus:ring-2 focus:ring-indigo-500"
              />
            </div>
          </div>
          <button
            onClick={handleImport}
            disabled={loading}
            className="w-full px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed font-medium transition-colors"
          >
            {loading ? "Importing..." : `Import ${selectedPages.length} page(s)`}
          </button>
        </div>
      )}

      {/* Import result */}
      {importResult && (
        <div className="mb-6 p-4 rounded-lg text-center">
          {importResult.imported > 0 && (
            <div className="text-green-600 dark:text-green-300 mb-2">
              ✅ {importResult.imported} page(s) imported
            </div>
          )}
          {importResult.failed > 0 && (
            <div className="text-red-600 dark:text-red-300 mb-2">
              ❌ {importResult.failed} page(s) failed
            </div>
          )}
          <pre className="mt-2 text-xs text-gray-500 dark:text-gray-400 break-all">
            {JSON.stringify(importResult.results.slice(0, 3), null, 2)}
          </pre>
        </div>
      )}

      {/* Disconnect */}
      {status?.connected && (
        <button
          onClick={() => api.notionDisconnect().then(() => {
            setPages([]);
            setSelectedPages([]);
          })}
          className="w-full px-4 py-2 bg-red-500 text-white rounded-lg hover:bg-red-600 text-sm mt-4"
        >
          Disconnect Notion
        </button>
      )}
    </div>
  );
}
