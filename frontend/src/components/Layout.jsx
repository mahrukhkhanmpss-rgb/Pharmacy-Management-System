import React, { useState, useEffect } from 'react';
import { Link, useLocation, useNavigate, Outlet } from 'react-router-dom';
import { 
  LayoutDashboard, 
  ShoppingCart, 
  Pill, 
  Truck, 
  Users, 
  RotateCcw, 
  BarChart3, 
  ClipboardList, 
  LogOut, 
  Bell, 
  PackageCheck,
  AlertTriangle,
  Menu,
  X,
  ShieldCheck,
  ChevronRight
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import api from '../api/axios';

const Layout = () => {
  const { user, logout, hasRole } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [alerts, setAlerts] = useState({ lowStock: 0, nearExpiry: 0 });
  const [showAlertDropdown, setShowAlertDropdown] = useState(false);

  useEffect(() => {
    const fetchAlertCounts = async () => {
      try {
        const stats = await api.get('/dashboard/stats');
        setAlerts({
          lowStock: stats.data.low_stock_medicines_count,
          nearExpiry: stats.data.near_expiry_batches_count
        });
      } catch (err) {
        // silent fail for banner
      }
    };
    fetchAlertCounts();
    const interval = setInterval(fetchAlertCounts, 60000);
    return () => clearInterval(interval);
  }, []);

  const navItems = [
    { name: 'Dashboard', path: '/', icon: LayoutDashboard },
    { name: 'Point of Sale (POS)', path: '/pos', icon: ShoppingCart },
    { name: 'Inventory & Stock', path: '/inventory', icon: Pill },
    { name: 'Purchases', path: '/purchases', icon: PackageCheck },
    { name: 'Suppliers', path: '/suppliers', icon: Truck },
    { name: 'Customers & Loyalty', path: '/customers', icon: Users },
    { name: 'Returns & Refunds', path: '/returns', icon: RotateCcw },
    { name: 'DBMS Reports (15)', path: '/reports', icon: BarChart3 },
    ...(hasRole(['Admin']) ? [{ name: 'Activity Audit Logs', path: '/logs', icon: ClipboardList }] : [])
  ];

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const totalAlerts = alerts.lowStock + alerts.nearExpiry;

  return (
    <div className="min-h-screen bg-slate-100 flex flex-col md:flex-row">
      {/* Sidebar - Desktop */}
      <aside className="hidden md:flex flex-col w-64 bg-slate-900 text-slate-300 border-r border-slate-800 shrink-0">
        {/* Brand Header */}
        <div className="h-16 flex items-center gap-3 px-6 border-b border-slate-800 bg-slate-950/40">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-teal-500 to-emerald-400 flex items-center justify-center text-slate-950 font-black shadow-lg shadow-teal-500/20">
            <Pill className="w-5 h-5 text-slate-950 stroke-[2.5]" />
          </div>
          <div>
            <span className="font-bold text-white text-base tracking-tight leading-none block">PharmaCare</span>
            <span className="text-[10px] uppercase font-semibold tracking-wider text-teal-400 block mt-0.5">DBMS Group 07</span>
          </div>
        </div>

        {/* Navigation Links */}
        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = location.pathname === item.path;
            return (
              <Link
                key={item.path}
                to={item.path}
                className={`flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-xs font-semibold transition-all duration-150 ${
                  isActive
                    ? 'bg-teal-500 text-slate-950 font-bold shadow-md shadow-teal-500/25'
                    : 'text-slate-400 hover:text-white hover:bg-slate-800/60'
                }`}
              >
                <Icon className={`w-4 h-4 ${isActive ? 'text-slate-950 stroke-[2.5]' : 'text-slate-400'}`} />
                <span>{item.name}</span>
                {isActive && <ChevronRight className="w-3.5 h-3.5 ml-auto text-slate-950/70" />}
              </Link>
            );
          })}
        </nav>

        {/* Database Status Tag */}
        <div className="p-4 border-t border-slate-800 bg-slate-950/30 text-[11px] text-slate-400 space-y-1">
          <div className="flex items-center gap-1.5 text-emerald-400 font-semibold">
            <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse"></span>
            MS SQL Server 2025
          </div>
          <div className="text-[10px] text-slate-500">Database: PharmacyDB (SSMS)</div>
        </div>

        {/* User Card & Logout */}
        <div className="p-3 border-t border-slate-800 bg-slate-950/50 flex items-center justify-between">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="w-8 h-8 rounded-full bg-slate-800 border border-slate-700 flex items-center justify-center font-bold text-teal-400 text-xs shrink-0">
              {user?.full_name ? user.full_name[0] : 'U'}
            </div>
            <div className="truncate">
              <div className="text-xs font-semibold text-white truncate">{user?.full_name || 'Staff User'}</div>
              <div className="text-[10px] font-medium text-teal-400/90 uppercase">{user?.role}</div>
            </div>
          </div>
          <button
            onClick={handleLogout}
            title="Log out"
            className="p-1.5 text-slate-400 hover:text-rose-400 hover:bg-slate-800 rounded-lg transition"
          >
            <LogOut className="w-4 h-4" />
          </button>
        </div>
      </aside>

      {/* Mobile Header */}
      <div className="md:hidden bg-slate-900 text-white p-4 flex items-center justify-between border-b border-slate-800">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-teal-500 flex items-center justify-center text-slate-950 font-bold">
            <Pill className="w-4 h-4" />
          </div>
          <span className="font-bold text-sm tracking-tight">PharmaCare Pro</span>
        </div>
        <button
          onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
          className="p-2 text-slate-300 hover:text-white"
        >
          {mobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
        </button>
      </div>

      {/* Mobile Drawer */}
      {mobileMenuOpen && (
        <div className="md:hidden bg-slate-900 border-b border-slate-800 px-4 py-3 space-y-1">
          {navItems.map((item) => (
            <Link
              key={item.path}
              to={item.path}
              onClick={() => setMobileMenuOpen(false)}
              className="flex items-center gap-3 px-3 py-2 text-sm text-slate-300 hover:bg-slate-800 rounded-lg"
            >
              <item.icon className="w-4 h-4 text-teal-400" />
              <span>{item.name}</span>
            </Link>
          ))}
          <button
            onClick={handleLogout}
            className="w-full flex items-center gap-3 px-3 py-2 text-sm text-rose-400 hover:bg-slate-800 rounded-lg mt-2 pt-2 border-t border-slate-800"
          >
            <LogOut className="w-4 h-4" />
            <span>Sign Out</span>
          </button>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0 overflow-y-auto">
        {/* Top Navbar */}
        <header className="h-16 bg-white border-b border-slate-200 px-6 flex items-center justify-between sticky top-0 z-30 shadow-sm no-print">
          <div className="flex items-center gap-2 text-xs font-medium text-slate-500">
            <span>PharmaCare Management</span>
            <span>/</span>
            <span className="font-semibold text-slate-900 capitalize">
              {location.pathname === '/' ? 'Dashboard' : location.pathname.substring(1)}
            </span>
          </div>

          <div className="flex items-center gap-4">
            {/* Alerts Dropdown Trigger */}
            <div className="relative">
              <button
                onClick={() => setShowAlertDropdown(!showAlertDropdown)}
                className="relative p-2 text-slate-500 hover:text-slate-800 hover:bg-slate-100 rounded-xl transition"
                title="Inventory Notifications"
              >
                <Bell className="w-5 h-5" />
                {totalAlerts > 0 && (
                  <span className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-rose-500 ring-2 ring-white animate-ping"></span>
                )}
                {totalAlerts > 0 && (
                  <span className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-rose-500 ring-2 ring-white"></span>
                )}
              </button>

              {/* Alert Popover */}
              {showAlertDropdown && (
                <div className="absolute right-0 mt-2 w-80 bg-white rounded-2xl shadow-xl border border-slate-200 py-3 px-4 z-40 text-xs animate-in fade-in zoom-in-95">
                  <div className="flex items-center justify-between pb-2 border-b border-slate-100 font-bold text-slate-800">
                    <span>Inventory Alerts</span>
                    <span className="bg-rose-100 text-rose-700 px-2 py-0.5 rounded-full text-[10px]">
                      {totalAlerts} Total
                    </span>
                  </div>
                  <div className="py-2 space-y-2">
                    <div 
                      onClick={() => { setShowAlertDropdown(false); navigate('/inventory?filter=low-stock'); }}
                      className="p-2.5 rounded-xl bg-amber-50 border border-amber-200/60 hover:bg-amber-100 cursor-pointer transition flex items-center justify-between"
                    >
                      <div className="flex items-center gap-2 text-amber-800">
                        <AlertTriangle className="w-4 h-4 text-amber-600" />
                        <span className="font-medium">Low Stock Medicines</span>
                      </div>
                      <span className="font-bold text-amber-900">{alerts.lowStock}</span>
                    </div>

                    <div 
                      onClick={() => { setShowAlertDropdown(false); navigate('/inventory?filter=expiry'); }}
                      className="p-2.5 rounded-xl bg-rose-50 border border-rose-200/60 hover:bg-rose-100 cursor-pointer transition flex items-center justify-between"
                    >
                      <div className="flex items-center gap-2 text-rose-800">
                        <AlertTriangle className="w-4 h-4 text-rose-600" />
                        <span className="font-medium">Near-Expiry Batches (≤90d)</span>
                      </div>
                      <span className="font-bold text-rose-900">{alerts.nearExpiry}</span>
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* User Chip */}
            <div className="flex items-center gap-2 pl-3 border-l border-slate-200">
              <div className="text-right hidden sm:block">
                <div className="text-xs font-bold text-slate-800 leading-tight">{user?.full_name}</div>
                <div className="text-[10px] text-teal-600 font-semibold">{user?.role}</div>
              </div>
              <div className="w-8 h-8 rounded-full bg-teal-600 text-white font-bold text-xs flex items-center justify-center shadow-sm">
                {user?.full_name ? user.full_name[0] : 'U'}
              </div>
            </div>
          </div>
        </header>

        {/* Content Outlet */}
        <main className="p-6 md:p-8 flex-1">
          <Outlet />
        </main>
      </div>
    </div>
  );
};

export default Layout;
