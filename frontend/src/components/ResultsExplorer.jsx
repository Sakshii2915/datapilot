import React, { useState, useMemo } from 'react';
import {
  Download,
  Search,
  ArrowUpDown,
  ChevronLeft,
  ChevronRight,
  Clock,
  Database,
  FileSpreadsheet
} from 'lucide-react';

export default function ResultsExplorer({ queryResult }) {
  const [searchTerm, setSearchTerm] = useState('');
  const [sortCol, setSortCol] = useState(null);
  const [sortAsc, setSortAsc] = useState(true);
  const [pageSize, setPageSize] = useState(10);
  const [currentPage, setCurrentPage] = useState(1);

  const columns = queryResult?.columns || [];
  const rawRows = queryResult?.rows || [];

  // Filtered & Sorted Rows
  const processedRows = useMemo(() => {
    let rows = [...rawRows];

    if (searchTerm.trim()) {
      const term = searchTerm.toLowerCase();
      rows = rows.filter((r) =>
        Object.values(r).some((v) => v !== null && String(v).toLowerCase().includes(term))
      );
    }

    if (sortCol) {
      rows.sort((a, b) => {
        const valA = a[sortCol];
        const valB = b[sortCol];
        if (valA === valB) return 0;
        if (valA === null || valA === undefined) return 1;
        if (valB === null || valB === undefined) return -1;
        if (typeof valA === 'number' && typeof valB === 'number') {
          return sortAsc ? valA - valB : valB - valA;
        }
        return sortAsc
          ? String(valA).localeCompare(String(valB))
          : String(valB).localeCompare(String(valA));
      });
    }

    return rows;
  }, [rawRows, searchTerm, sortCol, sortAsc]);

  // Pagination
  const totalPages = Math.max(1, Math.ceil(processedRows.length / pageSize));
  const paginatedRows = useMemo(() => {
    const start = (currentPage - 1) * pageSize;
    return processedRows.slice(start, start + pageSize);
  }, [processedRows, currentPage, pageSize]);

  const handleSort = (col) => {
    if (sortCol === col) {
      if (sortAsc) {
        setSortAsc(false);
      } else {
        setSortCol(null);
        setSortAsc(true);
      }
    } else {
      setSortCol(col);
      setSortAsc(true);
    }
  };

  const downloadCSV = () => {
    if (!columns.length || !rawRows.length) return;

    const headers = columns.join(',');
    const rowsCSV = rawRows.map((row) =>
      columns
        .map((col) => {
          const val = row[col] === null || row[col] === undefined ? '' : String(row[col]);
          return `"${val.replace(/"/g, '""')}"`;
        })
        .join(',')
    );

    const csvContent = 'data:text/csv;charset=utf-8,' + [headers, ...rowsCSV].join('\n');
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement('a');
    link.setAttribute('href', encodedUri);
    link.setAttribute('download', `datapilot_export_${Date.now()}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  if (!queryResult || queryResult.execution_status !== 'success') {
    return (
      <div className="bg-white border border-stone-200 rounded-xl p-12 text-center max-w-4xl mx-auto my-8">
        <Database className="w-10 h-10 text-stone-400 mx-auto mb-3" />
        <h3 className="text-base font-semibold text-stone-900 mb-1">No Data Yet</h3>
        <p className="text-sm text-stone-500 max-w-md mx-auto">
          Ask a question in Ask Data first to see the table of results here.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      {/* Table Header Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 bg-white border border-stone-200 rounded-xl p-5">
        <div className="flex items-center space-x-3">
          <div className="p-2 rounded-lg bg-[#E9EFEA] text-[#4E6E5D] border border-[#C9D6CD]">
            <FileSpreadsheet className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-base font-semibold text-stone-900">Data Table</h2>
            <div className="flex items-center space-x-2 text-xs text-stone-500">
              <span>{rawRows.length} rows</span>
              <span>•</span>
              <span>{columns.length} columns</span>
              <span>•</span>
              <span className="flex items-center space-x-1">
                <Clock className="w-3 h-3" />
                <span>{queryResult.execution_time_ms} ms</span>
              </span>
            </div>
          </div>
        </div>

        {/* Search & Export Actions */}
        <div className="flex items-center space-x-3">
          <div className="relative">
            <Search className="w-4 h-4 text-stone-400 absolute left-3 top-2" />
            <input
              type="text"
              placeholder="Search rows..."
              value={searchTerm}
              onChange={(e) => {
                setSearchTerm(e.target.value);
                setCurrentPage(1);
              }}
              className="bg-[#FAF9F6] border border-stone-300 rounded-lg pl-9 pr-3 py-1.5 text-xs text-stone-900 placeholder-stone-400 focus:outline-none focus:ring-1 focus:ring-[#4E6E5D]"
            />
          </div>

          <button
            onClick={downloadCSV}
            className="px-3.5 py-1.5 rounded-lg bg-[#4E6E5D] hover:bg-[#3F5A4B] text-white text-xs font-medium flex items-center space-x-1.5 transition"
          >
            <Download className="w-3.5 h-3.5" />
            <span>Download CSV</span>
          </button>
        </div>
      </div>

      {/* Interactive Data Table */}
      <div className="bg-white border border-stone-200 rounded-xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-stone-700">
            <thead className="bg-[#F2F1EC] border-b border-stone-200 text-[11px] font-semibold uppercase tracking-wider text-stone-600">
              <tr>
                <th className="py-3 px-4 w-12 text-stone-400">#</th>
                {columns.map((col) => (
                  <th
                    key={col}
                    onClick={() => handleSort(col)}
                    className="py-3 px-4 cursor-pointer hover:text-stone-900 transition select-none"
                  >
                    <div className="flex items-center space-x-1.5">
                      <span>{col}</span>
                      <ArrowUpDown className="w-3 h-3 text-stone-400 hover:text-stone-700" />
                      {sortCol === col && (
                        <span className="text-[#4E6E5D] font-mono text-[10px]">
                          {sortAsc ? '▲' : '▼'}
                        </span>
                      )}
                    </div>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-stone-100 font-mono">
              {paginatedRows.length === 0 ? (
                <tr>
                  <td colSpan={columns.length + 1} className="py-8 text-center text-stone-500">
                    No matching records found.
                  </td>
                </tr>
              ) : (
                paginatedRows.map((row, idx) => (
                  <tr key={idx} className="hover:bg-[#FAF9F6] transition">
                    <td className="py-2.5 px-4 text-stone-400 text-[11px]">
                      {(currentPage - 1) * pageSize + idx + 1}
                    </td>
                    {columns.map((col) => {
                      const val = row[col];
                      const isNum = typeof val === 'number';
                      return (
                        <td key={col} className={`py-2.5 px-4 ${isNum ? 'text-[#2C3E35] font-medium' : 'text-stone-800'}`}>
                          {val === null || val === undefined ? (
                            <span className="text-stone-400 italic font-sans text-[11px]">null</span>
                          ) : isNum ? (
                            val.toLocaleString()
                          ) : (
                            String(val)
                          )}
                        </td>
                      );
                    })}
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination Footer */}
        <div className="bg-[#FAF9F6] px-4 py-3 border-t border-stone-200 flex items-center justify-between text-xs text-stone-600">
          <div className="flex items-center space-x-2">
            <span>Show</span>
            <select
              value={pageSize}
              onChange={(e) => {
                setPageSize(Number(e.target.value));
                setCurrentPage(1);
              }}
              className="bg-white border border-stone-300 rounded px-2 py-1 text-xs text-stone-700 focus:outline-none"
            >
              <option value={10}>10</option>
              <option value={25}>25</option>
              <option value={50}>50</option>
            </select>
            <span>rows per page</span>
          </div>

          <div className="flex items-center space-x-3">
            <span>
              Page <strong className="text-stone-900">{currentPage}</strong> of{' '}
              <strong className="text-stone-900">{totalPages}</strong>
            </span>
            <div className="flex items-center space-x-1">
              <button
                onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                disabled={currentPage === 1}
                className="p-1 rounded bg-white border border-stone-300 hover:bg-stone-100 disabled:opacity-40 disabled:cursor-not-allowed text-stone-700"
              >
                <ChevronLeft className="w-4 h-4" />
              </button>
              <button
                onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                disabled={currentPage === totalPages}
                className="p-1 rounded bg-white border border-stone-300 hover:bg-stone-100 disabled:opacity-40 disabled:cursor-not-allowed text-stone-700"
              >
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
