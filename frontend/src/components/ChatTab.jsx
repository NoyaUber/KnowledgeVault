import { useState } from "react";
import { api } from "../api";

export function ChatTab() {
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [history, setHistory] = useState([]);
  const [useLlm, setUseLlm] = useState(false);

  async function handleAsk(e) {
    e.preventDefault();
    if (!question.trim()) return;

    setLoading(true);
    setError(null);

    try {
      const res = await api.chat(question, { use_llm: useLlm });
      setHistory([...history, { question, ...res }]);
      setResult(res);
      setQuestion("");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="max-w-4xl mx-auto">
      <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-6">RAG Chat</h2>

      {/* LLM toggle */}
      <div className="mb-4 flex items-center space-x-2">
        <input
          type="checkbox"
          checked={useLlm}
          onChange={(e) => setUseLlm(e.target.checked)}
          className="rounded border-indigo-600 bg-indigo-600 p-1.5 shadow-sm"
        />
        <span className="text-sm text-gray-600 dark:text-gray-400">
          {useLlm ? "LLM (Ollama)" : "Extractive"}
        </span>
      </div>

      {/* History */}
      {history.length > 0 && (
        <div className="mb-6 space-y-4">
          {history.map((item, i) => (
            <div key={i} className="border border-gray-200 dark:border-gray-700 rounded-lg overflow-hidden">
              <div className="bg-gray-50 dark:bg-gray-800 px-4 py-2 font-medium text-gray-900 dark:text-gray-100">
                Q: {item.question}
              </div>
              <div className="p-4 bg-white dark:bg-gray-900">
                <p className="text-gray-800 dark:text-gray-200 leading-relaxed mb-3 whitespace-pre-wrap">
                  {item.answer}
                </p>
                <details className="text-sm">
                  <summary className="cursor-pointer text-gray-600 dark:text-gray-400 hover:text-indigo-600">
                    {item.sources.length} source{item.sources.length !== 1 ? "s" : ""}
                  </summary>
                  <div className="mt-2 space-y-2">
                    {item.sources.map((s, j) => (
                      <div key={j} className="pl-4 border-l-2 border-gray-300 dark:border-gray-600 text-xs text-gray-600 dark:text-gray-400">
                        <div className="font-semibold">{s.document_title}</div>
                        <div className="mt-1">{s.content.slice(0, 150)}...</div>
                      </div>
                    ))}
                  </div>
                </details>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Input */}
      <form onSubmit={handleAsk} className="space-y-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Ask a Question
          </label>
          <textarea
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="What would you like to know?"
            rows={3}
            className="block w-full px-3 py-2 border border-gray-300 dark:border-gray-600 rounded-lg bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100 focus:ring-2 focus:ring-indigo-500 resize-none"
          />
        </div>

        <button
          type="submit"
          disabled={!question.trim() || loading}
          className="w-full px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed font-medium transition-colors"
        >
          {loading ? "Thinking..." : "Ask"}
        </button>
      </form>

      {error && (
        <div className="mt-4 p-4 bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg text-red-800 dark:text-red-200">
          <strong>Error:</strong> {error}
        </div>
      )}
    </div>
  );
}
