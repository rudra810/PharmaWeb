import { useState } from 'react';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  BarChart3,
  Boxes,
  ClipboardCheck,
  CreditCard,
  Globe,
  Home,
  Layers,
  LifeBuoy,
  Lock,
  LogOut,
  Menu,
  Package,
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
import { SeoHead } from '../components/SeoHead';
import { useAuth } from '../context/AuthContext';
import { roleLabel } from '../lib/format';

const BASIC_NAV = [
  { to: '/dashboard', label: 'Dashboard', icon: Home, end: true, feature: 'dashboard' },
  { to: '/dashboard/pharmacy', label: 'Pharmacy Details', icon: ClipboardCheck, feature: 'pharmacy_details' },
  { to: '/dashboard/stock', label: 'Stock Management', icon: Package, feature: 'stock_management' },
  { to: '/dashboard/subscription', label: 'Subscription & Payments', icon: CreditCard, feature: 'subscription_payments' },
  { to: '/dashboard/support', label: 'Support', icon: LifeBuoy, feature: 'support' },
];

const ADVANCED_NAV = [
  { to: '/dashboard/pos', label: 'Billing / POS', icon: ReceiptIndianRupee, feature: 'pos_billing' },
  { to: '/dashboard/sales', label: 'Sales', icon: ShoppingBag, feature: 'sales' },
  { to: '/dashboard/inventory', label: 'Inventory ERP', icon: Boxes, feature: 'inventory_erp' },
  { to: '/dashboard/catalogue', label: 'Medicine Catalogue', icon: Pill, feature: 'inventory_erp' },
  { to: '/dashboard/batches', label: 'Batch Management', icon: Layers, feature: 'inventory_erp' },
  { to: '/dashboard/purchases', label: 'Purchases', icon: ShoppingCart, feature: 'purchases' },
  { to: '/dashboard/suppliers', label: 'Suppliers', icon: Truck, feature: 'suppliers' },
  { to: '/dashboard/customers', label: 'Customers', icon: UserCheck, feature: 'customers' },
  { to: '/dashboard/reports', label: 'Reports', icon: BarChart3, feature: 'reports' },
  { to: '/dashboard/staff', label: 'Staff Management', icon: Users, feature: 'staff_management' },
  { to: '/dashboard/website', label: 'Website Management', icon: Globe, feature: 'website_management' },
];

