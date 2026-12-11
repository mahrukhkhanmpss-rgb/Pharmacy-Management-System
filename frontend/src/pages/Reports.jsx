import React, { useState, useEffect } from 'react';
import { 
  BarChart3, 
  Calendar, 
  Download, 
  Printer, 
  TrendingUp, 
  AlertTriangle, 
  Truck, 
  Users, 
  Pill, 
  DollarSign, 
  Sparkles,
  RotateCcw
} from 'lucide-react';
import api from '../api/axios';

const Reports = () => {
  const [activeTab, setActiveTab] = useState('daily-sales');
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(false);

  const reportsList = [
    { id: 'daily-sales', label: '1. Daily Sales Summary', endpoint: '/reports/daily-sales', icon: Calendar },
    { id: 'monthly-sales', label: '2. Monthly Sales & Payments', endpoint: '/reports/monthly-sales', icon: TrendingUp },
    { id: 'inventory-valuation', label: '3. Inventory Valuation', endpoint: '/reports/inventory-valuation', icon: Pill },
    { id: 'low-stock', label: '4. Low Stock Deficit Report', endpoint: '/reports/low-stock', icon: AlertTriangle },
    { id: 'expiry-alerts', label: '5. Expiry & Capital at Risk', endpoint: '/reports/expiry-alerts', icon: AlertTriangle },
    { id: 'top-selling', label: '6. Top 10 Best-Sellers', endpoint: '/reports/top-selling', icon: BarChart3 },
    { id: 'supplier-performance', label: '7. Supplier Procurement', endpoint: '/reports/supplier-performance', icon: Truck },
    { id: 'customer-loyalty', label: '8. Customer Loyalty & LTV', endpoint: '/reports/customer-loyalty', icon: Users },
    { id: 'category-profitability', label: '9. Profit Margin by Category', endpoint: '/reports/category-profitability', icon: DollarSign },
    { id: 'sales-returns', label: '10. Sales Returns & Refunds', endpoint: '/reports/sales-returns', icon: RotateCcw },
  ];

  const fetchReport = async (tabId) => {
    const report = reportsList.find((r) => r.id === tabId);
    if (!report) return;
    setLoading(true);
    try {
      const res = await api.get(report.endpoint);
      setData(res.data);
    } catch (err) {
      console.error(err);
      setData([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchReport(activeTab);
  }, [activeTab]);

  const handlePrint = () => {
    window.print();
  };

  const handleExportCSV = () => {
    if (data.length === 0) return;
    const headers = Object.keys(data[0]).join(',');
    const rows = data.map((row) =>
      Object.values(row)
        .map((val) => `"${val !== null && val !== undefined ? String(val).replace(/"/g, '""') : ''}"`)
        .join(',')
    );
    const csvContent = 'data:text/csv;charset=utf-8,' + [headers, ...rows].join('\n');
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement('a');
    link.setAttribute('href', encodedUri);
    link.setAttribute('download', `${activeTab}_report.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const formatKeyName = (key) => {
    return key
      .split('_')
      .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
      .join(' ');
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-white p-6 rounded-2xl border border-slate-200 shadow-sm no-print">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-bold text-slate-900 tracking-tight flex items-center gap-2">
              <BarChart3 className="w-5 h-5 text-teal-600" />
              University DBMS Analytical Reporting Center
            </h1>
            <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-teal-50 text-teal-700 border border-teal-200">
              Group 07 (25-Batch)
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Complies with university guidelines: SQL Server Views, multi-table JOINs, GROUP BY, HAVING, and subqueries.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={handleExportCSV}
            disabled={data.length === 0}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-semibold text-slate-700 bg-slate-50 hover:bg-slate-100 border border-slate-200 rounded-xl transition disabled:opacity-50"
          >
            <Download className="w-4 h-4 text-slate-500" />
            <span>Export CSV</span>
          </button>
          <button
            onClick={handlePrint}
            className="inline-flex items-center gap-1.5 px-4 py-2 text-xs font-semibold text-white bg-teal-600 hover:bg-teal-700 rounded-xl shadow-sm transition"
          >
            <Printer className="w-4 h-4" />
            <span>Print Report</span>
          </button>
        </div>
      </div>

      {/* Tabs Row */}
      <div className="flex gap-1.5 overflow-x-auto pb-1 no-print">
        {reportsList.map((r) => {
          const Icon = r.icon;
          const isActive = activeTab === r.id;
          return (
            <button
              key={r.id}
              onClick={() => setActiveTab(r.id)}
              className={`flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-semibold whitespace-nowrap transition ${
                isActive
                  ? 'bg-slate-900 text-white shadow-sm'
                  : 'bg-white text-slate-600 hover:bg-slate-50 border border-slate-200'
              }`}
            >
              <Icon className={`w-3.5 h-3.5 ${isActive ? 'text-teal-400' : 'text-slate-400'}`} />
              <span>{r.label}</span>
            </button>
          );
        })}
      </div>

      {/* Print Watermark Banner */}
      <div className="hidden print-only mb-6 text-center border-b pb-4">
        <h1 className="text-xl font-bold">PHARMACARE INVENTORY & SALES SYSTEM</h1>
        <p className="text-xs text-slate-600">Official University DBMS Project Report • Batch 25 Group 07</p>
        <p className="text-xs font-semibold text-slate-800 mt-1 uppercase">
          {reportsList.find((r) => r.id === activeTab)?.label}
        </p>
      </div>

      {/* Report Table Card */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        {loading ? (
          <div className="py-16 flex flex-col items-center justify-center gap-3">
            <div className="w-8 h-8 border-4 border-teal-600 border-t-transparent rounded-full animate-spin"></div>
            <p className="text-xs font-semibold text-slate-500">Executing complex SQL reporting query...</p>
          </div>
        ) : data.length === 0 ? (
          <div className="py-16 text-center text-slate-400 text-xs">
            No records returned from SQL Server for this report query.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 font-bold uppercase text-[10px]">
                <tr>
                  {Object.keys(data[0]).map((key) => (
                    <th key={key} className="py-3 px-4 whitespace-nowrap">
                      {formatKeyName(key)}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 font-mono">
                {data.map((row, idx) => (
                  <tr key={idx} className="hover:bg-slate-50/80 transition">
                    {Object.entries(row).map(([k, val], cellIdx) => {
                      const isNumber = typeof val === 'number' || (!isNaN(parseFloat(val)) && isFinite(val) && String(val).indexOf('-') !== 4);
                      const isPrice = k.includes('amount') || k.includes('revenue') || k.includes('cost') || k.includes('price') || k.includes('valuation') || k.includes('profit') || k.includes('spend');
                      return (
                        <td
                          key={cellIdx}
                          className={`py-3 px-4 whitespace-nowrap ${
                            cellIdx === 0
                              ? 'font-bold font-sans text-slate-900'
                              : isPrice
                              ? 'text-teal-700 font-bold'
                              : 'text-slate-700'
                          }`}
                        >
                          {val !== null && val !== undefined
                            ? isPrice && !isNaN(parseFloat(val))
                              ? `Rs. ${parseFloat(val).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
                              : String(val)
                            : '-'}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};

export default Reports;
