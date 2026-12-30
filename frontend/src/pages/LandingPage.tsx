import { Link } from 'react-router-dom';
import {
  ArrowRight,
  BarChart3,
  CheckCircle2,
  FileCode2,
  Globe,
  PackageCheck,
  QrCode,
  ReceiptIndianRupee,
  ShieldCheck,
  Smartphone,
  Sparkles,
  Users,
  XCircle,
} from 'lucide-react';
import { BrandLogo } from '../components/BrandLogo';
import { Button } from '../components/ui';
import { useAuth } from '../context/AuthContext';

export default function LandingPage() {
  const { user } = useAuth();
  const dashboardHref = user?.role_name === 'super_admin' ? '/admin' : '/dashboard';

  return (
    <div className="min-h-screen bg-white text-slate-900">
      {/* Top Navbar */}
      <header className="sticky top-0 z-40 glass-panel border-b border-slate-200/80">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <Link to="/" className="flex items-center">
            <BrandLogo className="h-9 w-auto" />
          </Link>
          <nav className="hidden md:flex items-center gap-7 text-sm font-medium text-slate-600">
            <a href="#features" className="hover:text-brand-700 transition-colors">Platform</a>
            <a href="#pricing" className="hover:text-brand-700 transition-colors">Pricing</a>
            <a href="#themes" className="hover:text-brand-700 transition-colors">Website Themes</a>
            <a href="#faq" className="hover:text-brand-700 transition-colors">Responsibility &amp; FAQ</a>
          </nav>
          <div className="flex items-center gap-3">
            {user ? (
              <Link to={dashboardHref}>
                <Button size="sm">Open Dashboard <ArrowRight className="h-4 w-4" /></Button>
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

      {/* Hero Section */}
      <section className="relative overflow-hidden bg-gradient-to-b from-brand-50/70 via-white to-white pt-16 pb-20 lg:pt-24 lg:pb-28">
        <div className="absolute inset-0 bg-[radial-gradient(#059669_1px,transparent_1px)] [background-size:28px_28px] opacity-[0.06] pointer-events-none" />
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative">
          <div className="grid lg:grid-cols-12 gap-12 items-center">
            <div className="lg:col-span-7 space-y-6">
              <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-brand-100/80 border border-brand-200 text-brand-800 text-xs font-semibold">
                <Sparkles className="h-3.5 w-3.5" /> Built for Independent Indian Medical Stores &amp; Chains
              </div>
              <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold tracking-tight text-brand-950 leading-[1.1]">
                Your pharmacy website,{' '}
                <span className="text-brand-600">batch inventory</span> &amp; GST billing in one place.
              </h1>
              <p className="text-lg text-slate-600 max-w-2xl leading-relaxed">
                Launch a clean, QR-ready public disclosure website in minutes — or upgrade to the complete PharmaWeb cloud platform with FEFO expiry management, GST invoices, purchases, and staff accounts.
              </p>
              <div className="flex flex-wrap gap-3 pt-2">
                <Link to="/register?plan=monthly_subscription">
                  <Button size="lg">
                    Start ₹499/mo Subscription <ArrowRight className="h-4 w-4" />
                  </Button>
                </Link>
                <Link to="/register?plan=one_time_website">
                  <Button size="lg" variant="outline">
                    Get ₹3,000 One-Time Website
                  </Button>
                </Link>
              </div>
              <div className="flex flex-wrap items-center gap-6 pt-3 text-xs font-medium text-slate-500">
                <span className="inline-flex items-center gap-1.5"><CheckCircle2 className="h-4 w-4 text-brand-600" /> No credit card required to explore</span>
                <span className="inline-flex items-center gap-1.5"><CheckCircle2 className="h-4 w-4 text-brand-600" /> Strict multi-tenant isolation</span>
                <span className="inline-flex items-center gap-1.5"><CheckCircle2 className="h-4 w-4 text-brand-600" /> Configurable disclosure fields</span>
              </div>
            </div>

            {/* Hero Preview Card */}
            <div className="lg:col-span-5">
              <div className="rounded-3xl bg-brand-950 p-5 shadow-2xl border border-brand-800/70">
                <div className="bg-white rounded-2xl p-5 space-y-4">
                  <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                    <div>
                      <p className="text-xs font-semibold uppercase tracking-wider text-brand-600">Owner Overview</p>
                      <h3 className="text-base font-bold text-brand-950">Sample Pharmacy Dashboard</h3>
                    </div>
                    <span className="px-2.5 py-1 rounded-full text-[11px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
                      Site Published
                    </span>
                  </div>
                  <div className="grid grid-cols-2 gap-3">
                    <div className="rounded-xl bg-brand-50 border border-brand-100 p-3.5">
                      <p className="text-[11px] font-medium text-brand-700">Today&apos;s GST Sales</p>
                      <p className="text-xl font-extrabold text-brand-950 tabular-nums mt-1">₹24,850</p>
                    </div>
                    <div className="rounded-xl bg-slate-50 border border-slate-200 p-3.5">
                      <p className="text-[11px] font-medium text-slate-500">Active Medicine SKUs</p>
                      <p className="text-xl font-extrabold text-slate-900 tabular-nums mt-1">1,240</p>
                    </div>
                    <div className="rounded-xl bg-amber-50 border border-amber-200 p-3.5">
                      <p className="text-[11px] font-medium text-amber-800">Near Expiry (90d)</p>
                      <p className="text-xl font-extrabold text-amber-900 tabular-nums mt-1">14 Batches</p>
                    </div>
                    <div className="rounded-xl bg-emerald-50 border border-emerald-200 p-3.5">
                      <p className="text-[11px] font-medium text-emerald-800">Disclosure Score</p>
                      <p className="text-xl font-extrabold text-emerald-900 tabular-nums mt-1">100%</p>
                    </div>
                  </div>
                  <div className="rounded-xl bg-slate-50 border border-slate-200 p-3.5 flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <div className="h-9 w-9 rounded-lg bg-brand-600 text-white flex items-center justify-center">
                        <QrCode className="h-5 w-5" />
                      </div>
                      <div>
                        <p className="text-xs font-semibold text-slate-900">Counter QR Ready</p>
                        <p className="text-[11px] text-slate-500">pharmacies live at /p/your-store</p>
                      </div>
                    </div>
                    <span className="text-xs font-semibold text-brand-700">SVG &amp; PNG</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Core Features */}
      <section id="features" className="py-20 bg-slate-50 border-y border-slate-200/70">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-14">
            <p className="text-xs font-bold uppercase tracking-widest text-brand-600 mb-2">Platform Capabilities</p>
            <h2 className="text-3xl font-extrabold text-brand-950 tracking-tight">Everything a modern medical store needs</h2>
            <p className="text-slate-600 mt-3">Purpose-built workflows for Indian retail pharmacies — no bloated ERP clutter.</p>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6">
            {[
              { icon: Globe, title: 'Public Pharmacy Website', desc: 'Share drug licence details, pharmacist registration, contact details, hours, and medicine availability at /p/your-pharmacy.' },
              { icon: PackageCheck, title: 'Batch-wise FEFO Inventory', desc: 'Track batch numbers, expiry dates, MRP, purchase cost, minimum thresholds, and block expired batches from ever being sold.' },
              { icon: ReceiptIndianRupee, title: 'GST Billing & Fast POS', desc: 'CGST/SGST and IGST support, inclusive or exclusive pricing, barcode search, PDF invoices, thermal receipts, returns, and WhatsApp share.' },
              { icon: QrCode, title: 'Printable Counter QR Codes', desc: 'Download crisp SVG and PNG QR codes linking straight to your pharmacy’s public disclosure page.' },
              { icon: BarChart3, title: 'Sales, Purchase & GST Reports', desc: 'Daily revenue trends, payment method splits, taxable values, stock valuation, and CSV/Excel import-export.' },
              { icon: ShieldCheck, title: 'Configurable Disclosures', desc: 'Structured compliance checklist with private document storage and full edit history. No unverified regulatory claims.' },
            ].map((f) => (
              <div key={f.title} className="bg-white rounded-2xl border border-slate-200/80 p-6 shadow-soft hover:shadow-card transition-shadow">
                <div className="h-11 w-11 rounded-xl bg-brand-50 text-brand-600 flex items-center justify-center mb-4">
                  <f.icon className="h-5 w-5" />
                </div>
                <h3 className="text-base font-bold text-brand-950 mb-2">{f.title}</h3>
                <p className="text-sm text-slate-600 leading-relaxed">{f.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Two Clear Products Pricing */}
      <section id="pricing" className="py-20 bg-white">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-14">
            <p className="text-xs font-bold uppercase tracking-widest text-brand-600 mb-2">Simple Transparent Pricing</p>
            <h2 className="text-3xl font-extrabold text-brand-950 tracking-tight">Choose the right product for your store</h2>
            <p className="text-slate-600 mt-3">Two distinct packages designed for different stages of your pharmacy.</p>
          </div>

          <div className="grid md:grid-cols-2 gap-8 items-stretch">
            {/* Product A */}
            <div className="rounded-3xl border border-slate-200 bg-slate-50/60 p-8 flex flex-col">
              <div className="inline-flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-600 mb-3">
                <FileCode2 className="h-4 w-4 text-brand-600" /> Product A • Self-Hosted Source Package
              </div>
              <h3 className="text-2xl font-bold text-brand-950">One-Time Pharmacy Website</h3>
              <div className="mt-4 flex items-baseline gap-2">
                <span className="text-4xl font-extrabold text-brand-950 tabular-nums">₹3,000</span>
                <span className="text-sm text-slate-500">one-time payment</span>
              </div>
              <p className="text-sm text-slate-600 mt-3">
                Ideal for stores that only need an editable public website source package they host and maintain themselves.
              </p>
              <ul className="mt-6 space-y-3 text-sm text-slate-700 flex-1">
                {[
                  'Complete static website source code ZIP export',
                  'Configurable licence, pharmacist & premises disclosures',
                  'Medicine availability searchable listing',
                  'Printable SVG & PNG QR code',
                  'SEO metadata & mobile-responsive design',
                  'Self-update & free-hosting deployment guide',
                ].map((item) => (
                  <li key={item} className="flex items-start gap-2.5">
                    <CheckCircle2 className="h-4 w-4 text-brand-600 shrink-0 mt-0.5" />
                    <span>{item}</span>
                  </li>
                ))}
                {[
                  'No ongoing hosting or domain included',
                  'No inventory dashboard, GST billing, or ongoing support',
                ].map((item) => (
                  <li key={item} className="flex items-start gap-2.5 text-slate-500">
                    <XCircle className="h-4 w-4 text-slate-400 shrink-0 mt-0.5" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
              <Link to="/register?plan=one_time_website" className="mt-8 block">
                <Button variant="outline" size="lg" className="w-full">
                  Order One-Time Website (₹3,000)
                </Button>
              </Link>
              <p className="text-[11px] text-slate-500 mt-3">
                Note: After delivery, the owner is responsible for hosting, updates, and keeping legally required disclosures current.
              </p>
            </div>

            {/* Product B */}
            <div className="rounded-3xl border-2 border-brand-600 bg-white p-8 shadow-xl relative flex flex-col">
              <span className="absolute -top-3.5 right-6 px-3.5 py-1 rounded-full bg-brand-600 text-white text-xs font-bold shadow">
                Recommended • Managed SaaS
              </span>
              <div className="inline-flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-brand-700 mb-3">
                <Smartphone className="h-4 w-4" /> Product B • Full Cloud Platform
              </div>
              <h3 className="text-2xl font-bold text-brand-950">PharmaWeb Subscription</h3>
              <div className="mt-4 flex items-baseline gap-2">
                <span className="text-4xl font-extrabold text-brand-950 tabular-nums">₹499</span>
                <span className="text-sm text-slate-500">/ month (1 premises, up to 3 staff)</span>
              </div>
              <p className="text-sm text-slate-600 mt-3">
                Managed public pharmacy website plus complete daily operations: inventory, batches, expiry alerts, GST billing, and reporting.
              </p>
              <ul className="mt-6 space-y-3 text-sm text-slate-700 flex-1">
                {[
                  'Managed public pharmacy website (/p/your-name) with 3 themes',
                  'Full pharmacy owner & staff dashboard (up to 3 staff accounts)',
                  'Batch-wise inventory, FEFO allocation & expiry warnings',
                  'GST billing / POS, PDF invoices & thermal receipts',
                  'Purchases, suppliers, customers & sales returns',
                  'Sales, purchase, tax & stock valuation reports',
                  'QR codes, stock publication reminders & audit logs',
                  'Managed hosting, software updates & support',
                ].map((item) => (
                  <li key={item} className="flex items-start gap-2.5">
                    <CheckCircle2 className="h-4 w-4 text-brand-600 shrink-0 mt-0.5" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
              <Link to="/register?plan=monthly_subscription" className="mt-8 block">
                <Button size="lg" className="w-full">
                  Start PharmaWeb Subscription <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <p className="text-[11px] text-slate-500 mt-3 flex items-center gap-1.5">
                <Users className="h-3.5 w-3.5 text-brand-600" /> Additional licensed branches can be added separately.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Themes Showcase */}
      <section id="themes" className="py-16 bg-slate-50 border-t border-slate-200/70">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-xl mx-auto mb-10">
            <h2 className="text-2xl font-extrabold text-brand-950">Three polished public website themes</h2>
            <p className="text-sm text-slate-600 mt-2">Switch themes anytime from Website Management or export as a standalone static ZIP.</p>
          </div>
          <div className="grid md:grid-cols-3 gap-6">
            {[
              { name: 'Emerald Clinical', desc: 'Crisp emerald header, clean white cards, high readability for patients.', grad: 'from-brand-900 to-brand-600' },
              { name: 'Modern Forest', desc: 'Deep botanical gradient with mint surfaces and balanced clinical tone.', grad: 'from-brand-950 via-brand-800 to-teal-600' },
              { name: 'Clean Minimal', desc: 'Ultra-minimal slate header with monochrome clarity and subtle green status pills.', grad: 'from-slate-900 to-slate-700' },
            ].map((t) => (
              <div key={t.name} className="rounded-2xl overflow-hidden bg-white border border-slate-200 shadow-soft">
                <div className={`h-28 bg-gradient-to-br ${t.grad} p-5 flex flex-col justify-end`}>
                  <div className="h-2.5 w-20 bg-white/40 rounded-full mb-2" />
                  <div className="h-4 w-44 bg-white rounded-md" />
                </div>
                <div className="p-5">
                  <h3 className="font-bold text-brand-950">{t.name}</h3>
                  <p className="text-xs text-slate-600 mt-1">{t.desc}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Regulatory & FAQ disclaimer */}
      <section id="faq" className="py-16 bg-white border-t border-slate-200/70">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="rounded-2xl bg-brand-50/70 border border-brand-200 p-6 sm:p-8">
            <h3 className="text-lg font-bold text-brand-950 mb-2">Important Transparency &amp; Compliance Notice</h3>
            <p className="text-sm text-slate-700 leading-relaxed">
              PharmaWeb provides configurable software tools for pharmacy websites, disclosures, inventory management, and GST invoicing. PharmaWeb is <strong>not</strong> government-approved and does <strong>not</strong> automatically guarantee legal, regulatory, or tax compliance. Pharmacy owners remain responsible for verifying applicable laws, Drugs and Cosmetics Rules, signed state drug control orders, and GST invoice formats with qualified professionals. Initial release websites are informational only and do not accept online medicine orders or prescription fulfilment.
            </p>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-brand-950 text-slate-300 py-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col md:flex-row items-center justify-between gap-6">
          <div className="flex flex-col items-center md:items-start gap-2">
            <BrandLogo dark className="h-9 w-auto" />
            <p className="text-xs text-slate-400">Built for independent Indian medical stores &amp; pharmacy chains.</p>
          </div>
          <div className="flex flex-wrap items-center gap-6 text-xs font-medium">
            <Link to="/privacy" className="hover:text-white transition-colors">Privacy Policy</Link>
            <Link to="/terms" className="hover:text-white transition-colors">Terms of Service</Link>
            <Link to="/login" className="hover:text-white transition-colors">Owner Login</Link>
            <Link to="/register" className="hover:text-white transition-colors">Create Account</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
