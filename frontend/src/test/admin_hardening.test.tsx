import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { AuthProvider } from '../context/AuthContext';
import { PaymentSuccessPage, PaymentFailedPage } from '../pages/dashboard/PaymentResultPages';
import AdminPortalPage from '../pages/AdminPortalPage';

describe('Production hardening UI tests', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it('PaymentSuccessPage re-checks server billing status and stays locked if unpaid', async () => {
    localStorage.setItem('pw_access_token', 'fake-token');
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes('/api/billing/status')) {
        return new Response(
          JSON.stringify({
            entitlements: {
              tier: 'locked',
              product_type: 'one_time_website',
              status: 'pending_payment',
              payment_state: 'UNPAID',
              has_verified_payment: false,
            },
            latest_payment: null,
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } }
        );
      }
      if (url.includes('/auth/me')) {
        return new Response(
          JSON.stringify({
            id: 'u1',
            full_name: 'Owner',
            email: 'owner@example.com',
            phone: '9999999999',
            role_name: 'pharmacy_owner',
            company_id: 'c1',
            branch_id: 'b1',
            is_active: true,
            company: null,
            branch: null,
            subscription: null,
            entitlements: {
              tier: 'locked',
              product_type: 'one_time_website',
              status: 'pending_payment',
              payment_state: 'UNPAID',
              has_verified_payment: false,
              is_expired: false,
              expires_at: null,
              upgrade_price_inr: 499,
              one_time_price_inr: 3000,
              features: {},
            },
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } }
        );
      }
      return new Response('{}', { status: 404 });
    });

    render(
      <AuthProvider>
        <MemoryRouter initialEntries={['/dashboard/billing/success']}>
          <Routes>
            <Route path="/dashboard/billing/success" element={<PaymentSuccessPage />} />
          </Routes>
        </MemoryRouter>
      </AuthProvider>
    );

    await waitFor(() => {
      expect(screen.getByText(/Payment Not Yet Verified/i)).toBeInTheDocument();
    });
  });

  it('PaymentFailedPage displays failure reason from server', async () => {
    localStorage.setItem('pw_access_token', 'fake-token');
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes('/api/billing/status')) {
        return new Response(
          JSON.stringify({
            entitlements: { tier: 'locked', product_type: 'one_time_website', status: 'pending_payment', payment_state: 'PAYMENT_FAILED', has_verified_payment: false },
            latest_payment: {
              id: 'p1',
              product_type: 'one_time_website',
              amount_inr: 3000,
              provider: 'razorpay',
              payment_state: 'PAYMENT_FAILED',
              reference_id: 'order_123',
              failure_reason: 'Signature verification failed',
              created_at: new Date().toISOString(),
            },
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } }
        );
      }
      return new Response(JSON.stringify({ id: 'u1', role_name: 'pharmacy_owner', full_name: 'O', email: 'o@example.com', phone: '', company_id: 'c1', branch_id: 'b1', is_active: true, company: null, branch: null, subscription: null }), { status: 200, headers: { 'Content-Type': 'application/json' } });
    });

    render(
      <AuthProvider>
        <MemoryRouter initialEntries={['/dashboard/billing/failed']}>
          <Routes>
            <Route path="/dashboard/billing/failed" element={<PaymentFailedPage />} />
          </Routes>
        </MemoryRouter>
      </AuthProvider>
    );

    await waitFor(() => {
      expect(screen.getByText(/Payment Incomplete or Failed/i)).toBeInTheDocument();
      expect(screen.getByText(/Signature verification failed/i)).toBeInTheDocument();
    });
  });

  it('AdminPortalPage loads live sections and switches to Settings without secret fields', async () => {
    localStorage.setItem('pw_access_token', 'sa-token');
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      const ok = (body: any) => new Response(JSON.stringify(body), { status: 200, headers: { 'Content-Type': 'application/json' } });
      if (url.includes('/auth/me')) return ok({ id: 'sa', role_name: 'super_admin', full_name: 'SA', email: 'sa@example.com', phone: '', company_id: null, branch_id: null, is_active: true, company: null, branch: null, subscription: null });
      if (url.includes('/admin/overview')) return ok({ period_days: 30, kpis: { total_pharmacies: 3, active_pharmacies: 2, pending_approval_pharmacies: 1, suspended_pharmacies: 0, active_subscriptions: 1, expired_subscriptions: 0, one_time_website_purchases: 1, mrr_inr: 499, total_collection_inr: 3499, pending_payments: 0, failed_payments: 0, refunded_payments: 0, new_registrations: 3, conversion_rate_percent: 66.7, pending_licences: 1, open_tickets: 0 }, trend: [] });
      if (url.includes('/admin/settings')) return ok({ pricing: { value_json: { one_time_website_inr: 3000, monthly_subscription_inr: 499, additional_branch_inr: 299, annual_subscription_inr: null, annual_subscription_active: false } } });
      if (url.includes('/admin/')) return ok([]);
      return ok({});
    });

    render(
      <AuthProvider>
        <MemoryRouter initialEntries={['/admin']}>
          <Routes>
            <Route path="/admin" element={<AdminPortalPage />} />
          </Routes>
        </MemoryRouter>
      </AuthProvider>
    );

    await waitFor(() => {
      expect(screen.getByText(/Platform Super-Admin Portal/i)).toBeInTheDocument();
      expect(screen.getByText('66.7%')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: /Settings/i }));
    await waitFor(() => {
      expect(screen.getByText(/Security policy:/i)).toBeInTheDocument();
      expect(screen.getByText(/Pricing & Plan Limits/i)).toBeInTheDocument();
    });
  });
});