export default function DashboardLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [drawerOpen, setDrawerOpen] = useState(false);

  const isPro = user?.entitlements?.tier === 'pro';
  const hasVerifiedPayment = !!user?.entitlements?.has_verified_payment;
  const isOneTimePaid = hasVerifiedPayment && !isPro;
  const isDemo = !!user?.company?.is_demo;
  const features = user?.entitlements?.features || {};

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const sidebarContent = (
    <div className="flex flex-col h-full bg-white border-r border-slate-200">
      <div className="h-14 px-5 flex items-center justify-between border-b border-slate-100 shrink-0">
        <Link to="/dashboard" className="flex items-center">
          <BrandLogo className="h-8 w-auto" />
        </Link>
        <button className="lg:hidden p-1.5 rounded-lg text-slate-500" onClick={() => setDrawerOpen(false)}>
          <X className="h-5 w-5" />
        </button>
      </div>

      {user?.branch && (
        <div className="mx-3 mt-3 px-3 py-2.5 rounded-xl bg-slate-50 border border-slate-200/80 space-y-1.5">
          <p className="text-xs font-semibold text-slate-900 truncate">{user.branch.name}</p>
          <div className="flex flex-wrap items-center gap-1.5">
            {!hasVerifiedPayment ? (
              <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-semibold bg-amber-50 text-amber-800 border border-amber-200">
                Payment Required
              </span>
            ) : isPro ? (
              <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
                Active Subscription
              </span>
            ) : (
              <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-semibold bg-teal-50 text-teal-800 border border-teal-200">
                One-Time Package
              </span>
            )}
            {isDemo && (
              <span className="inline-flex items-center px-1.5 py-0.5 rounded text-[9px] font-bold uppercase tracking-wider bg-slate-200 text-slate-700">
                Demo
              </span>
            )}
          </div>
        </div>
      )}

      <nav className="flex-1 overflow-y-auto px-3 py-3 space-y-5">
        <div className="space-y-0.5">
          {BASIC_NAV.map((item) => {
            const unlocked = !item.feature || !!features[item.feature];
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={() => setDrawerOpen(false)}
                className={({ isActive }) =>
                  `flex items-center justify-between gap-2 px-3 py-2 rounded-lg text-[13.5px] font-medium transition-colors ${
                    isActive
                      ? 'bg-brand-50 text-brand-800 border border-brand-200/80'
                      : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900 border border-transparent'
                  }`
                }
              >
                <span className="flex items-center gap-2.5 min-w-0">
                  <item.icon className="h-4 w-4 shrink-0" />
                  <span className="truncate">
                    {item.to === '/dashboard/subscription' && isOneTimePaid
                      ? 'Package & Payment'
                      : item.label}
                  </span>
                </span>
                {!unlocked && <Lock className="h-3.5 w-3.5 text-amber-600 shrink-0" />}
              </NavLink>
            );
          })}
        </div>

        {isPro ? (
          <div className="space-y-0.5">
            <p className="px-3 pb-1 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
              Advanced ERP Modules
            </p>
            {ADVANCED_NAV.map((item) => {
              const unlocked = !!features[item.feature];
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  onClick={() => setDrawerOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center justify-between gap-2 px-3 py-1.5 rounded-lg text-[13px] font-medium transition-colors ${
                      isActive
                        ? 'bg-brand-50 text-brand-800 border border-brand-200/80'
                        : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900 border border-transparent'
                    }`
                  }
                >
                  <span className="flex items-center gap-2.5 min-w-0">
                    <item.icon className="h-4 w-4 shrink-0" />
                    <span className="truncate">{item.label}</span>
                  </span>
                  {!unlocked && <Lock className="h-3 w-3 text-slate-400 shrink-0" />}
                </NavLink>
              );
            })}
            <NavLink
              to="/dashboard/settings"
              onClick={() => setDrawerOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-2.5 px-3 py-1.5 rounded-lg text-[13px] font-medium transition-colors ${
                  isActive
                    ? 'bg-brand-50 text-brand-800 border border-brand-200/80'
                    : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900 border border-transparent'
                }`
              }
            >
              <Settings className="h-4 w-4 shrink-0" />
              <span className="truncate">Settings</span>
            </NavLink>
          </div>
        ) : isOneTimePaid && isDemo ? (
          <div className="mx-0.5 p-3 rounded-xl border border-teal-200/80 bg-teal-50/40 space-y-1">
            <p className="text-[11px] font-semibold text-teal-900">One-Time Package Active</p>
            <p className="text-[11px] text-slate-600 leading-snug">
              No monthly billing or expiry. Full compliance &amp; stock tools enabled.
            </p>
          </div>
        ) : (
          <div className="mx-0.5 p-3 rounded-xl border border-brand-200/80 bg-brand-50/40 space-y-2">
            <p className="text-[11px] font-semibold text-brand-900">Need Billing &amp; ERP?</p>
            <p className="text-[11px] text-slate-600 leading-snug">
              Unlock GST billing, purchases, reports &amp; staff accounts with the subscription plan.
            </p>
            <Link
              to="/dashboard/subscription"
              onClick={() => setDrawerOpen(false)}
              className="inline-flex items-center text-[11px] font-semibold text-brand-700 hover:underline"
            >
              View Upgrade Options →
            </Link>
          </div>
        )}
      </nav>

      <div className="p-3 border-t border-slate-100 shrink-0 space-y-1">
        {!isPro && (
          <Link
            to="/dashboard/settings"
            onClick={() => setDrawerOpen(false)}
            className="flex items-center gap-2 px-2.5 py-1.5 rounded-lg text-xs text-slate-500 hover:bg-slate-50 hover:text-slate-800"
          >
            <Settings className="h-3.5 w-3.5" /> Account Settings
          </Link>
        )}
        <div className="flex items-center justify-between gap-2 px-2.5 py-2 rounded-lg bg-slate-50">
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
    <div className="min-h-screen bg-white flex">
      <SeoHead title="Dashboard | PharmaWeb" description="Private PharmaWeb pharmacy dashboard." path="/dashboard" noindex />
      <aside className="hidden lg:block w-60 shrink-0 sticky top-0 h-screen no-print">
        {sidebarContent}
      </aside>

      {drawerOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex no-print">
          <div className="fixed inset-0 bg-slate-900/40" onClick={() => setDrawerOpen(false)} />
          <aside className="relative w-64 max-w-[85vw] h-full z-10">{sidebarContent}</aside>
        </div>
      )}

      <div className="flex-1 min-w-0 flex flex-col bg-slate-50/40">
        <header className="lg:hidden h-14 bg-white border-b border-slate-200 px-4 flex items-center justify-between sticky top-0 z-30 no-print">
          <button onClick={() => setDrawerOpen(true)} className="p-1.5 rounded-lg text-slate-600 hover:bg-slate-100">
            <Menu className="h-5 w-5" />
          </button>
          <BrandLogo className="h-7 w-auto" />
          <Link
            to={isPro ? '/dashboard/pos' : '/dashboard/stock'}
            className="text-xs font-semibold text-brand-700 bg-brand-50 px-2.5 py-1 rounded-lg border border-brand-200"
          >
            {isPro ? 'POS' : 'Stock'}
          </Link>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-6xl w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
