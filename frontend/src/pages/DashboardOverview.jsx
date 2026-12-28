import React from 'react';
import {
  ShoppingCart,
  Users,
  TrendingUp,
  ArrowRight,
  Database,
  ChevronRight
} from 'lucide-react';

const FEATURED_PROMPTS = [
  {
    question: "What are the top 5 products by revenue?",
    category: "Products"
  },
  {
    question: "Which region generated the highest sales?",
    category: "Regions"
  },
  {
    question: "What is the monthly revenue trend?",
    category: "Monthly Trend"
  },
  {
    question: "Show the top 10 customers by total spending.",
    category: "Customers"
  },
  {
    question: "Compare sales across different product categories.",
    category: "Categories"
  },
  {
    question: "What is the average order value?",
    category: "Orders"
  },
];

export default function DashboardOverview({ onSelectPrompt, onNavigateTab, history = [], schema = null }) {
  const getTableCount = (name) => {
    const t = schema?.tables?.find((tbl) => tbl.name === name);
    return t ? t.row_count : '—';
  };
  const tableCount = schema?.tables?.length ?? '—';

  return (
    <div className="space-y-10 max-w-5xl mx-auto py-2">
      {/* Clean Hero Section */}
      <div className="bg-white border border-stone-200 rounded-xl p-8 md:p-10 shadow-sm">
        <div className="max-w-2xl space-y-4">
          <h1 className="text-2xl sm:text-3xl font-semibold tracking-tight text-stone-900">
            Ask questions about your database in plain English
          </h1>
          <p className="text-sm sm:text-base text-stone-600 leading-relaxed">
            Type any business question and DataPilot will write a safe, read-only SQL query, run it on your data, and show you the table, chart, and summary.
          </p>
          <div className="pt-2 flex flex-wrap items-center gap-3">
            <button
              onClick={() => onNavigateTab('assistant')}
              className="px-5 py-2.5 rounded-lg bg-[#4E6E5D] hover:bg-[#3F5A4B] text-white font-medium text-sm flex items-center space-x-2 transition"
            >
              <span>Ask a Question</span>
              <ArrowRight className="w-4 h-4" />
            </button>
            <button
              onClick={() => onNavigateTab('schema')}
              className="px-5 py-2.5 rounded-lg bg-[#F2F1EC] hover:bg-stone-200/70 text-stone-800 border border-stone-300 font-medium text-sm flex items-center space-x-2 transition"
            >
              <Database className="w-4 h-4 text-stone-600" />
              <span>View Database Tables</span>
            </button>
          </div>
        </div>
      </div>

      {/* Simple Database Summary */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="p-5 rounded-xl bg-white border border-stone-200 space-y-1.5">
          <div className="flex items-center justify-between text-stone-500">
            <span className="text-xs font-medium">Tables</span>
            <Database className="w-4 h-4 text-[#4E6E5D]" />
          </div>
          <div className="text-2xl font-semibold text-stone-900">{tableCount}</div>
        </div>

        <div className="p-5 rounded-xl bg-white border border-stone-200 space-y-1.5">
          <div className="flex items-center justify-between text-stone-500">
            <span className="text-xs font-medium">Orders</span>
            <ShoppingCart className="w-4 h-4 text-[#4E6E5D]" />
          </div>
          <div className="text-2xl font-semibold text-stone-900">{getTableCount('orders')}</div>
        </div>

        <div className="p-5 rounded-xl bg-white border border-stone-200 space-y-1.5">
          <div className="flex items-center justify-between text-stone-500">
            <span className="text-xs font-medium">Customers</span>
            <Users className="w-4 h-4 text-[#4E6E5D]" />
          </div>
          <div className="text-2xl font-semibold text-stone-900">{getTableCount('customers')}</div>
        </div>

        <div className="p-5 rounded-xl bg-white border border-stone-200 space-y-1.5">
          <div className="flex items-center justify-between text-stone-500">
            <span className="text-xs font-medium">Products</span>
            <TrendingUp className="w-4 h-4 text-[#4E6E5D]" />
          </div>
          <div className="text-2xl font-semibold text-stone-900">{getTableCount('products')}</div>
        </div>
      </div>

      {/* Quick Start Questions */}
      <div className="space-y-4">
        <div>
          <h2 className="text-base font-semibold text-stone-900">Try a sample question</h2>
          <p className="text-xs text-stone-500 mt-0.5">Click any card to run it immediately.</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {FEATURED_PROMPTS.map((prompt, idx) => (
            <button
              key={idx}
              type="button"
              onClick={() => onSelectPrompt(prompt.question)}
              className="group text-left p-5 rounded-xl bg-white border border-stone-200 hover:border-[#4E6E5D] hover:bg-[#FAFBF9] transition flex flex-col justify-between space-y-4"
            >
              <div className="space-y-2">
                <span className="text-[11px] font-medium uppercase tracking-wider text-[#4E6E5D]">
                  {prompt.category}
                </span>
                <p className="text-sm font-medium text-stone-900 leading-snug">
                  "{prompt.question}"
                </p>
              </div>
              <div className="flex items-center justify-between text-xs text-stone-500 pt-2 border-t border-stone-100">
                <span className="group-hover:text-stone-800 transition">Run question</span>
                <ChevronRight className="w-4 h-4 text-stone-400 group-hover:translate-x-0.5 group-hover:text-[#4E6E5D] transition" />
              </div>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
