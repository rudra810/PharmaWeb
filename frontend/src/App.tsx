import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { Toaster } from 'sonner';
import { AuthProvider, useAuth } from './context/AuthContext';
import { LoadingState } from './components/ui';

import LandingPage from './pages/LandingPage';
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import { PrivacyPolicyPage, TermsPage } from './pages/LegalPages';
import PublicPharmacyPage from './pages/PublicPharmacyPage';
import AdminPortalPage from './pages/AdminPortalPage';
import DashboardLayout from './layouts/DashboardLayout';

import OverviewPage from './pages/dashboard/OverviewPage';
import MyPharmacyPage from './pages/dashboard/MyPharmacyPage';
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

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Toaster position="top-right" richColors closeButton />
        <Routes>
          {/* Public routes */}
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/privacy" element={<PrivacyPolicyPage />} />
          <Route path="/terms" element={<TermsPage />} />
          <Route path="/p/:slug" element={<PublicPharmacyPage />} />

          {/* Pharmacy Owner / Staff Dashboard (All 15 sections) */}
          <Route
            path="/dashboard"
            element={
              <RequireAuth>
                <DashboardLayout />
              </RequireAuth>
            }
          >
            <Route index element={<OverviewPage />} />
            <Route path="pharmacy" element={<MyPharmacyPage />} />
            <Route path="website" element={<WebsiteManagementPage />} />
            <Route path="inventory" element={<InventoryPage />} />
            <Route path="catalogue" element={<MedicineCataloguePage />} />
            <Route path="batches" element={<BatchManagementPage />} />
            <Route path="pos" element={<PosBillingPage />} />
            <Route path="sales" element={<SalesPage />} />
            <Route path="purchases" element={<PurchasesPage />} />
            <Route path="suppliers" element={<SuppliersPage />} />
            <Route path="customers" element={<CustomersPage />} />
            <Route path="reports" element={<ReportsPage />} />
            <Route path="staff" element={<StaffManagementPage />} />
            <Route path="subscription" element={<SubscriptionPage />} />
            <Route path="settings" element={<SettingsPage />} />
          </Route>

          {/* Platform Super Admin Portal */}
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
