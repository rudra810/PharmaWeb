import React, { Suspense, lazy } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { Toaster } from 'sonner';
import { AuthProvider, useAuth } from './context/AuthContext';
import { LoadingState } from './components/ui';
import { UpgradeModuleScreen } from './components/UpgradeScreen';
import seoData from './data/seo-data.json';

// Public SEO pages (eager for instant LCP on first load)
import LandingPage from './pages/LandingPage';
import SolutionLandingPage from './pages/SolutionLandingPage';
import BlogIndexPage from './pages/BlogIndexPage';
import BlogPostPage from './pages/BlogPostPage';
import { PrivacyPolicyPage, TermsPage } from './pages/LegalPages';

// Auth, public pharmacy & private dashboard/admin (code-split for faster public CWV)
const LoginPage = lazy(() => import('./pages/LoginPage'));
const RegisterPage = lazy(() => import('./pages/RegisterPage'));
const PublicPharmacyPage = lazy(() => import('./pages/PublicPharmacyPage'));
const AdminPortalPage = lazy(() => import('./pages/AdminPortalPage'));
const DashboardLayout = lazy(() => import('./layouts/DashboardLayout'));

const OverviewPage = lazy(() => import('./pages/dashboard/OverviewPage'));
const MyPharmacyPage = lazy(() => import('./pages/dashboard/MyPharmacyPage'));
const StockManagementPage = lazy(() => import('./pages/dashboard/StockManagementPage'));
const SupportPage = lazy(() => import('./pages/dashboard/SupportPage'));
const WebsiteManagementPage = lazy(() => import('./pages/dashboard/WebsiteManagementPage'));
const InventoryPage = lazy(() => import('./pages/dashboard/InventoryPage'));
const MedicineCataloguePage = lazy(() => import('./pages/dashboard/MedicineCataloguePage'));
const BatchManagementPage = lazy(() => import('./pages/dashboard/BatchManagementPage'));
const PosBillingPage = lazy(() => import('./pages/dashboard/PosBillingPage'));
const SalesPage = lazy(() => import('./pages/dashboard/SalesPage'));
const PurchasesPage = lazy(() => import('./pages/dashboard/PurchasesPage'));
const SuppliersPage = lazy(() =>
  import('./pages/dashboard/SuppliersCustomersPages').then((m) => ({ default: m.SuppliersPage }))
);
const CustomersPage = lazy(() =>
  import('./pages/dashboard/SuppliersCustomersPages').then((m) => ({ default: m.CustomersPage }))
);
const ReportsPage = lazy(() => import('./pages/dashboard/ReportsPage'));
const StaffManagementPage = lazy(() => import('./pages/dashboard/StaffManagementPage'));
const SubscriptionPage = lazy(() => import('./pages/dashboard/SubscriptionPage'));
const PaymentSuccessPage = lazy(() =>
  import('./pages/dashboard/PaymentResultPages').then((m) => ({ default: m.PaymentSuccessPage }))
);
const PaymentFailedPage = lazy(() =>
  import('./pages/dashboard/PaymentResultPages').then((m) => ({ default: m.PaymentFailedPage }))
);
const SettingsPage = lazy(() => import('./pages/dashboard/SettingsPage'));

function RequireAuth({ children, adminOnly = false }: { children: React.ReactNode; adminOnly?: boolean }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <LoadingState message="Checking session..." />
      </div>
    );
  }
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

function PageFallback() {
  return (
    <div className="min-h-[60vh] flex items-center justify-center">
      <LoadingState message="Loading..." />
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Toaster position="top-right" richColors closeButton />
        <Suspense fallback={<PageFallback />}>
          <Routes>
            {/* Public Home & SEO Solution Pages */}
            <Route path="/" element={<LandingPage />} />
            {seoData.solutions.map((s) => (
              <Route
                key={s.slug}
                path={`/${s.slug}`}
                element={<SolutionLandingPage slug={s.slug} />}
              />
            ))}

            {/* Blog / Guides */}
            <Route path="/blog" element={<BlogIndexPage />} />
            <Route path="/blog/:slug" element={<BlogPostPage />} />

            {/* Legal & Public Pharmacy Pages */}
            <Route path="/privacy" element={<PrivacyPolicyPage />} />
            <Route path="/terms" element={<TermsPage />} />
            <Route path="/p/:slug" element={<PublicPharmacyPage />} />

            {/* Auth (noindex) */}
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />

            {/* Obsolete / Alias URL Redirects */}
            <Route path="/pricing" element={<Navigate to="/pharmacy-software-pricing-india" replace />} />
            <Route path="/features" element={<Navigate to="/pharmacy-management-software" replace />} />
            <Route path="/home" element={<Navigate to="/" replace />} />
            <Route path="/signup" element={<Navigate to="/register" replace />} />
            <Route path="/signin" element={<Navigate to="/login" replace />} />
            <Route path="/guides" element={<Navigate to="/blog" replace />} />

            {/* Pharmacy Owner / Staff Dashboard (noindex) */}
            <Route
              path="/dashboard"
              element={
                <RequireAuth>
                  <DashboardLayout />
                </RequireAuth>
              }
            >
              <Route index element={<RequireEntitlement feature="dashboard"><OverviewPage /></RequireEntitlement>} />
              <Route path="pharmacy" element={<RequireEntitlement feature="pharmacy_details"><MyPharmacyPage /></RequireEntitlement>} />
              <Route path="stock" element={<RequireEntitlement feature="stock_management"><StockManagementPage /></RequireEntitlement>} />
              <Route path="subscription" element={<SubscriptionPage />} />
              <Route path="billing/success" element={<PaymentSuccessPage />} />
              <Route path="billing/failed" element={<PaymentFailedPage />} />
              <Route path="support" element={<SupportPage />} />
              <Route path="settings" element={<SettingsPage />} />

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

            {/* Platform Super Admin Portal (noindex) */}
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
        </Suspense>
      </BrowserRouter>
    </AuthProvider>
  );
}
