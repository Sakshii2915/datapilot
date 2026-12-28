import React, { useState } from 'react';
import {
  Database,
  Key,
  Link2,
  Table2,
  RefreshCw,
  Tag,
  Layers,
  ArrowRight
} from 'lucide-react';

export default function SchemaExplorer({ schema, onRefreshSchema, isRefreshing }) {
  const tables = schema?.tables || [];
  const relationships = schema?.relationships || [];
  const [selectedTableName, setSelectedTableName] = useState(tables[0]?.name || 'customers');

  const selectedTable = tables.find((t) => t.name === selectedTableName) || tables[0];

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      {/* Header bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 bg-white border border-stone-200 rounded-xl p-5">
        <div className="flex items-center space-x-3">
          <div className="p-2 rounded-lg bg-[#E9EFEA] text-[#4E6E5D] border border-[#C9D6CD]">
            <Database className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-base font-semibold text-stone-900">Database Tables</h2>
            <p className="text-xs text-stone-500">{schema?.schema_summary || 'Tables, columns, and sample values'}</p>
          </div>
        </div>

        <button
          onClick={onRefreshSchema}
          disabled={isRefreshing}
          className="px-3.5 py-1.5 rounded-lg bg-[#FAF9F6] hover:bg-[#F2F1EC] text-stone-700 border border-stone-300 text-xs font-medium flex items-center space-x-1.5 transition disabled:opacity-50"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isRefreshing ? 'animate-spin text-[#4E6E5D]' : ''}`} />
          <span>Refresh</span>
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Table Selector Cards */}
        <div className="lg:col-span-1 space-y-2">
          <div className="text-xs font-semibold uppercase tracking-wider text-stone-500 px-1 mb-2">
            Tables ({tables.length})
          </div>
          <div className="space-y-1.5">
            {tables.map((tbl) => {
              const isSelected = tbl.name === selectedTable?.name;
              return (
                <button
                  key={tbl.name}
                  onClick={() => setSelectedTableName(tbl.name)}
                  className={`w-full text-left p-3 rounded-lg border transition flex items-center justify-between ${
                    isSelected
                      ? 'bg-[#E9EFEA] border-[#C9D6CD] text-[#2C3E35] font-medium'
                      : 'bg-white border-stone-200 text-stone-700 hover:bg-[#F2F1EC]'
                  }`}
                >
                  <div className="flex items-center space-x-2.5">
                    <Table2 className={`w-4 h-4 ${isSelected ? 'text-[#4E6E5D]' : 'text-stone-400'}`} />
                    <span className="text-sm font-medium">{tbl.name}</span>
                  </div>
                  <span className="text-xs px-2 py-0.5 rounded-full bg-[#FAF9F6] text-stone-600 font-mono border border-stone-200">
                    {tbl.row_count}
                  </span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Selected Table Deep Dive */}
        <div className="lg:col-span-3 space-y-5">
          {selectedTable ? (
            <div className="bg-white border border-stone-200 rounded-xl overflow-hidden">
              {/* Table Info Banner */}
              <div className="bg-[#FAF9F6] px-6 py-4 border-b border-stone-200 flex items-center justify-between">
                <div>
                  <div className="flex items-center space-x-2">
                    <h3 className="text-lg font-bold text-stone-900 font-mono">{selectedTable.name}</h3>
                    <span className="text-xs px-2.5 py-0.5 rounded-full bg-[#E9EFEA] border border-[#C9D6CD] text-[#2C3E35] font-mono">
                      {selectedTable.row_count} rows
                    </span>
                  </div>
                  <p className="text-xs text-stone-500 mt-0.5">
                    {selectedTable.columns.length} columns • {selectedTable.primary_keys.length} primary key
                  </p>
                </div>
              </div>

              {/* Columns Table */}
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs text-stone-700">
                  <thead className="bg-[#F2F1EC] border-b border-stone-200 text-[11px] font-semibold uppercase tracking-wider text-stone-600">
                    <tr>
                      <th className="py-2.5 px-4">Column Name</th>
                      <th className="py-2.5 px-4">Data Type</th>
                      <th className="py-2.5 px-4">Key / Link</th>
                      <th className="py-2.5 px-4">Nullable</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-stone-100 font-mono">
                    {selectedTable.columns.map((col) => (
                      <tr key={col.name} className="hover:bg-[#FAF9F6] transition">
                        <td className="py-2.5 px-4 font-semibold text-stone-900">
                          <div className="flex items-center space-x-1.5">
                            {col.primary_key && <Key className="w-3.5 h-3.5 text-amber-600" />}
                            {col.foreign_key && <Link2 className="w-3.5 h-3.5 text-[#4E6E5D]" />}
                            <span>{col.name}</span>
                          </div>
                        </td>
                        <td className="py-2.5 px-4 text-stone-600">{col.type}</td>
                        <td className="py-2.5 px-4">
                          {col.primary_key ? (
                            <span className="px-2 py-0.5 rounded bg-amber-50 border border-amber-200 text-amber-800 text-[10px]">
                              PRIMARY KEY
                            </span>
                          ) : col.foreign_key ? (
                            <span className="px-2 py-0.5 rounded bg-[#E9EFEA] border border-[#C9D6CD] text-[#2C3E35] text-[10px]">
                              FK → {col.foreign_key}
                            </span>
                          ) : (
                            <span className="text-stone-400 font-sans text-[11px]">—</span>
                          )}
                        </td>
                        <td className="py-2.5 px-4 text-stone-500 font-sans">
                          {col.nullable ? 'YES' : 'NO'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {/* Sample Categorical Values */}
              {selectedTable.sample_values && Object.keys(selectedTable.sample_values).length > 0 && (
                <div className="p-5 border-t border-stone-200 bg-[#FAF9F6] space-y-3">
                  <div className="text-xs font-semibold text-stone-700 flex items-center space-x-1.5 uppercase tracking-wider">
                    <Tag className="w-3.5 h-3.5 text-[#4E6E5D]" />
                    <span>Sample Values</span>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {Object.entries(selectedTable.sample_values).map(([colName, vals]) => (
                      <div key={colName} className="p-3 rounded-lg bg-white border border-stone-200 space-y-1.5">
                        <span className="text-xs font-mono text-[#2C3E35] font-semibold">{colName}:</span>
                        <div className="flex flex-wrap gap-1">
                          {vals.map((v, i) => (
                            <span key={i} className="text-[11px] px-2 py-0.5 rounded bg-[#F2F1EC] border border-stone-200 text-stone-700">
                              {String(v)}
                            </span>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="p-8 text-center text-stone-500 bg-white rounded-xl border border-stone-200">
              Select a table from the left to view its details.
            </div>
          )}

          {/* Relational Join Paths Card */}
          <div className="bg-white border border-stone-200 rounded-xl p-5 space-y-3">
            <div className="text-xs font-semibold text-stone-700 uppercase tracking-wider flex items-center space-x-2">
              <Layers className="w-4 h-4 text-[#4E6E5D]" />
              <span>Table Relationships</span>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-xs font-mono">
              {relationships.map((rel, idx) => (
                <div key={idx} className="p-2.5 rounded-lg bg-[#FAF9F6] border border-stone-200 flex items-center justify-between text-stone-700">
                  <span className="text-stone-900 font-medium">{rel.source_table}.{rel.source_column}</span>
                  <ArrowRight className="w-3.5 h-3.5 text-stone-400 mx-2 shrink-0" />
                  <span className="text-[#2C3E35] font-medium">{rel.target_table}.{rel.target_column}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
