import { useState, useEffect } from "react";
import { api } from "../api";
import { MarkdownView } from "./MarkdownView";

export function SearchTab() {
  const [query, setQuery] = useState("");
  const [limit, setLimit] = useState(5);
  const [tags, setTags] = useState("");
  const [collection, setCollection] = useState("");
  const [collections, setCollections] = useState([]);
  const [showMarkdown, setShowMarkdown] = useState(true);
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState(null);
  const [error, setError] = useState(null);

  async function loadCollections() {
    try {
      const res = await api.collections();
      setCollections(res.collections || []);
    } catch (err) {
      // silently ignore collection load failure
    }
  }

  useEffect(() => {
    loadCollections();
  }, []);

  async function handleSearch(e) {
    e.preventDefault();
    if (!query.trim()) return;

    setLoading(true);
    setError(null);

    try {
      const tagList = tags ? tags.split(",").map(t => t.trim()).filter(Boolean) : null;
      const res = await api.search(query, limit, tagList, collection);
      setResults(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="max-w-4xl mx-auto">
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold text-gray-900 dark:text-white">Semantic Search</h2>
        <label className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400 cursor-pointer">
          <input
            type="checkbox"
            checked={showMarkdown}
            onChange={(e) => setShowMarkdown(e.target.checked)}
            className="w-4 h-4 text-indigo-600 border-gray-300 rounded focus:ring-indigo-500"
          />
          Render markdown
        </label>
      </div>

      <form onSubmit={handleSearch} className="space-y-4 mb-6">
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Search Query
          </label>
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="What are you looking for?"
            className="block w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100 focus:ring-2 focus:ring-indigo-500"
          />
        </div>

        <div className="flex gap-4 items-end">
          <div className="flex-1">
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Max Results
            </label>
            <input
              type="number"
              min="1"
              max="20"
              value={limit}
              onChange={(e) => setLimit(parseInt(e.target.value) || 5)}
              className="block w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100"
            />
          </div>

          <div className="flex-1">
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Tags filter (optional)
            </label>
            <input
              type="text"
              value={tags}
              onChange={(e) => setTags(e.target.value)}
              placeholder="e.g. python"
              className="block w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100"
            />
          </div>

          <div className="flex-1">
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Collection
            </label>
            <select
              value={collection}
              onChange={(e) => setCollection(e.target.value)}
              className="block w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100"
            >
              <option value="">All collections</option>
              {collections.map((c) => (
                <option key={c.name} value={c.name}>
                  {c.name} ({c.documents})
                </option>
              ))}
            </select>
          </div>

          <button
            type="submit"
            disabled={!query.trim() || loading}
            className="px-6 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed font-medium transition-colors"
          >
            {loading ? "Searching..." : "Search"}
          </button>
        </div>
      </form>

      {error && (
        <div className="p-4 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg text-red-800 dark:text-red-200">
          <strong>Error:</strong> {error}
        </div>
      )}

      {results && (
        <div className="space-y-4">
          <div className="text-sm text-gray-600 dark:text-gray-400">
            Found <strong>{results.total}</strong> results for "<strong>{results.query}</strong>"
          </div>

          {results.results.map((r, i) => (
            <div
              key={r.chunk_id}
              className="p-4 bg-white dark:bg-gray-800 border border-gray-200 dark:border-gray-700 rounded-lg"
            >
              <div className="flex items-start justify-between mb-2">
                <div className="flex items-center gap-2">
                  <span className="px-2 py-1 bg-indigo-100 dark:bg-indigo-900 text-indigo-800 dark:text-indigo-200 text-xs font-medium rounded">
                    #{i + 1}
                  </span>
                  {r.document_title && (
                    <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
                      {r.document_title}
                    </span>
                  )}
                </div>
                <span className="text-sm font-mono text-gray-500 dark:text-gray-400">
                  {(r.score * 100).toFixed(1)}%
                </span>
              </div>
              {r.metadata?.tags && (
                <div className="flex flex-wrap gap-1 mb-2">
                  {String(r.metadata.tags).split(",").filter(Boolean).map((t) => (
                    <span
                      key={t}
                      className="px-2 py-0.5 bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-300 text-xs rounded"
                    >
                      #{t}
                    </span>
                  ))}
                </div>
              )}
              {showMarkdown ? (
                <MarkdownView>{r.content}</MarkdownView>
              ) : (
                <p className="text-sm text-gray-700 dark:text-gray-300 leading-relaxed whitespace-pre-wrap">
                  {r.content}
                </p>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
