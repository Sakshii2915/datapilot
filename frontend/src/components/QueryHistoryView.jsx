import React, { useState } from 'react';
import {
  History,
  Trash2,
  Play,
  Clock,
  Terminal,
  CheckCircle2,
  AlertTriangle,
  Check,
  Copy
} from 'lucide-react';

export default function QueryHistoryView({
  history,
  onRunQuestion,
  onDeleteHistoryItem,
  onClearAllHistory
}) {
  const [selectedSQL, setSelectedSQL] = useState(null);
  const [copied, setCopied] = useState(false);

  const handleCopy = (sql) => {
    navigator.clipboard.writeText(sql);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      {/* Header bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 bg-white border border-stone-200 rounded-xl p-5">
        <div className="flex items-center space-x-3">
          <div className="p-2 rounded-lg bg-[#E9EFEA] text-[#4E6E5D] border border-[#C9D6CD]">
            <History className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-base font-semibold text-stone-900">Query History</h2>
            <p className="text-xs text-stone-500">
              Past questions, generated SQL, and results.
            </p>
          </div>
        </div>

        {history.length > 0 && (
          <button
            onClick={onClearAllHistory}
            className="px-3 py-1.5 rounded-lg bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 text-xs font-medium flex items-center space-x-1.5 transition"
          >
            <Trash2 className="w-3.5 h-3.5" />
            <span>Clear All</span>
          </button>
        )}
      </div>

      {/* History Items List */}
      {history.length === 0 ? (
        <div className="bg-white border border-stone-200 rounded-xl p-12 text-center max-w-4xl mx-auto my-8">
          <History className="w-10 h-10 text-stone-400 mx-auto mb-3" />
          <h3 className="text-base font-semibold text-stone-900 mb-1">No History Yet</h3>
          <p className="text-sm text-stone-500 max-w-md mx-auto">
            Questions you ask in Ask Data will be saved here so you can review or re-run them.
          </p>
        </div>
      ) : (
        <div className="bg-white border border-stone-200 rounded-xl overflow-hidden">
          <div className="divide-y divide-stone-100">
            {history.map((item) => (
              <div
                key={item.id}
                className="p-4 hover:bg-[#FAF9F6] transition flex flex-col md:flex-row md:items-center justify-between gap-3"
              >
                <div className="space-y-1.5 flex-1 min-w-0">
                  <div className="flex items-center space-x-2">
                    <span className={`px-2 py-0.5 rounded text-[10px] font-semibold uppercase tracking-wider flex items-center space-x-1 border ${
                      item.execution_status === 'success'
                        ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
                        : item.execution_status === 'rejected'
                        ? 'bg-rose-50 text-rose-800 border-rose-200'
                        : 'bg-amber-50 text-amber-800 border-amber-200'
                    }`}>
                      {item.execution_status === 'success' ? (
                        <CheckCircle2 className="w-3 h-3" />
                      ) : (
                        <AlertTriangle className="w-3 h-3" />
                      )}
                      <span>{item.execution_status}</span>
                    </span>

                    <span className="text-xs text-stone-500">
                      {new Date(item.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
                    </span>

                    {item.execution_time_ms > 0 && (
                      <span className="text-xs text-stone-500 font-mono flex items-center space-x-1">
                        <Clock className="w-3 h-3 text-stone-400" />
                        <span>{item.execution_time_ms} ms</span>
                      </span>
                    )}

                    {item.row_count > 0 && (
                      <span className="text-xs text-stone-500 font-mono">
                        {item.row_count} rows
                      </span>
                    )}
                  </div>

                  <h4 className="text-sm font-medium text-stone-900 truncate">
                    {item.question}
                  </h4>

                  {item.natural_language_explanation && (
                    <p className="text-xs text-stone-500 line-clamp-1">
                      {item.natural_language_explanation}
                    </p>
                  )}
                </div>

                {/* Actions */}
                <div className="flex items-center space-x-2 shrink-0">
                  {item.generated_sql && (
                    <button
                      onClick={() => setSelectedSQL(item.generated_sql)}
                      className="px-2.5 py-1.5 rounded-lg bg-[#FAF9F6] hover:bg-[#F2F1EC] text-xs text-stone-700 flex items-center space-x-1 border border-stone-300 transition"
                      title="Inspect Generated SQL"
                    >
                      <Terminal className="w-3.5 h-3.5 text-[#4E6E5D]" />
                      <span>View SQL</span>
                    </button>
                  )}

                  <button
                    onClick={() => onRunQuestion(item.question)}
                    className="px-2.5 py-1.5 rounded-lg bg-[#4E6E5D] hover:bg-[#3F5A4B] text-xs text-white flex items-center space-x-1 transition"
                    title="Re-run Query"
                  >
                    <Play className="w-3.5 h-3.5" />
                    <span>Run</span>
                  </button>

                  <button
                    onClick={() => onDeleteHistoryItem(item.id)}
                    className="p-1.5 rounded-lg bg-white hover:bg-rose-50 text-stone-400 hover:text-rose-600 border border-stone-300 transition"
                    title="Delete Record"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* SQL Preview Modal */}
      {selectedSQL && (
        <div className="fixed inset-0 bg-stone-900/50 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-white border border-stone-200 rounded-xl max-w-2xl w-full p-6 shadow-xl space-y-4">
            <div className="flex items-center justify-between border-b border-stone-200 pb-3">
              <div className="flex items-center space-x-2 text-stone-900 font-semibold text-sm">
                <Terminal className="w-4 h-4 text-[#4E6E5D]" />
                <span>Generated SQL Query</span>
              </div>
              <button
                onClick={() => setSelectedSQL(null)}
                className="text-stone-600 hover:text-stone-900 text-xs px-2.5 py-1 rounded bg-[#F2F1EC] border border-stone-200"
              >
                Close
              </button>
            </div>

            <pre className="p-4 rounded-lg bg-[#232724] text-xs font-mono text-stone-100 overflow-x-auto leading-relaxed border border-stone-800">
              <code>{selectedSQL}</code>
            </pre>

            <div className="flex justify-end">
              <button
                onClick={() => handleCopy(selectedSQL)}
                className="px-3.5 py-1.5 rounded-lg bg-[#4E6E5D] hover:bg-[#3F5A4B] text-white text-xs font-medium flex items-center space-x-1.5 transition"
              >
                {copied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
                <span>{copied ? 'Copied' : 'Copy to Clipboard'}</span>
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
