import { Link } from 'react-router-dom';
import { MessageCircle } from 'lucide-react';
import { BrandLogo } from './BrandLogo';
import { Button } from './ui';
import { getWhatsAppUrl } from './SeoHead';
import { useAuth } from '../context/AuthContext';

export function MarketingHeader() {
  const { user } = useAuth();
  const dashboardHref = user?.role_name === 'super_admin' ? '/admin' : '/dashboard';

  return (
    <header className="sticky top-0 z-40 glass-panel border-b border-slate-200/80">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
        <Link to="/" className="flex items-center shrink-0" aria-label="PharmaWeb Home">
          <BrandLogo className="h-8 sm:h-9 w-auto" />
        </Link>

        <nav aria-label="Primary" className="hidden lg:flex items-center gap-6 text-sm font-medium text-slate-600">
          <Link to="/pharmacy-management-software" className="hover:text-brand-700 transition-colors">Software</Link>
          <Link to="/pharmacy-billing-software" className="hover:text-brand-700 transition-colors">GST Billing</Link>
          <Link to="/pharmacy-inventory-management-software" className="hover:text-brand-700 transition-colors">Inventory</Link>
          <Link to="/pharmacy-software-pricing-india" className="hover:text-brand-700 transition-colors">Pricing</Link>
          <Link to="/blog" className="hover:text-brand-700 transition-colors">Guides</Link>
        </nav>

        <div className="flex items-center gap-2.5 shrink-0">
          <a
            href={getWhatsAppUrl('Hi PharmaWeb, I would like a quick demo of the pharmacy software.')}
            target="_blank"
            rel="noopener noreferrer"
            className="hidden sm:inline-flex items-center gap-1.5 text-xs font-semibold text-emerald-800 bg-emerald-50 hover:bg-emerald-100 border border-emerald-200 px-3 py-1.5 rounded-lg transition-colors"
          >
            <MessageCircle className="h-3.5 w-3.5" /> WhatsApp
          </a>
          {user ? (
            <Link to={dashboardHref}>
              <Button size="sm">Dashboard</Button>
            </Link>
          ) : (
            <>
              <Link to="/login" className="text-sm font-medium text-slate-700 hover:text-brand-700 px-2">
                Sign In
              </Link>
              <Link to="/register">
                <Button size="sm">Get Started</Button>
              </Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}

export function MarketingFooter() {
  return (
    <footer className="bg-brand-950 text-slate-300 pt-14 pb-10">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-8 pb-10 border-b border-white/10">
          <div className="space-y-3">
            <BrandLogo dark className="h-8 w-auto" />
            <p className="text-xs text-slate-400 leading-relaxed max-w-xs">
              Simple compliance, batch-wise stock management, GST billing, and public websites built for independent Indian medical stores.
            </p>
            <a
              href={getWhatsAppUrl('Hi PharmaWeb, please share details about the ₹3,000 one-time package and ₹499/mo subscription.')}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-2 text-xs font-semibold text-emerald-300 hover:text-white transition-colors"
            >
              <MessageCircle className="h-4 w-4" /> Chat on WhatsApp
            </a>
          </div>

          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-white mb-3">Solutions</h3>
            <ul className="space-y-2 text-xs text-slate-400">
              <li><Link to="/pharmacy-management-software" className="hover:text-white">Pharmacy Management Software</Link></li>
              <li><Link to="/medical-store-management-software" className="hover:text-white">Medical Store Software</Link></li>
              <li><Link to="/medical-shop-software" className="hover:text-white">Medical Shop Software</Link></li>
              <li><Link to="/pharmacy-billing-software" className="hover:text-white">Pharmacy Billing Software</Link></li>
              <li><Link to="/pharmacy-inventory-management-software" className="hover:text-white">Inventory Management Software</Link></li>
              <li><Link to="/drug-licence-management-software" className="hover:text-white">Drug Licence Software</Link></li>
            </ul>
          </div>

          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-white mb-3">Resources</h3>
            <ul className="space-y-2 text-xs text-slate-400">
              <li><Link to="/pharmacy-software-pricing-india" className="hover:text-white">Pricing in India (₹3,000 / ₹499)</Link></li>
              <li><Link to="/blog" className="hover:text-white">Pharmacy Management Guides</Link></li>
              <li><Link to="/blog/how-to-manage-a-medical-store" className="hover:text-white">How to Manage a Medical Store</Link></li>
              <li><Link to="/blog/drug-licence-documentation-india" className="hover:text-white">Drug Licence Documentation</Link></li>
              <li><Link to="/blog/pharmacy-stock-management-guide" className="hover:text-white">Pharmacy Stock Management</Link></li>
            </ul>
          </div>

          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-white mb-3">Account &amp; Legal</h3>
            <ul className="space-y-2 text-xs text-slate-400">
              <li><Link to="/register" className="hover:text-white">Start Free Demo / Register</Link></li>
              <li><Link to="/login" className="hover:text-white">Pharmacy Owner Login</Link></li>
              <li><Link to="/privacy" className="hover:text-white">Privacy Policy</Link></li>
              <li><Link to="/terms" className="hover:text-white">Terms of Service</Link></li>
            </ul>
          </div>
        </div>

        <div className="pt-6 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 text-[11px] text-slate-400">
          <p>
            PharmaWeb is not government-approved and does not guarantee legal or tax compliance. Verify regulatory disclosures and GST formats with qualified professionals.
          </p>
          <p className="shrink-0">© {new Date().getFullYear()} PharmaWeb</p>
        </div>
      </div>
    </footer>
  );
}
