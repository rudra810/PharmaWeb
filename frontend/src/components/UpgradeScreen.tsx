import { Link } from 'react-router-dom';
import { ArrowRight, CheckCircle2, Download, Lock } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { downloadFile } from '../lib/api';
import { Button, Card } from './ui';
import { BrandLogo } from './BrandLogo';
import { toast } from 'sonner';

const MODULE_INFO: Record<string, { title: string; summary: string; benefits: string[] }> = {
  website_management: {
    title: 'Managed Public Website',
    summary: 'Host and update your pharmacy disclosure website live on PharmaWeb with instant stock syncing and custom themes.',
    benefits: [
      'Automatic live syncing from inventory updates',
      'Switch between 3 polished pharmacy themes anytime',
      'Track stock-publication history & overdue reminders',
      'Managed hosting, updates & SSL included',
    ],
  },
  inventory_erp: {
    title: 'Advanced Inventory ERP',
    summary: 'Full master medicine catalogue, batch management, HSN/GST metadata, and bulk CSV/Excel import-export.',
    benefits: [
      'Dedicated Medicine Catalogue & Batch Management views',
      'Bulk import stock from Excel/CSV files',
      'Full CSV inventory exports & rack tracking',
      'Multi-threshold expiry & low-stock workflows',
    ],
  },
  pos_billing: {
    title: 'GST Billing / POS',
    summary: 'Fast counter billing with automatic FEFO batch selection, CGST/SGST/IGST calculations, and invoice printing.',
    benefits: [
      'Barcode lookup & quick medicine search',
      'Blocks expired or out-of-stock batches automatically',
      'PDF invoices, thermal receipts & WhatsApp bill share',
      'Atomic stock deduction with duplicate-bill protection',
    ],
  },
  sales: {
    title: 'Sales & Invoice History',
    summary: 'Track every invoice, download past PDF bills, cancel invoices safely, and process customer returns.',
    benefits: [
      'Sequential invoice numbering per premises',
      'Partial & full sales returns restoring batch stock',
      'Complete audit trail for cancellations & edits',
    ],
  },
  purchases: {
    title: 'Purchases & Stock Inward',
    summary: 'Record distributor invoices and automatically create or replenish medicine batches with GST totals.',
    benefits: [
      'Supplier invoice tracking & payment status',
      'Auto-creates batch stock & ledger entries',
      'Purchase GST summary for accounting review',
    ],
  },
  suppliers: {
    title: 'Supplier Records',
    summary: 'Maintain a structured directory of wholesale pharma distributors, GSTINs, and drug licence numbers.',
    benefits: [
      'Centralized distributor contact & licence records',
      'Direct linking with purchase invoices',
    ],
  },
  customers: {
    title: 'Customer Directory',
    summary: 'Keep private customer records, phone numbers, and GSTINs for repeat billing.',
    benefits: [
      'Fast customer lookup in POS billing',
      'Private & tenant-isolated (never exposed publicly)',
    ],
  },
  reports: {
    title: 'Sales, Purchase & GST Reports',
    summary: 'Visual summaries of daily sales, payment methods, GST collected, purchases, and stock valuation.',
    benefits: [
      'Period filters (7, 30, 90, 365 days)',
      'CGST / SGST / IGST collected breakdown',
      'Cost vs. retail inventory valuation',
    ],
  },
  staff_management: {
    title: 'Staff Management',
    summary: 'Add up to 3 staff or registered pharmacist accounts with role-based permissions.',
    benefits: [
      'Separate Pharmacist & Pharmacy Staff roles',
      'Activity tracking & account deactivation anytime',
    ],
  },
};

