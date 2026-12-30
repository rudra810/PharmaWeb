import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { AuthProvider } from '../context/AuthContext';
import LandingPage from '../pages/LandingPage';
import LoginPage from '../pages/LoginPage';
import RegisterPage from '../pages/RegisterPage';
import { UpgradeModuleScreen } from '../components/UpgradeScreen';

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

  it('renders upgrade screen for locked ERP module', () => {
    wrap(<UpgradeModuleScreen feature="pos_billing" />);
    expect(screen.getByText('GST Billing / POS')).toBeInTheDocument();
    expect(screen.getByText('Upgrade to Unlock')).toBeInTheDocument();
    expect(screen.getByText('₹499')).toBeInTheDocument();
  });
});
