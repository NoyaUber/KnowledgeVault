import { useEffect, useState } from "react";
import { UploadTab } from "./components/UploadTab";
import { SearchTab } from "./components/SearchTab";
import { ChatTab } from "./components/ChatTab";
import { NotionTab } from "./components/NotionTab";
import { api, API_BASE } from "./api";
import "./App.css";

export function App() {
  const [activeTab, setActiveTab] = useState("upload");
  const [health, setHealth] = useState(null);

  useEffect(() => {
    api.health().then(setHealth).catch(() => setHealth({ status: "offline", documents_count: 0 }));
    const t = setInterval(() => {
      api.health().then(setHealth).catch(() => setHealth({ status: "offline", documents_count: 0 }));
    }, 15000);
    return () => clearInterval(t);
  }, []);

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900 transition-colors flex flex-col">
      <header className="bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700 sticky top-0 z-10">
        <div className="max-w-6xl mx-auto px-4 py-4 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <svg className="w-8 h-8 text-indigo-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4" />
            </svg>
            <h1 className="text-xl font-bold text-gray-900 dark:text-white">KnowledgeVault</h1>
          </div>

          <nav className="flex gap-1" role="tablist">
            {[
              { id: "upload", label: "📤 Upload" },
              { id: "search", label: "🔍 Search" },
              { id: "chat", label: "💬 Chat" },
              { id: "notion", label: "📓 Notion" },
            ].map((tab) => (
              <button
                key={tab.id}
                role="tab"
                aria-selected={activeTab === tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                  activeTab === tab.id
                    ? "bg-indigo-600 text-white"
                    : "text-gray-600 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700"
                }`}
              >
                {tab.label}
              </button>
            ))}
          </nav>

          <div className="flex items-center gap-2">
            <a
              href={`${API_BASE}/api/documents/export?format=json`}
              className="text-xs px-2 py-1 rounded border border-gray-300 dark:border-gray-600 text-gray-600 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700"
              title="Export knowledge base as JSON"
            >
              ⬇ JSON
            </a>
            <a
              href={`${API_BASE}/api/documents/export?format=markdown`}
              className="text-xs px-2 py-1 rounded border border-gray-300 dark:border-gray-600 text-gray-600 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700"
              title="Export knowledge base as Markdown"
            >
              ⬇ MD
            </a>
            <span
              className={`w-2 h-2 rounded-full ${
                health?.status === "healthy" ? "bg-green-500" : "bg-red-500"
              }`}
            />
            <span className="text-xs text-gray-500 dark:text-gray-400">
              {health ? `${health.documents_count} docs` : "Checking..."}
            </span>
          </div>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-4 py-6 flex-1 w-full">
        {activeTab === "upload" && <UploadTab />}
        {activeTab === "search" && <SearchTab />}
        {activeTab === "chat" && <ChatTab />}
        {activeTab === "notion" && <NotionTab />}
      </main>

      <footer className="border-t border-gray-200 dark:border-gray-700 py-4">
        <div className="max-w-6xl mx-auto px-4 text-center text-sm text-gray-500 dark:text-gray-400">
          KnowledgeVault — Local RAG with FastAPI + ChromaDB
        </div>
      </footer>
    </div>
  );
}

export default App;
