import React from 'react';
import { Database, RefreshCw } from 'lucide-react';

export default function Navbar({ health, onRefreshSchema, isRefreshing }) {
  const isDbConnected = health?.database === 'connected';
  const llmMode = health?.llm_mode || 'Connecting...';
  const isUnavailable = llmMode.toLowerCase().includes('unavailable');

  return (
    <header className="h-16 border-b border-stone-200 bg-[#FAF9F6] px-6 flex items-center justify-between sticky top-0 z-40">
      {/* Brand */}
      <div className="flex items-center space-x-3">
        <div className="h-9 w-9 rounded-lg bg-[#2C332E] flex items-center justify-center">
          <Database className="w-4 h-4 text-[#FAF9F6]" />
        </div>
        <div>
          <span className="font-semibold text-base tracking-tight text-stone-900">
            DataPilot
          </span>
          <p className="text-xs text-stone-500 hidden sm:block">
            Ask questions about your data in plain English
          </p>
        </div>
      </div>

      {/* Simple Status & Refresh */}
      <div className="flex items-center space-x-3">
        <div
          title={health?.llm_error || llmMode}
          className="hidden sm:flex items-center space-x-2 px-3 py-1.5 rounded-lg bg-[#F2F1EC] border border-stone-200 text-xs text-stone-700"
        >
          <span
            className={`w-2 h-2 rounded-full ${
              !isDbConnected || isUnavailable ? 'bg-rose-600' : 'bg-[#527362]'
            }`}
          />
          <span>{health?.database_type || 'Database'}</span>
          <span className="text-stone-300">•</span>
          <span className="font-medium text-stone-800">{llmMode}</span>
        </div>

        <button
          onClick={onRefreshSchema}
          disabled={isRefreshing}
          title="Refresh database schema"
          className="px-3 py-1.5 rounded-lg bg-white hover:bg-stone-100 text-stone-700 border border-stone-300 text-xs font-medium flex items-center space-x-1.5 transition disabled:opacity-50"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isRefreshing ? 'animate-spin text-[#527362]' : ''}`} />
          <span className="hidden sm:inline">Refresh</span>
        </button>
      </div>
    </header>
  );
}