export function UpgradeModuleScreen({ feature }: { feature: string }) {
  const { user } = useAuth();
  const hasVerifiedPayment = !!user?.entitlements?.has_verified_payment;
  const paymentState = user?.entitlements?.payment_state || 'UNPAID';
  const info = MODULE_INFO[feature] || {
    title:
      feature === 'dashboard'
        ? 'Pharmacy Dashboard'
        : feature === 'pharmacy_details'
        ? 'Pharmacy Details & Compliance'
        : feature === 'stock_management'
        ? 'Stock Management'
        : 'Advanced Module',
    summary: !hasVerifiedPayment
      ? 'Complete verified payment to activate your PharmaWeb pharmacy package and unlock access.'
      : 'This module is part of the PharmaWeb Subscription plan.',
    benefits: !hasVerifiedPayment
      ? [
          'Pharmacy Details & drug licence compliance form',
          'Single-page Stock Management with expiry alerts & history',
          'Static website source ZIP & QR code export',
        ]
      : ['Unlock all pharmacy ERP workflows', 'Managed updates and support'],
  };
  const priceInr = !hasVerifiedPayment
    ? user?.entitlements?.one_time_price_inr ?? 3000
    : user?.entitlements?.upgrade_price_inr ?? 499;
  const slug = user?.branch?.slug || 'pharmacy';

  return (
    <div className="max-w-2xl mx-auto py-8">
      <Card className="p-8 space-y-6">
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-start gap-4">
            <div className="h-11 w-11 rounded-xl bg-amber-50 text-amber-700 border border-amber-200 flex items-center justify-center shrink-0">
              <Lock className="h-5 w-5" />
            </div>
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-amber-700">
                {!hasVerifiedPayment
                  ? `Payment Required • ${paymentState.replace(/_/g, ' ')}`
                  : 'Available with Monthly Subscription'}
              </p>
              <h1 className="text-2xl font-bold text-slate-900 mt-0.5">{info.title}</h1>
              <p className="text-sm text-slate-600 mt-2 leading-relaxed">
                {!hasVerifiedPayment
                  ? 'Access to paid features is locked until your payment is confirmed and verified by the backend.'
                  : info.summary}
              </p>
            </div>
          </div>
          <BrandLogo variant="icon" className="h-9 w-9 shrink-0 hidden sm:block" />
        </div>

        <div className="rounded-xl bg-slate-50 border border-slate-200 p-5">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-3">What you unlock</p>
          <ul className="space-y-2.5 text-sm text-slate-700">
            {info.benefits.map((b) => (
              <li key={b} className="flex items-start gap-2.5">
                <CheckCircle2 className="h-4 w-4 text-brand-600 shrink-0 mt-0.5" />
                <span>{b}</span>
              </li>
            ))}
          </ul>
        </div>

        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pt-2 border-t border-slate-100">
          <div>
            <p className="text-xs text-slate-500">
              {!hasVerifiedPayment ? 'One-Time Package starts at' : 'PharmaWeb Subscription'}
            </p>
            <p className="text-2xl font-bold text-brand-900 tabular-nums">
              ₹{priceInr}
              <span className="text-sm font-normal text-slate-500">
                {!hasVerifiedPayment ? ' one-time' : ' / month'}
              </span>
            </p>
          </div>
          <div className="flex flex-wrap gap-2.5">
            <Link to="/dashboard/subscription">
              <Button>
                {!hasVerifiedPayment ? 'Complete Payment' : 'Upgrade to Unlock'} <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
            {hasVerifiedPayment && (
              <Link to="/dashboard">
                <Button variant="outline">Back to Dashboard</Button>
              </Link>
            )}
          </div>
        </div>

        {feature === 'website_management' && hasVerifiedPayment && (
          <div className="pt-4 border-t border-slate-100 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs text-slate-600">
            <span>On the One-Time Package, you can still download your static website ZIP and QR code anytime.</span>
            <div className="flex gap-2 shrink-0">
              <Button
                variant="outline"
                size="sm"
                onClick={() =>
                  downloadFile('/website/export-zip', `${slug}-static-website.zip`).catch((e) =>
                    toast.error(e.message)
                  )
                }
              >
                <Download className="h-3.5 w-3.5" /> Export ZIP
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() =>
                  downloadFile('/website/qr.png', `${slug}-qr.png`).catch((e) => toast.error(e.message))
                }
              >
                QR PNG
              </Button>
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}
