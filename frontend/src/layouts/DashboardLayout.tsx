import React, { useState } from 'react';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  BarChart3,
  Boxes,
  Building2,
  CreditCard,
  ExternalLink,
  Globe,
  Layers,
  LayoutDashboard,
  LogOut,
  Menu,
  Pill,
  ReceiptIndianRupee,
  Settings,
  ShoppingBag,
  ShoppingCart,
  Truck,
  UserCheck,
  Users,
  X,
} from 'lucide-react';
import { BrandLogo } from '../components/BrandLogo';
import { useAuth } from '../context/AuthContext';
import { roleLabel } from '../lib/format';

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Overview', icon: LayoutDashboard, end: true },
  { to: '/dashboard/pharmacy', label: 'My Pharmacy', icon: Building2 },
  { to: '/dashboard/website', label: 'Website Management', icon: Globe },
  { to: '/dashboard/inventory', label: 'Inventory', icon: Boxes },
  { to: '/dashboard/catalogue', label: 'Medicine Catalogue', icon: Pill },
  { to: '/dashboard/batches', label: 'Batch Management', icon: Layers },
  { to: '/dashboard/pos', label: 'Billing / POS', icon: ReceiptIndianRupee },
  { to: '/dashboard/sales', label: 'Sales', icon: ShoppingBag },
  { to: '/dashboard/purchases', label: 'Purchases', icon: ShoppingCart },
  { to: '/dashboard/suppliers', label: 'Suppliers', icon: Truck },
  { to: '/dashboard/customers', label: 'Customers', icon: UserCheck },
  { to: '/dashboard/reports', label: 'Reports', icon: BarChart3 },
  { to: '/dashboard/staff', label: 'Staff Management', icon: Users },
  { to: '/dashboard/subscription', label: 'Subscription', icon: CreditCard },
  { to: '/dashboard/settings', label: 'Settings', icon: Settings },
];

export default function DashboardLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [drawerOpen, setDrawerOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const sidebarContent = (
    <div className="flex flex-col h-full bg-white border-r border-slate-200">
      <div className="h-16 px-5 flex items-center justify-between border-b border-slate-100 shrink-0">
        <Link to="/dashboard" className="flex items-center">
          <BrandLogo className="h-8 w-auto" />
        </Link>
        <button className="lg:hidden p-1.5 rounded-lg text-slate-500" onClick={() => setDrawerOpen(false)}>
          <X className="h-5 w-5" />
        </button>
      </div>

      {user?.branch && (
        <div className="mx-3 mt-3 p-3 rounded-xl bg-brand-50/80 border border-brand-100">
          <p className="text-[10px] font-bold uppercase tracking-wider text-brand-700">Active Premises</p>
          <p className="text-sm font-semibold text-brand-950 truncate">{user.branch.name}</p>
          <Link
            to={`/p/${user.branch.slug}`}
            target="_blank"
            className="inline-flex items-center gap-1 text-[11px] font-medium text-brand-700 hover:underline mt-1"
          >
            View Public Site <ExternalLink className="h-3 w-3" />
          </Link>
        </div>
      )}

      <nav className="flex-1 overflow-y-auto px-3 py-3 space-y-0.5">
        {NAV_ITEMS.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.end}
            onClick={() => setDrawerOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2 rounded-xl text-[13.5px] font-medium transition-colors ${
                isActive
                  ? 'bg-brand-600 text-white shadow-sm'
                  : 'text-slate-600 hover:bg-slate-100 hover:text-brand-900'
              }`
            }
          >
            <item.icon className="h-4 w-4 shrink-0" />
            <span className="truncate">{item.label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="p-3 border-t border-slate-100 shrink-0">
        <div className="flex items-center justify-between gap-2 px-2 py-2 rounded-xl bg-slate-50">
          <div className="min-w-0">
            <p className="text-xs font-semibold text-slate-900 truncate">{user?.full_name}</p>
            <p className="text-[11px] text-slate-500 truncate">{roleLabel(user?.role_name || '')}</p>
          </div>
          <button
            onClick={handleLogout}
            title="Sign out"
            className="p-1.5 rounded-lg text-slate-500 hover:bg-rose-50 hover:text-rose-600 transition-colors"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-slate-50 flex">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 sticky top-0 h-screen no-print">
        {sidebarContent}
      </aside>

      {/* Mobile Drawer */}
      {drawerOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex no-print">
          <div className="fixed inset-0 bg-slate-900/50" onClick={() => setDrawerOpen(false)} />
          <aside className="relative w-72 max-w-[85vw] h-full z-10">{sidebarContent}</aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 min-w-0 flex flex-col">
        <header className="lg:hidden h-14 bg-white border-b border-slate-200 px-4 flex items-center justify-between sticky top-0 z-30 no-print">
          <button onClick={() => setDrawerOpen(true)} className="p-1.5 rounded-lg text-slate-600 hover:bg-slate-100">
            <Menu className="h-5 w-5" />
          </button>
          <BrandLogo className="h-7 w-auto" />
          <Link to="/dashboard/pos" className="text-xs font-semibold text-brand-700 bg-brand-50 px-2.5 py-1 rounded-lg">
            POS
          </Link>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-[1440px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
