import React, { useState } from 'react';
import {
  Send,
  CheckCircle2,
  AlertTriangle,
  Clock,
  Copy,
  Check,
  Terminal,
  HelpCircle,
  BarChart3,
  Table as TableIcon,
  FileText
} from 'lucide-react';

const EXAMPLE_QUESTIONS = [
  "What are the top 5 products by revenue?",
  "Which region generated the highest sales?",
  "What is the monthly revenue trend?",
  "Which customers have placed the most orders?",
  "Compare sales across different product categories.",
  "What is the average order value?",
];

export default function QueryAssistant({
  queryResult,
  isLoading,
  onSubmitQuery,
  onNavigateTab,
  health
}) {
  const [inputQuestion, setInputQuestion] = useState('');
  const [copied, setCopied] = useState(false);

  const handleSubmit = (e) => {
    e?.preventDefault();
    if (!inputQuestion.trim() || isLoading) return;
    onSubmitQuery(inputQuestion);
  };

  const handleSelectExample = (q) => {
    setInputQuestion(q);
    onSubmitQuery(q);
  };

  const handleCopySQL = () => {
    if (queryResult?.generated_sql) {
      navigator.clipboard.writeText(queryResult.generated_sql);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  const isRejected = !isLoading && queryResult?.execution_status === 'rejected';
  const isError = !isLoading && queryResult?.execution_status === 'error';
  const pipelineStages = [
    { name: 'Read Schema', state: !isLoading && !!queryResult ? 'done' : isLoading ? 'loading' : 'idle' },
    { name: 'Write SQL', state: !isLoading && !!queryResult?.generated_sql ? 'done' : isError ? 'failed' : isLoading ? 'loading' : 'idle' },
    { name: 'Safety Check', state: isRejected ? 'failed' : !isLoading && queryResult?.execution_status === 'success' ? 'done' : isLoading ? 'loading' : 'idle' },
    { name: 'Run Query', state: !isLoading && queryResult?.execution_status === 'success' ? 'done' : isRejected || isError ? 'failed' : isLoading ? 'loading' : 'idle' },
    { name: 'Summary', state: !isLoading && !!queryResult?.explanation ? 'done' : isLoading ? 'loading' : 'idle' },
  ];

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      {/* Question Input Card */}
      <div className="bg-white border border-stone-200 rounded-xl p-6 shadow-sm space-y-4">
        <div>
          <h2 className="text-base font-semibold text-stone-900">Ask a question</h2>
          <p className="text-xs text-stone-500 mt-0.5">
            Ask in plain English — DataPilot will generate and run a safe SQL query.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3">
          <div className="flex flex-col sm:flex-row gap-2.5">
            <input
              type="text"
              value={inputQuestion}
              onChange={(e) => setInputQuestion(e.target.value)}
              placeholder="e.g. What are the top 5 products by revenue?"
              disabled={isLoading}
              className="flex-1 bg-[#FAF9F6] border border-stone-300 rounded-lg px-4 py-2.5 text-stone-900 placeholder-stone-400 text-sm focus:outline-none focus:ring-2 focus:ring-[#4E6E5D] focus:border-transparent transition"
            />
            <button
              type="submit"
              disabled={isLoading || !inputQuestion.trim()}
              className="px-5 py-2.5 rounded-lg bg-[#4E6E5D] hover:bg-[#3F5A4B] text-white font-medium text-sm flex items-center justify-center space-x-2 transition disabled:opacity-50 disabled:cursor-not-allowed shrink-0"
            >
              {isLoading ? (
                <>
                  <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  <span>Running...</span>
                </>
              ) : (
                <>
                  <span>Run Query</span>
                  <Send className="w-3.5 h-3.5" />
                </>
              )}
            </button>
          </div>

          {/* Simple Example Pills */}
          <div className="flex flex-wrap items-center gap-2 pt-1 text-xs">
            <span className="text-stone-500 font-medium">Try:</span>
            {EXAMPLE_QUESTIONS.map((q, idx) => (
              <button
                key={idx}
                type="button"
                onClick={() => handleSelectExample(q)}
                className="px-2.5 py-1 rounded-md bg-[#F2F1EC] hover:bg-[#E9EFEA] hover:text-[#2C3E35] border border-stone-200 text-stone-700 transition"
              >
                {q}
              </button>
            ))}
          </div>
        </form>
      </div>

      {/* Simple Step Indicator */}
      {(isLoading || queryResult) && (
        <div className="bg-white border border-stone-200 rounded-xl p-4 shadow-sm">
          <div className="flex items-center justify-between mb-3 text-xs text-stone-500">
            <span className="font-medium text-stone-700">Progress</span>
            {queryResult ? (
              queryResult.is_mock ? (
                <span className="px-2 py-0.5 rounded bg-amber-50 border border-amber-200 text-amber-800 font-mono text-[11px]">
                  Mock Mode
                </span>
              ) : (
                <span className="px-2 py-0.5 rounded bg-[#E9EFEA] border border-[#C9D6CD] text-[#2C3E35] font-mono text-[11px]">
                  {health?.llm_mode === 'Unavailable'
                    ? 'Provider Unavailable'
                    : `${health?.llm_mode || 'Live Mode'}${health?.llm_model ? ` (${health.llm_model})` : ''}`}
                </span>
              )
            ) : health?.llm_mode ? (
              <span className="px-2 py-0.5 rounded bg-[#F2F1EC] border border-stone-200 text-stone-700 font-mono text-[11px]">
                {health.llm_mode}
              </span>
            ) : null}
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-2">
            {pipelineStages.map((st, i) => (
              <div
                key={i}
                className={`p-2.5 rounded-lg border text-xs flex items-center space-x-2 ${
                  st.state === 'done'
                    ? 'bg-[#E9EFEA] border-[#C9D6CD] text-[#2C3E35] font-medium'
                    : st.state === 'failed'
                    ? 'bg-rose-50 border-rose-200 text-rose-800 font-medium'
                    : st.state === 'loading'
                    ? 'bg-[#F2F1EC] border-stone-300 text-stone-800 animate-pulse'
                    : 'bg-[#FAF9F6] border-stone-200 text-stone-400'
                }`}
              >
                <div className={`w-2 h-2 rounded-full shrink-0 ${
                  st.state === 'done'
                    ? 'bg-[#4E6E5D]'
                    : st.state === 'failed'
                    ? 'bg-rose-600'
                    : st.state === 'loading'
                    ? 'bg-stone-600'
                    : 'bg-stone-300'
                }`} />
                <span className="truncate">{st.name}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Query Result Displays */}
      {queryResult && (
        <div className="space-y-5">
          {/* Status & Action Bar */}
          <div className="flex flex-wrap items-center justify-between gap-3 bg-white border border-stone-200 rounded-xl px-5 py-3.5 shadow-sm">
            <div className="flex items-center space-x-3">
              <span className={`px-2.5 py-1 rounded-md text-xs font-medium capitalize flex items-center space-x-1.5 border ${
                queryResult.execution_status === 'success'
                  ? 'bg-[#E9EFEA] text-[#2C3E35] border-[#C9D6CD]'
                  : queryResult.execution_status === 'rejected'
                  ? 'bg-rose-50 text-rose-800 border-rose-200'
                  : queryResult.execution_status === 'clarification_needed'
                  ? 'bg-amber-50 text-amber-800 border-amber-200'
                  : 'bg-rose-50 text-rose-800 border-rose-200'
              }`}>
                {queryResult.execution_status === 'success' ? (
                  <CheckCircle2 className="w-3.5 h-3.5 text-[#4E6E5D]" />
                ) : (
                  <AlertTriangle className="w-3.5 h-3.5" />
                )}
                <span>{queryResult.execution_status.replace('_', ' ')}</span>
              </span>

              {queryResult.execution_status === 'success' && (
                <>
                  <span className="text-xs text-stone-500 flex items-center space-x-1">
                    <Clock className="w-3.5 h-3.5 text-stone-400" />
                    <span>{queryResult.execution_time_ms} ms</span>
                  </span>
                  <span className="text-stone-300">|</span>
                  <span className="text-xs text-stone-600">
                    <strong className="text-stone-900 font-mono">{queryResult.row_count}</strong> rows
                  </span>
                </>
              )}

              {queryResult.correction_attempts > 0 && (
                <span className="text-xs px-2 py-0.5 rounded bg-[#F2F1EC] border border-stone-200 text-stone-700">
                  Auto-fixed ({queryResult.correction_attempts})
                </span>
              )}
            </div>

            {queryResult.execution_status === 'success' && queryResult.row_count > 0 && (
              <div className="flex items-center space-x-2">
                <button
                  onClick={() => onNavigateTab('explorer')}
                  className="px-3.5 py-1.5 rounded-lg bg-[#F2F1EC] hover:bg-stone-200/70 border border-stone-300 text-xs font-medium text-stone-800 flex items-center space-x-1.5 transition"
                >
                  <TableIcon className="w-3.5 h-3.5 text-stone-600" />
                  <span>View Data Table</span>
                </button>
                <button
                  onClick={() => onNavigateTab('analytics')}
                  className="px-3.5 py-1.5 rounded-lg bg-[#4E6E5D] hover:bg-[#3F5A4B] text-xs font-medium text-white flex items-center space-x-1.5 transition"
                >
                  <BarChart3 className="w-3.5 h-3.5" />
                  <span>View Chart</span>
                </button>
              </div>
            )}
          </div>

          {/* Clarification Needed Alert */}
          {queryResult.clarification_needed && (
            <div className="bg-amber-50 border border-amber-200 rounded-xl p-5 text-amber-900">
              <div className="flex items-start space-x-3">
                <HelpCircle className="w-5 h-5 text-amber-700 shrink-0 mt-0.5" />
                <div>
                  <h4 className="font-semibold text-sm mb-1">More details needed</h4>
                  <p className="text-sm text-amber-800 leading-relaxed">
                    {queryResult.clarification_needed}
                  </p>
                </div>
              </div>
            </div>
          )}

          {/* Security Rejection or Error Alert */}
          {queryResult.error_message && (
            <div className="bg-rose-50 border border-rose-200 rounded-xl p-5 text-rose-900">
              <div className="flex items-start space-x-3">
                <AlertTriangle className="w-5 h-5 text-rose-700 shrink-0 mt-0.5" />
                <div>
                  <h4 className="font-semibold text-sm mb-1">Query Blocked or Failed</h4>
                  <p className="text-sm text-rose-800 font-mono leading-relaxed">
                    {queryResult.error_message}
                  </p>
                </div>
              </div>
            </div>
          )}

          {/* Natural Language Result Explanation Card */}
          {queryResult.explanation && (
            <div className="bg-white border border-stone-200 rounded-xl p-6 shadow-sm">
              <div className="flex items-center space-x-2 text-stone-800 font-semibold text-xs uppercase tracking-wider mb-2.5">
                <FileText className="w-4 h-4 text-[#4E6E5D]" />
                <span>Answer Summary</span>
              </div>
              <div className="text-stone-700 text-sm leading-relaxed whitespace-pre-line">
                {queryResult.explanation}
              </div>
            </div>
          )}

          {/* Generated SQL Block */}
          {queryResult.generated_sql && (
            <div className="bg-[#232724] border border-stone-800 rounded-xl overflow-hidden shadow-sm">
              <div className="bg-[#2C312D] px-4 py-2.5 border-b border-stone-700 flex items-center justify-between text-xs">
                <div className="flex items-center space-x-2 text-stone-200 font-mono">
                  <Terminal className="w-3.5 h-3.5 text-[#8FB39E]" />
                  <span>Generated SQL</span>
                  <span className={`px-1.5 py-0.5 rounded text-[10px] border ${
                    queryResult.execution_status === 'rejected'
                      ? 'bg-rose-500/20 text-rose-300 border-rose-500/30'
                      : 'bg-[#4E6E5D]/30 text-[#C9D6CD] border-[#4E6E5D]/50'
                  }`}>
                    {queryResult.execution_status === 'rejected' ? 'Blocked' : 'Validated'}
                  </span>
                </div>
                <button
                  onClick={handleCopySQL}
                  className="px-2.5 py-1 rounded bg-stone-700 hover:bg-stone-600 text-stone-200 text-xs flex items-center space-x-1 transition"
                >
                  {copied ? <Check className="w-3 h-3 text-[#8FB39E]" /> : <Copy className="w-3 h-3" />}
                  <span>{copied ? 'Copied' : 'Copy'}</span>
                </button>
              </div>
              <pre className="p-4 text-xs font-mono text-stone-100 overflow-x-auto leading-relaxed">
                <code>{queryResult.generated_sql}</code>
              </pre>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
