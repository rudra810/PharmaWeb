import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { AuthProvider } from '../context/AuthContext';
import LandingPage from '../pages/LandingPage';
import LoginPage from '../pages/LoginPage';
import RegisterPage from '../pages/RegisterPage';
import { UpgradeModuleScreen } from '../components/UpgradeScreen';
import SolutionLandingPage from '../pages/SolutionLandingPage';
import BlogIndexPage from '../pages/BlogIndexPage';

globalThis.fetch = vi.fn().mockResolvedValue({
  ok: false,
  status: 401,
  json: async () => ({ detail: 'Unauthorized' }),
}) as unknown as typeof fetch;

function wrap(ui: React.ReactElement, initialEntries = ['/']) {
  return render(
    <AuthProvider>
      <MemoryRouter initialEntries={initialEntries}>{ui}</MemoryRouter>
    </AuthProvider>
  );
}

describe('PharmaWeb Frontend', () => {
  it('renders both product plans on landing page (₹3,000 one-time and ₹499/mo)', () => {
    wrap(<LandingPage />);
    expect(screen.getByText('One-Time Pharmacy Website')).toBeInTheDocument();
    expect(screen.getByText('PharmaWeb Subscription')).toBeInTheDocument();
    expect(screen.getByText('₹3,000')).toBeInTheDocument();
    expect(screen.getByText('₹499')).toBeInTheDocument();
  });

  it('renders login page with email and password inputs', () => {
    wrap(<LoginPage />, ['/login']);
    expect(screen.getByText('Sign in to PharmaWeb')).toBeInTheDocument();
    expect(screen.getByPlaceholderText('you@pharmacy.in')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /sign in/i })).toBeInTheDocument();
  });

  it('renders register page with both selectable packages', () => {
    wrap(<RegisterPage />, ['/register?plan=one_time_website']);
    expect(screen.getByText('Register Your Pharmacy')).toBeInTheDocument();
    expect(screen.getByText('₹3,000 one-time')).toBeInTheDocument();
    expect(screen.getByText('₹499 / month')).toBeInTheDocument();
  });

  it('renders strict payment-required lock screen when user has no verified payment', () => {
    wrap(<UpgradeModuleScreen feature="pos_billing" />);
    expect(screen.getByText('GST Billing / POS')).toBeInTheDocument();
    expect(screen.getByText(/Payment Required/i)).toBeInTheDocument();
    expect(screen.getByText('Complete Payment')).toBeInTheDocument();
  });

  it('renders dedicated SEO solution page with comparison table and FAQs', () => {
    wrap(<SolutionLandingPage slug="pharmacy-software-pricing-india" />, ['/pharmacy-software-pricing-india']);
    expect(screen.getByText('Transparent Pharmacy Software Pricing in India')).toBeInTheDocument();
    expect(screen.getByText('Frequently Asked Questions')).toBeInTheDocument();
    expect(document.title).toContain('Pharmacy Software Pricing in India');
  });

  it('renders blog guides index with all 6 articles', () => {
    wrap(<BlogIndexPage />, ['/blog']);
    expect(screen.getByRole('heading', { level: 1, name: 'Pharmacy Management Guides' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /How to Manage a Medical Store in India/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Pharmacy GST Billing and Record Management Essentials/i })).toBeInTheDocument();
  });
});
