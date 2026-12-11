import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { 
  DollarSign, 
  ShoppingCart, 
  Pill, 
  AlertTriangle, 
  TrendingUp, 
  Users, 
  Truck, 
  Package, 
  Calendar, 
  ArrowUpRight, 
  ArrowDownRight,
  Sparkles,
  RefreshCw
} from 'lucide-react';
import { 
  AreaChart, Area, BarChart, Bar, PieChart, Pie, Cell, 
  XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend 
} from 'recharts';
import api from '../api/axios';

const COLORS = ['#0d9488', '#0284c7', '#8b5cf6', '#ec4899', '#f59e0b', '#10b981', '#64748b'];

const Dashboard = () => {
  const [stats, setStats] = useState(null);
  const [dailySales, setDailySales] = useState([]);
  const [categorySales, setCategorySales] = useState([]);
  const [topMeds, setTopMeds] = useState([]);
  const [demandForecast, setDemandForecast] = useState([]);
  const [loading, setLoading] = useState(true);

  const fetchDashboardData = async () => {
    setLoading(true);
    try {
      const [statsRes, dailyRes, catRes, topRes, forecastRes] = await Promise.all([
        api.get('/dashboard/stats'),
        api.get('/dashboard/charts/daily-sales?days=14'),
        api.get('/dashboard/charts/category-sales'),
        api.get('/dashboard/charts/top-medicines?limit=5'),
        api.get('/dashboard/charts/demand-prediction')
      ]);

      setStats(statsRes.data);
      setDailySales(dailyRes.data);
      setCategorySales(catRes.data);
      setTopMeds(topRes.data);
      setDemandForecast(forecastRes.data);
    } catch (err) {
      console.error('Error fetching dashboard data', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboardData();
  }, []);

  if (loading && !stats) {
    return (
      <div className="h-96 flex items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <div className="w-8 h-8 border-4 border-teal-600 border-t-transparent rounded-full animate-spin"></div>
          <p className="text-xs font-semibold text-slate-500">Querying SQL Server database...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Welcome & Quick Action Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-bold text-slate-900 tracking-tight">Pharmacy Executive Dashboard</h1>
            <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-teal-50 text-teal-700 border border-teal-200">
              <Sparkles className="w-3 h-3 text-teal-600" />
              Live SQL Server
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Real-time analytics, inventory valuation, FEFO batch tracking, and predictive sales velocity.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={fetchDashboardData}
            className="p-2.5 text-slate-600 hover:text-slate-900 bg-slate-50 hover:bg-slate-100 border border-slate-200 rounded-xl transition text-xs font-medium flex items-center gap-1.5"
            title="Refresh database metrics"
          >
            <RefreshCw className="w-4 h-4" />
            <span>Refresh</span>
          </button>
          <Link
            to="/pos"
            className="px-4 py-2.5 bg-gradient-to-r from-teal-600 to-emerald-600 hover:from-teal-700 hover:to-emerald-700 text-white font-bold rounded-xl text-xs shadow-md shadow-teal-600/20 transition flex items-center gap-1.5"
          >
            <ShoppingCart className="w-4 h-4" />
            <span>New Sale (POS)</span>
          </Link>
        </div>
      </div>

      {/* KPI Cards Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Total Medicines */}
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm hover:shadow-md transition">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-500">Medicines in Catalog</span>
            <div className="w-9 h-9 rounded-xl bg-teal-50 text-teal-700 flex items-center justify-center">
              <Pill className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3">
            <div className="text-2xl font-bold text-slate-900">{stats?.total_medicines || 0}</div>
            <div className="text-[11px] text-slate-500 mt-1 flex items-center gap-1 font-medium">
              <span className="font-semibold text-teal-600">{stats?.total_stock_units?.toLocaleString()}</span> total units available
            </div>
          </div>
        </div>

        {/* Today's Sales */}
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm hover:shadow-md transition">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-500">Today's Revenue</span>
            <div className="w-9 h-9 rounded-xl bg-emerald-50 text-emerald-700 flex items-center justify-center">
              <DollarSign className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3">
            <div className="text-2xl font-bold text-slate-900">
              Rs.{parseFloat(stats?.today_sales_revenue || 0).toLocaleString()}
            </div>
            <div className="text-[11px] text-slate-500 mt-1 flex items-center gap-1 font-medium">
              <span className="font-semibold text-emerald-600">{stats?.today_sales_invoices || 0}</span> invoices settled today
            </div>
          </div>
        </div>

        {/* Total Purchases */}
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm hover:shadow-md transition">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-500">Total Procurement</span>
            <div className="w-9 h-9 rounded-xl bg-sky-50 text-sky-700 flex items-center justify-center">
              <TrendingUp className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3">
            <div className="text-2xl font-bold text-slate-900">
              Rs.{parseFloat(stats?.total_purchases_amount || 0).toLocaleString()}
            </div>
            <div className="text-[11px] text-slate-500 mt-1 flex items-center gap-1 font-medium">
              <span className="font-semibold text-sky-600">{stats?.total_suppliers || 0}</span> verified distributors
            </div>
          </div>
        </div>

        {/* Inventory Risk & Alerts */}
        <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm hover:shadow-md transition">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-500">Inventory Alerts</span>
            <div className="w-9 h-9 rounded-xl bg-amber-50 text-amber-700 flex items-center justify-center">
              <AlertTriangle className="w-5 h-5" />
            </div>
          </div>
          <div className="mt-3 flex items-center gap-4">
            <div>
              <div className="text-xl font-bold text-amber-600">{stats?.low_stock_medicines_count || 0}</div>
              <div className="text-[10px] text-slate-500 font-medium">Low Stock</div>
            </div>
            <div className="border-l border-slate-200 pl-4">
              <div className="text-xl font-bold text-rose-600">{stats?.near_expiry_batches_count || 0}</div>
              <div className="text-[10px] text-slate-500 font-medium">Near Expiry</div>
            </div>
          </div>
        </div>
      </div>

      {/* Main Charts Section */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Sales Trend (Area Chart) */}
        <div className="lg:col-span-2 bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-bold text-slate-900">Sales & Revenue Trend</h2>
              <p className="text-xs text-slate-500">Historical invoice revenue performance</p>
            </div>
            <span className="text-[11px] font-semibold text-slate-400 bg-slate-100 px-2.5 py-1 rounded-lg">
              Past 14 Days
            </span>
          </div>

          <div className="h-64">
            {dailySales.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={dailySales}>
                  <defs>
                    <linearGradient id="colorRev" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#0d9488" stopOpacity={0.4}/>
                      <stop offset="95%" stopColor="#0d9488" stopOpacity={0.0}/>
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} stroke="#94a3b8" />
                  <YAxis tick={{ fontSize: 11 }} stroke="#94a3b8" />
                  <Tooltip 
                    formatter={(val) => [`Rs. ${Number(val).toFixed(2)}`, 'Revenue']}
                    contentStyle={{ backgroundColor: '#1e293b', borderRadius: '12px', color: '#fff', fontSize: '12px' }}
                  />
                  <Area type="monotone" dataKey="revenue" stroke="#0d9488" strokeWidth={2.5} fillOpacity={1} fill="url(#colorRev)" />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-xs text-slate-400">
                No recent completed sales recorded in the window.
              </div>
            )}
          </div>
        </div>

        {/* Category Breakdown (Donut Chart) */}
        <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm flex flex-col">
          <div className="mb-4">
            <h2 className="text-sm font-bold text-slate-900">Sales by Category</h2>
            <p className="text-xs text-slate-500">Drug class revenue contribution</p>
          </div>

          <div className="h-64 flex-1">
            {categorySales.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={categorySales}
                    dataKey="revenue"
                    nameKey="category"
                    cx="50%"
                    cy="50%"
                    innerRadius={55}
                    outerRadius={80}
                    paddingAngle={3}
                  >
                    {categorySales.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip 
                    formatter={(val) => [`Rs. ${Number(val).toFixed(2)}`, 'Revenue']}
                    contentStyle={{ backgroundColor: '#1e293b', borderRadius: '12px', color: '#fff', fontSize: '12px' }}
                  />
                  <Legend wrapperStyle={{ fontSize: '11px' }} />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-xs text-slate-400">
                No categorical sales logged.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Predictive Demand Forecasting & Top Sellers */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Top 5 Medicines Bar Chart */}
        <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-bold text-slate-900">Top-Selling Medicines</h2>
              <p className="text-xs text-slate-500">Highest grossing therapeutic items</p>
            </div>
            <Link to="/reports" className="text-xs font-semibold text-teal-600 hover:text-teal-700">
              View All
            </Link>
          </div>

          <div className="h-64">
            {topMeds.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={topMeds} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                  <XAxis type="number" tick={{ fontSize: 11 }} stroke="#94a3b8" />
                  <YAxis type="category" dataKey="name" tick={{ fontSize: 11 }} stroke="#64748b" width={110} />
                  <Tooltip 
                    formatter={(val) => [`Rs. ${Number(val).toFixed(2)}`, 'Revenue']}
                    contentStyle={{ backgroundColor: '#1e293b', borderRadius: '12px', color: '#fff', fontSize: '12px' }}
                  />
                  <Bar dataKey="revenue" fill="#0d9488" radius={[0, 8, 8, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-xs text-slate-400">
                No sales records available.
              </div>
            )}
          </div>
        </div>

        {/* Predictive Demand Forecasting Table */}
        <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm flex flex-col">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-bold text-slate-900 flex items-center gap-1.5">
                <Sparkles className="w-4 h-4 text-teal-600" />
                Smart Restocking & Demand Forecasting
              </h2>
              <p className="text-xs text-slate-500">Run-rate velocity based on historical dispense data</p>
            </div>
          </div>

          <div className="overflow-x-auto flex-1">
            <table className="w-full text-xs text-left">
              <thead>
                <tr className="border-b border-slate-100 text-slate-400 font-semibold uppercase text-[10px]">
                  <th className="py-2">Medicine</th>
                  <th className="py-2 text-center">Current Stock</th>
                  <th className="py-2 text-center">Daily Rate</th>
                  <th className="py-2 text-center">Next 30d Need</th>
                  <th className="py-2 text-right">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {demandForecast.slice(0, 5).map((item) => (
                  <tr key={item.medicine_id} className="hover:bg-slate-50 transition">
                    <td className="py-2.5 font-medium text-slate-800">
                      <div>{item.name}</div>
                      <div className="text-[10px] text-slate-400">Min: {item.reorder_level} units</div>
                    </td>
                    <td className="py-2.5 text-center font-bold text-slate-700">{item.current_stock}</td>
                    <td className="py-2.5 text-center font-mono text-slate-600">{item.daily_sales_rate}/d</td>
                    <td className="py-2.5 text-center font-semibold text-teal-700">~{item.forecasted_next_month_demand}</td>
                    <td className="py-2.5 text-right">
                      <span className={`inline-block px-2 py-0.5 rounded-full text-[10px] font-semibold ${
                        item.stock_health.includes('Critical') 
                          ? 'bg-rose-100 text-rose-700' 
                          : item.stock_health.includes('Reorder')
                          ? 'bg-amber-100 text-amber-700'
                          : 'bg-emerald-100 text-emerald-700'
                      }`}>
                        {item.stock_health}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
