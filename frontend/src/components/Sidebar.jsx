import React from 'react';
import {
  LayoutDashboard,
  MessageSquare,
  Table,
  BarChart3,
  Database,
  History,
  ShieldCheck
} from 'lucide-react';

export default function Sidebar({ activeTab, setActiveTab, historyCount = 0 }) {
  const navItems = [
    { id: 'dashboard', label: 'Overview', icon: LayoutDashboard },
    { id: 'assistant', label: 'Ask Data', icon: MessageSquare },
    { id: 'explorer', label: 'Data Table', icon: Table },
    { id: 'analytics', label: 'Charts', icon: BarChart3 },
    { id: 'schema', label: 'Database Tables', icon: Database },
    { id: 'history', label: 'History', icon: History, count: historyCount },
  ];

  return (
    <aside className="w-56 border-r border-stone-200 bg-[#FAF9F6] flex flex-col justify-between shrink-0 h-[calc(100vh-4rem)]">
      <div className="p-4 space-y-1.5">
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setActiveTab(item.id)}
              className={`w-full flex items-center justify-between px-3 py-2.5 rounded-lg text-sm transition-colors ${
                isActive
                  ? 'bg-[#E9EFEA] text-[#2C3E35] font-semibold border border-[#C9D6CD]'
                  : 'text-stone-600 hover:text-stone-900 hover:bg-stone-200/50 font-medium border border-transparent'
              }`}
            >
              <div className="flex items-center space-x-2.5">
                <Icon className={`w-4 h-4 ${isActive ? 'text-[#4E6E5D]' : 'text-stone-400'}`} />
                <span>{item.label}</span>
              </div>
              {item.count !== undefined && item.count > 0 && (
                <span className="text-xs px-2 py-0.5 rounded-full bg-white text-stone-600 font-mono border border-stone-200">
                  {item.count}
                </span>
              )}
            </button>
          );
        })}
      </div>

      <div className="p-4 border-t border-stone-200">
        <div className="rounded-lg p-3 bg-[#F2F1EC] border border-stone-200 space-y-1">
          <div className="flex items-center space-x-1.5 text-xs text-stone-800 font-medium">
            <ShieldCheck className="w-3.5 h-3.5 text-[#4E6E5D]" />
            <span>Read-Only Protected</span>
          </div>
          <p className="text-[11px] text-stone-500 leading-relaxed">
            Only safe SELECT queries are allowed.
          </p>
        </div>
      </div>
    </aside>
  );
}
