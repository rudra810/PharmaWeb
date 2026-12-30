import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { Toaster } from 'sonner';
import { AuthProvider, useAuth } from './context/AuthContext';
import { LoadingState } from './components/ui';
import { UpgradeModuleScreen } from './components/UpgradeScreen';

import LandingPage from './pages/LandingPage';
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import { PrivacyPolicyPage, TermsPage } from './pages/LegalPages';
import PublicPharmacyPage from './pages/PublicPharmacyPage';
import AdminPortalPage from './pages/AdminPortalPage';
import DashboardLayout from './layouts/DashboardLayout';

import OverviewPage from './pages/dashboard/OverviewPage';
import MyPharmacyPage from './pages/dashboard/MyPharmacyPage';
import StockManagementPage from './pages/dashboard/StockManagementPage';
import SupportPage from './pages/dashboard/SupportPage';
import WebsiteManagementPage from './pages/dashboard/WebsiteManagementPage';
import InventoryPage from './pages/dashboard/InventoryPage';
import MedicineCataloguePage from './pages/dashboard/MedicineCataloguePage';
import BatchManagementPage from './pages/dashboard/BatchManagementPage';
import PosBillingPage from './pages/dashboard/PosBillingPage';
import SalesPage from './pages/dashboard/SalesPage';
import PurchasesPage from './pages/dashboard/PurchasesPage';
import { CustomersPage, SuppliersPage } from './pages/dashboard/SuppliersCustomersPages';
import ReportsPage from './pages/dashboard/ReportsPage';
import StaffManagementPage from './pages/dashboard/StaffManagementPage';
import SubscriptionPage from './pages/dashboard/SubscriptionPage';
import SettingsPage from './pages/dashboard/SettingsPage';

function RequireAuth({ children, adminOnly = false }: { children: React.ReactNode; adminOnly?: boolean }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="min-h-screen flex items-center justify-center"><LoadingState message="Checking session..." /></div>;
  if (!user) return <Navigate to="/login" replace />;
  if (adminOnly && user.role_name !== 'super_admin') return <Navigate to="/dashboard" replace />;
  if (!adminOnly && user.role_name === 'super_admin') return <Navigate to="/admin" replace />;
  return <>{children}</>;
}

function RequireEntitlement({ feature, children }: { feature: string; children: React.ReactNode }) {
  const { user } = useAuth();
  if (user?.role_name === 'super_admin') return <>{children}</>;
  const allowed = !!user?.entitlements?.features?.[feature];
  if (!allowed) return <UpgradeModuleScreen feature={feature} />;
  return <>{children}</>;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Toaster position="top-right" richColors closeButton />
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/privacy" element={<PrivacyPolicyPage />} />
          <Route path="/terms" element={<TermsPage />} />
          <Route path="/p/:slug" element={<PublicPharmacyPage />} />

          <Route
            path="/dashboard"
            element={
              <RequireAuth>
                <DashboardLayout />
              </RequireAuth>
            }
          >
            {/* Core One-Time Basic + Pro Modules */}
            <Route index element={<OverviewPage />} />
            <Route path="pharmacy" element={<MyPharmacyPage />} />
            <Route path="stock" element={<StockManagementPage />} />
            <Route path="subscription" element={<SubscriptionPage />} />
            <Route path="support" element={<SupportPage />} />
            <Route path="settings" element={<SettingsPage />} />

            {/* Subscription-Gated ERP Modules */}
            <Route path="website" element={<RequireEntitlement feature="website_management"><WebsiteManagementPage /></RequireEntitlement>} />
            <Route path="inventory" element={<RequireEntitlement feature="inventory_erp"><InventoryPage /></RequireEntitlement>} />
            <Route path="catalogue" element={<RequireEntitlement feature="inventory_erp"><MedicineCataloguePage /></RequireEntitlement>} />
            <Route path="batches" element={<RequireEntitlement feature="inventory_erp"><BatchManagementPage /></RequireEntitlement>} />
            <Route path="pos" element={<RequireEntitlement feature="pos_billing"><PosBillingPage /></RequireEntitlement>} />
            <Route path="sales" element={<RequireEntitlement feature="sales"><SalesPage /></RequireEntitlement>} />
            <Route path="purchases" element={<RequireEntitlement feature="purchases"><PurchasesPage /></RequireEntitlement>} />
            <Route path="suppliers" element={<RequireEntitlement feature="suppliers"><SuppliersPage /></RequireEntitlement>} />
            <Route path="customers" element={<RequireEntitlement feature="customers"><CustomersPage /></RequireEntitlement>} />
            <Route path="reports" element={<RequireEntitlement feature="reports"><ReportsPage /></RequireEntitlement>} />
            <Route path="staff" element={<RequireEntitlement feature="staff_management"><StaffManagementPage /></RequireEntitlement>} />
          </Route>

          <Route
            path="/admin"
            element={
              <RequireAuth adminOnly>
                <AdminPortalPage />
              </RequireAuth>
            }
          />

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
