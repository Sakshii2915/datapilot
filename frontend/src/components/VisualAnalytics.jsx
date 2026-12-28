import React, { useState, useMemo, useEffect } from 'react';
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  AreaChart,
  Area,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer
} from 'recharts';
import {
  BarChart3,
  LineChart as LineIcon,
  PieChart as PieIcon,
  AreaChart as AreaIcon,
  AlertCircle
} from 'lucide-react';

const COLORS = [
  '#4E6E5D', // Muted Sage
  '#2C3E35', // Subtle Charcoal Green
  '#7A8B7B', // Soft Moss
  '#A67C52', // Warm Ochre
  '#5C6B73', // Muted Slate
  '#8C5A5A', // Muted Terracotta
  '#6B705C', // Olive Gray
  '#3D5A6C', // Steel Blue-Gray
];

export default function VisualAnalytics({ queryResult }) {
  const columns = queryResult?.columns || [];
  const rows = queryResult?.rows || [];

  // Identify column data types
  const { categoricalCols, numericCols } = useMemo(() => {
    if (!rows.length || !columns.length) {
      return { categoricalCols: [], numericCols: [] };
    }
    const sample = rows[0];
    const cat = [];
    const num = [];

    columns.forEach((col) => {
      const val = sample[col];
      if (typeof val === 'number') {
        num.push(col);
      } else {
        cat.push(col);
      }
    });

    return { categoricalCols: cat, numericCols: num };
  }, [columns, rows]);

  const [chartType, setChartType] = useState('bar');
  const [xAxisKey, setXAxisKey] = useState('');
  const [yAxisKey, setYAxisKey] = useState('');

  useEffect(() => {
    if (categoricalCols.length > 0 && numericCols.length > 0) {
      const isDate = categoricalCols.some((c) =>
        c.toLowerCase().includes('date') || c.toLowerCase().includes('month') || c.toLowerCase().includes('day')
      );
      if (isDate) {
        setChartType('line');
        const dateCol = categoricalCols.find((c) =>
          c.toLowerCase().includes('date') || c.toLowerCase().includes('month')
        );
        setXAxisKey(dateCol || categoricalCols[0]);
      } else {
        setChartType('bar');
        setXAxisKey(categoricalCols[0]);
      }
      setYAxisKey(numericCols[0]);
    } else if (columns.length >= 2) {
      setXAxisKey(columns[0]);
      setYAxisKey(columns[1]);
    }
  }, [categoricalCols, numericCols, columns]);

  // Format chart data (top 20 points for readability)
  const chartData = useMemo(() => {
    const mapped = rows.slice(0, 20).map((r) => ({
      ...r,
      [xAxisKey]: String(r[xAxisKey] ?? ''),
      [yAxisKey]: typeof r[yAxisKey] === 'number' ? r[yAxisKey] : parseFloat(r[yAxisKey]) || 0,
    }));

    // Ensure time-series month/date axes plot chronologically left-to-right
    const isTimeAxis =
      xAxisKey &&
      (xAxisKey.toLowerCase().includes('month') || xAxisKey.toLowerCase().includes('date'));
    if (isTimeAxis && mapped.length > 1 && mapped.every((d) => /^\d{4}-\d{2}/.test(d[xAxisKey]))) {
      mapped.sort((a, b) => a[xAxisKey].localeCompare(b[xAxisKey]));
    }
    return mapped;
  }, [rows, xAxisKey, yAxisKey]);

  if (!queryResult || queryResult.execution_status !== 'success' || rows.length === 0) {
    return (
      <div className="bg-white border border-stone-200 rounded-xl p-12 text-center max-w-4xl mx-auto my-8 shadow-sm">
        <BarChart3 className="w-10 h-10 text-stone-400 mx-auto mb-3" />
        <h3 className="text-base font-semibold text-stone-900 mb-1">No Visual Data Available</h3>
        <p className="text-sm text-stone-500 max-w-md mx-auto">
          Execute an analytics query with numeric metrics (e.g. revenue, order count) to generate charts.
        </p>
      </div>
    );
  }

  const hasNumeric = numericCols.length > 0;

  return (
    <div className="space-y-4 max-w-7xl mx-auto">
      {/* Active Query Context Banner */}
      <div className="flex flex-wrap items-center justify-between gap-2 bg-white border border-stone-200 rounded-xl px-4 py-3 text-xs shadow-sm">
        <div className="flex items-center space-x-2 text-stone-600 truncate">
          <span className="text-[#4E6E5D] font-semibold uppercase tracking-wider shrink-0">Active Query:</span>
          <span className="text-stone-900 font-medium truncate">"{queryResult.question}"</span>
        </div>
        <span className="text-stone-500 font-mono shrink-0">{rows.length} data point(s)</span>
      </div>

      {/* Controls Bar */}
      <div className="flex flex-wrap items-center justify-between gap-4 bg-white border border-stone-200 rounded-xl p-4 shadow-sm">
        {/* Chart Type Selector */}
        <div className="flex items-center space-x-2">
          <span className="text-xs font-semibold text-stone-500 uppercase tracking-wider mr-1">
            Chart Type:
          </span>
          <div className="flex items-center bg-[#F2F1EC] p-1 rounded-lg border border-stone-200 space-x-1">
            <button
              onClick={() => setChartType('bar')}
              className={`px-3 py-1.5 rounded-md text-xs font-medium flex items-center space-x-1.5 transition ${
                chartType === 'bar' ? 'bg-[#4E6E5D] text-white shadow-sm' : 'text-stone-600 hover:text-stone-900'
              }`}
            >
              <BarChart3 className="w-3.5 h-3.5" />
              <span>Bar</span>
            </button>
            <button
              onClick={() => setChartType('line')}
              className={`px-3 py-1.5 rounded-md text-xs font-medium flex items-center space-x-1.5 transition ${
                chartType === 'line' ? 'bg-[#4E6E5D] text-white shadow-sm' : 'text-stone-600 hover:text-stone-900'
              }`}
            >
              <LineIcon className="w-3.5 h-3.5" />
              <span>Line</span>
            </button>
            <button
              onClick={() => setChartType('area')}
              className={`px-3 py-1.5 rounded-md text-xs font-medium flex items-center space-x-1.5 transition ${
                chartType === 'area' ? 'bg-[#4E6E5D] text-white shadow-sm' : 'text-stone-600 hover:text-stone-900'
              }`}
            >
              <AreaIcon className="w-3.5 h-3.5" />
              <span>Area</span>
            </button>
            <button
              onClick={() => setChartType('pie')}
              className={`px-3 py-1.5 rounded-md text-xs font-medium flex items-center space-x-1.5 transition ${
                chartType === 'pie' ? 'bg-[#4E6E5D] text-white shadow-sm' : 'text-stone-600 hover:text-stone-900'
              }`}
            >
              <PieIcon className="w-3.5 h-3.5" />
              <span>Pie</span>
            </button>
          </div>
        </div>

        {/* Axis Dimension & Metric Selectors */}
        <div className="flex items-center space-x-4">
          <div className="flex items-center space-x-2 text-xs">
            <span className="text-stone-500">Dimension (X):</span>
            <select
              value={xAxisKey}
              onChange={(e) => setXAxisKey(e.target.value)}
              className="bg-stone-50 border border-stone-300 rounded-lg px-2.5 py-1.5 text-xs text-stone-900 focus:outline-none focus:ring-1 focus:ring-teal-600"
            >
              {columns.map((col) => (
                <option key={col} value={col}>
                  {col}
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-center space-x-2 text-xs">
            <span className="text-stone-500">Metric (Y):</span>
            <select
              value={yAxisKey}
              onChange={(e) => setYAxisKey(e.target.value)}
              className="bg-stone-50 border border-stone-300 rounded-lg px-2.5 py-1.5 text-xs text-stone-900 focus:outline-none focus:ring-1 focus:ring-teal-600"
            >
              {numericCols.length > 0 ? (
                numericCols.map((col) => (
                  <option key={col} value={col}>
                    {col}
                  </option>
                ))
              ) : (
                columns.map((col) => (
                  <option key={col} value={col}>
                    {col}
                  </option>
                ))
              )}
            </select>
          </div>
        </div>
      </div>

      {/* Chart Canvas Card */}
      <div className="bg-white border border-stone-200 rounded-xl p-6 shadow-sm relative min-h-[440px] flex flex-col justify-center">
        {!hasNumeric ? (
          <div className="text-center py-12">
            <AlertCircle className="w-10 h-10 text-amber-600 mx-auto mb-2" />
            <h4 className="text-base font-semibold text-stone-900">No Numeric Values to Chart</h4>
            <p className="text-xs text-stone-500 max-w-sm mx-auto mt-1">
              The returned dataset consists solely of text columns. To render numerical charts, ask a question involving revenue, sums, or counts.
            </p>
          </div>
        ) : (
          <div className="w-full h-[400px]">
            <ResponsiveContainer width="100%" height="100%">
              {chartType === 'bar' ? (
                <BarChart data={chartData} margin={{ top: 20, right: 30, left: 20, bottom: 60 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e7e5e4" vertical={false} />
                  <XAxis
                    dataKey={xAxisKey}
                    stroke="#78716c"
                    tick={{ fill: '#57534e', fontSize: 11 }}
                    angle={-35}
                    textAnchor="end"
                    interval={0}
                  />
                  <YAxis
                    stroke="#78716c"
                    tick={{ fill: '#57534e', fontSize: 11 }}
                    tickFormatter={(val) => val >= 1000 ? `${(val / 1000).toFixed(1)}k` : val}
                  />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#ffffff', borderColor: '#d6d3d1', borderRadius: '8px', color: '#1c1917', fontSize: '12px' }}
                    formatter={(val) => [typeof val === 'number' ? val.toLocaleString() : val, yAxisKey]}
                  />
                  <Legend wrapperStyle={{ paddingTop: '20px', fontSize: '12px' }} />
                  <Bar dataKey={yAxisKey} fill="#4E6E5D" radius={[4, 4, 0, 0]} name={yAxisKey.replace('_', ' ').toUpperCase()} />
                </BarChart>
              ) : chartType === 'line' ? (
                <LineChart data={chartData} margin={{ top: 20, right: 30, left: 20, bottom: 60 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e7e5e4" vertical={false} />
                  <XAxis
                    dataKey={xAxisKey}
                    stroke="#78716c"
                    tick={{ fill: '#57534e', fontSize: 11 }}
                    angle={-35}
                    textAnchor="end"
                    interval={0}
                  />
                  <YAxis
                    stroke="#78716c"
                    tick={{ fill: '#57534e', fontSize: 11 }}
                    tickFormatter={(val) => val >= 1000 ? `${(val / 1000).toFixed(1)}k` : val}
                  />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#ffffff', borderColor: '#d6d3d1', borderRadius: '8px', color: '#1c1917', fontSize: '12px' }}
                    formatter={(val) => [typeof val === 'number' ? val.toLocaleString() : val, yAxisKey]}
                  />
                  <Legend wrapperStyle={{ paddingTop: '20px', fontSize: '12px' }} />
                  <Line type="monotone" dataKey={yAxisKey} stroke="#4E6E5D" strokeWidth={2.5} dot={{ r: 4, fill: '#4E6E5D' }} activeDot={{ r: 6 }} name={yAxisKey.replace('_', ' ').toUpperCase()} />
                </LineChart>
              ) : chartType === 'area' ? (
                <AreaChart data={chartData} margin={{ top: 20, right: 30, left: 20, bottom: 60 }}>
                  <defs>
                    <linearGradient id="areaGradient" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#4E6E5D" stopOpacity={0.25} />
                      <stop offset="95%" stopColor="#4E6E5D" stopOpacity={0.02} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e7e5e4" vertical={false} />
                  <XAxis
                    dataKey={xAxisKey}
                    stroke="#78716c"
                    tick={{ fill: '#57534e', fontSize: 11 }}
                    angle={-35}
                    textAnchor="end"
                    interval={0}
                  />
                  <YAxis
                    stroke="#78716c"
                    tick={{ fill: '#57534e', fontSize: 11 }}
                    tickFormatter={(val) => val >= 1000 ? `${(val / 1000).toFixed(1)}k` : val}
                  />
                  <Tooltip
                    contentStyle={{ backgroundColor: '#ffffff', borderColor: '#d6d3d1', borderRadius: '8px', color: '#1c1917', fontSize: '12px' }}
                    formatter={(val) => [typeof val === 'number' ? val.toLocaleString() : val, yAxisKey]}
                  />
                  <Legend wrapperStyle={{ paddingTop: '20px', fontSize: '12px' }} />
                  <Area type="monotone" dataKey={yAxisKey} stroke="#4E6E5D" strokeWidth={2} fillOpacity={1} fill="url(#areaGradient)" name={yAxisKey.replace('_', ' ').toUpperCase()} />
                </AreaChart>
              ) : (
                <PieChart>
                  <Tooltip
                    contentStyle={{ backgroundColor: '#ffffff', borderColor: '#d6d3d1', borderRadius: '8px', color: '#1c1917', fontSize: '12px' }}
                    formatter={(val) => [typeof val === 'number' ? val.toLocaleString() : val, yAxisKey]}
                  />
                  <Legend wrapperStyle={{ fontSize: '12px' }} />
                  <Pie
                    data={chartData}
                    dataKey={yAxisKey}
                    nameKey={xAxisKey}
                    cx="50%"
                    cy="50%"
                    outerRadius={130}
                    label={({ name, percent }) => `${name} (${(percent * 100).toFixed(0)}%)`}
                    labelLine={false}
                  >
                    {chartData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                </PieChart>
              )}
            </ResponsiveContainer>
          </div>
        )}
      </div>
    </div>
  );
}
