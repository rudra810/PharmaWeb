import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowRight,
  ArrowUpRight,
  CheckCircle2,
  ClipboardCheck,
  CreditCard,
  Download,
  ExternalLink,
  LifeBuoy,
  Package,
  ReceiptIndianRupee,
  ShieldAlert,
} from 'lucide-react';
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { toast } from 'sonner';
import { apiRequest, downloadFile } from '../../lib/api';
import { formatDate, formatINR } from '../../lib/format';
import { useAuth } from '../../context/AuthContext';
import { Badge, Button, Card, LoadingState, PageHeader } from '../../components/ui';

export default function OverviewPage() {
  const { user } = useAuth();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    apiRequest('/pharmacy/overview')
      .then(setData)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingState message="Loading dashboard..." />;
  if (error || !data) {
    return (
      <Card className="p-8 text-center">
        <p className="text-rose-600 font-medium">{error || 'Unable to load dashboard.'}</p>
      </Card>
    );
  }

  const isPro = (data.entitlements?.tier || user?.entitlements?.tier) === 'pro';
  const isDemo = !!(data.company?.is_demo || user?.company?.is_demo);
  const k = data.kpis;
  const c = data.compliance;
  const sub = data.subscription;
  const expiredLicences = c.expired_licences || [];
  const expiringLicences = c.expiring_licences || [];

  // Minimal One-Time Basic Package Dashboard (no unnecessary KPI cards or decorative widgets)
  if (!isPro) {
    return (
      <div className="space-y-6">
        <PageHeader
          title="Dashboard"
          subtitle="Manage your pharmacy compliance records, medicine stock, and package status."
          actions={
            <>
              <Badge status="active">One-Time Package</Badge>
              <Link to={`/p/${data.website.slug}`} target="_blank">
                <Button variant="outline" size="sm">
                  View Public Page <ExternalLink className="h-3.5 w-3.5" />
                </Button>
              </Link>
            </>
          }
        />

        {/* Actionable alerts only when real issues exist */}
        {(expiredLicences.length > 0 || expiringLicences.length > 0 || k.expired_batch_count > 0 || k.low_stock_count > 0) && (
          <div className="rounded-xl border border-amber-200 bg-amber-50/60 p-4 space-y-2 text-sm">
            <div className="flex items-center gap-2 font-semibold text-amber-900">
              <AlertTriangle className="h-4 w-4 shrink-0" /> Attention Required
            </div>
            <ul className="space-y-1 text-xs text-amber-900/90 pl-6 list-disc">
              {expiredLicences.map((l: any) => (
                <li key={l.id}>
                  Drug licence <strong>{l.licence_number}</strong> expired on {formatDate(l.valid_until)}.{' '}
                  <Link to="/dashboard/pharmacy" className="underline font-semibold">Update now</Link>
                </li>
              ))}
              {expiringLicences.map((l: any) => (
                <li key={l.id}>
                  Drug licence <strong>{l.licence_number}</strong> expires in {l.days_left} days ({formatDate(l.valid_until)}).{' '}
                  <Link to="/dashboard/pharmacy" className="underline font-semibold">Review</Link>
                </li>
              ))}
              {k.expired_batch_count > 0 && (
                <li>
                  {k.expired_batch_count} expired stock batch(es) need attention.{' '}
                  <Link to="/dashboard/stock" className="underline font-semibold">Open Stock Management</Link>
                </li>
              )}
              {k.low_stock_count > 0 && (
                <li>
                  {k.low_stock_count} stock item(s) are at or below minimum quantity.{' '}
                  <Link to="/dashboard/stock" className="underline font-semibold">Update Stock</Link>
                </li>
              )}
            </ul>
          </div>
        )}

        {/* Core Status List (Clean, Minimal) */}
        <div className="grid md:grid-cols-2 gap-4">
          <Card className="p-5 space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                {c.information_complete ? (
                  <CheckCircle2 className="h-5 w-5 text-brand-600" />
                ) : (
                  <ShieldAlert className="h-5 w-5 text-amber-600" />
                )}
                <h2 className="text-sm font-semibold text-slate-900">Pharmacy Details &amp; Licences</h2>
              </div>
              <Badge status={c.overall_status}>{c.score_percent}%</Badge>
            </div>
            <p className="text-xs text-slate-600 leading-relaxed">
              {c.information_missing_count > 0
                ? `${c.information_missing_count} required compliance field(s) still missing.`
                : c.documents_pending_verification
                ? 'Documents uploaded and pending admin verification.'
                : 'Pharmacy details and disclosures are up to date.'}
            </p>
            <Link to="/dashboard/pharmacy" className="inline-flex items-center gap-1 text-xs font-semibold text-brand-700 hover:underline">
              Open Pharmacy Details <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </Card>

          <Card className="p-5 space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <Package className="h-5 w-5 text-brand-600" />
                <h2 className="text-sm font-semibold text-slate-900">Medicine Stock</h2>
              </div>
              <span className="text-xs font-semibold text-slate-700 tabular-nums">{k.available_stock_units} units</span>
            </div>
            <p className="text-xs text-slate-600 leading-relaxed">
              {k.total_products} medicine(s) tracked • {k.near_expiry_count} near expiry (90d) • {k.expired_batch_count} expired.
            </p>
            <Link to="/dashboard/stock" className="inline-flex items-center gap-1 text-xs font-semibold text-brand-700 hover:underline">
              Update Stock <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </Card>

          <Card className="p-5 space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <CreditCard className="h-5 w-5 text-brand-600" />
                <h2 className="text-sm font-semibold text-slate-900">Package &amp; Payment Status</h2>
              </div>
              <Badge status="active">One-Time Package</Badge>
            </div>
            <p className="text-xs text-slate-600">
              One-Time Package ({formatINR(sub.price_inr)}) • {isDemo ? 'PAID (Demo Transaction)' : 'Paid'} • Active with no subscription expiry or recurring billing.
            </p>
            <div className="flex flex-wrap items-center gap-3 pt-1">
              <Link to="/dashboard/subscription" className="inline-flex items-center gap-1 text-xs font-semibold text-brand-700 hover:underline">
                View Package Details <ArrowRight className="h-3.5 w-3.5" />
              </Link>
              <button
                onClick={() =>
                  downloadFile('/website/export-zip', `${data.website.slug}-static-website.zip`).catch((e) =>
                    toast.error(e.message)
                  )
                }
                className="inline-flex items-center gap-1 text-xs font-medium text-slate-600 hover:text-brand-700"
              >
                <Download className="h-3.5 w-3.5" /> Download Website ZIP
              </button>
            </div>
          </Card>

          <Card className="p-5 space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <LifeBuoy className="h-5 w-5 text-brand-600" />
                <h2 className="text-sm font-semibold text-slate-900">Need Help?</h2>
              </div>
            </div>
            <p className="text-xs text-slate-600 leading-relaxed">
              Submit questions about compliance disclosures, payment verification, or upgrading to GST billing &amp; ERP.
            </p>
            <Link to="/dashboard/support" className="inline-flex items-center gap-1 text-xs font-semibold text-brand-700 hover:underline">
              Open Support <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </Card>
        </div>

        {/* Hide recurring upsell reminders for one-time demo account */}
        {!isDemo && (
          <Card className="p-5 bg-white border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="space-y-1">
              <p className="text-xs font-semibold text-brand-700 uppercase tracking-wider">Optional Upgrade</p>
              <h3 className="text-sm font-semibold text-slate-900">
                Upgrade to PharmaWeb Subscription ({formatINR(data.entitlements?.upgrade_price_inr ?? 499)}/month)
              </h3>
              <p className="text-xs text-slate-500">
                Add GST billing / POS, sales &amp; returns, purchase orders, supplier &amp; customer records, reports, staff accounts, and managed website sync.
              </p>
            </div>
            <Link to="/dashboard/subscription" className="shrink-0">
              <Button variant="outline" size="sm">View Plans</Button>
            </Link>
          </Card>
        )}
      </div>
    );
  }

  // Full ERP Overview for Monthly Subscription (Pro) Users
  return (
    <div className="space-y-6">
      <PageHeader
        title="Dashboard"
        subtitle="Snapshot of stock, sales, expiry alerts, compliance, and your pharmacy website."
        actions={
          <>
            <Badge status="active">Active Subscription</Badge>
            <Link to={`/p/${data.website.slug}`} target="_blank">
              <Button variant="outline" size="sm">
                Public Site <ExternalLink className="h-3.5 w-3.5" />
              </Button>
            </Link>
            <Link to="/dashboard/pos">
              <Button size="sm">
                New GST Bill <ArrowUpRight className="h-3.5 w-3.5" />
              </Button>
            </Link>
          </>
        }
      />

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          { label: "Today's Sales", value: formatINR(k.today_sales), icon: ReceiptIndianRupee },
          { label: 'Monthly Sales', value: formatINR(k.monthly_sales), icon: ReceiptIndianRupee },
          { label: 'Stock Units', value: `${k.available_stock_units} (${k.total_products} SKUs)`, icon: Package },
          { label: 'Expiry / Low Stock', value: `${k.near_expiry_count} exp • ${k.low_stock_count} low`, icon: ClipboardCheck },
        ].map((item) => (
          <Card key={item.label} className="p-4">
            <div className="flex items-center justify-between text-slate-500 text-xs font-medium">
              <span>{item.label}</span>
              <item.icon className="h-4 w-4 text-brand-600" />
            </div>
            <p className="text-lg font-bold text-slate-900 tabular-nums mt-1.5">{item.value}</p>
          </Card>
        ))}
      </div>

      <div className="grid lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-2 p-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-bold text-slate-900">7-Day Sales Trend</h2>
              <p className="text-xs text-slate-500">Completed GST invoices excluding cancelled bills</p>
            </div>
            <Link to="/dashboard/reports" className="text-xs font-semibold text-brand-700 hover:underline">
              Full Reports →
            </Link>
          </div>
          <div className="h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.sales_trend}>
                <defs>
                  <linearGradient id="pwSalesGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#059669" stopOpacity={0.22} />
                    <stop offset="95%" stopColor="#059669" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 12, fill: '#64748B' }} />
                <YAxis tick={{ fontSize: 12, fill: '#64748B' }} />
                <Tooltip formatter={(v: any) => formatINR(v)} />
                <Area type="monotone" dataKey="sales" stroke="#059669" strokeWidth={2} fill="url(#pwSalesGrad)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <div className="space-y-4">
          <Card className="p-5 space-y-2">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-slate-900">Compliance Readiness</h3>
              <Badge status={c.overall_status}>{c.score_percent}%</Badge>
            </div>
            <p className="text-xs text-slate-500">
              {c.expired_licences?.length > 0
                ? `${c.expired_licences.length} drug licence(s) expired.`
                : c.expiring_licences?.length > 0
                ? `${c.expiring_licences.length} drug licence(s) expiring soon.`
                : 'No urgent licence expiry alerts.'}
            </p>
            <Link to="/dashboard/pharmacy" className="text-xs font-semibold text-brand-700 hover:underline inline-block">
              Open Pharmacy Details →
            </Link>
          </Card>

          <Card className="p-5 space-y-2">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-slate-900">Subscription Status</h3>
              <Badge status={sub.status === 'active' ? 'active' : sub.status}>
                {sub.status === 'active' ? 'Active Subscription' : sub.status.replace(/_/g, ' ')}
              </Badge>
            </div>
            <p className="text-xs text-slate-500">
              Monthly Plan ({formatINR(sub.price_inr)}/mo) • {sub.staff_limit} staff • {sub.branch_limit} premises
            </p>
            <div className="text-[11px] text-slate-600 space-y-0.5 pt-1">
              {sub.starts_at && <p>Start Date: <strong className="text-slate-800">{formatDate(sub.starts_at)}</strong></p>}
              {sub.expires_at && <p>Renewal / Expiry: <strong className="text-slate-800">{formatDate(sub.expires_at)}</strong></p>}
            </div>
            <Link to="/dashboard/subscription" className="text-xs font-semibold text-brand-700 hover:underline inline-block pt-1">
              Manage Subscription →
            </Link>
          </Card>
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <Card className="overflow-hidden">
          <div className="px-5 py-3.5 border-b border-slate-100 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-900">Recent Invoices</h3>
            <Link to="/dashboard/sales" className="text-xs font-semibold text-brand-700 hover:underline">View All</Link>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-xs text-slate-500 uppercase">
                <tr>
                  <th className="text-left px-5 py-2.5">Invoice</th>
                  <th className="text-left px-5 py-2.5">Customer</th>
                  <th className="text-right px-5 py-2.5">Amount</th>
                  <th className="text-left px-5 py-2.5">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.recent_invoices.length === 0 ? (
                  <tr><td colSpan={4} className="px-5 py-8 text-center text-slate-400 text-xs">No invoices created yet.</td></tr>
                ) : (
                  data.recent_invoices.map((inv: any) => (
                    <tr key={inv.id}>
                      <td className="px-5 py-3 font-medium text-brand-900">{inv.invoice_number}</td>
                      <td className="px-5 py-3 text-slate-600">{inv.customer_name}</td>
                      <td className="px-5 py-3 text-right font-semibold tabular-nums">{formatINR(inv.grand_total)}</td>
                      <td className="px-5 py-3"><Badge status={inv.status}>{inv.status}</Badge></td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </Card>

        <Card className="overflow-hidden">
          <div className="px-5 py-3.5 border-b border-slate-100 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-900">Recent Purchases</h3>
            <Link to="/dashboard/purchases" className="text-xs font-semibold text-brand-700 hover:underline">View All</Link>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-xs text-slate-500 uppercase">
                <tr>
                  <th className="text-left px-5 py-2.5">Supplier</th>
                  <th className="text-left px-5 py-2.5">Date</th>
                  <th className="text-right px-5 py-2.5">Total</th>
                  <th className="text-left px-5 py-2.5">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.recent_purchases.length === 0 ? (
                  <tr><td colSpan={4} className="px-5 py-8 text-center text-slate-400 text-xs">No purchases recorded yet.</td></tr>
                ) : (
                  data.recent_purchases.map((p: any) => (
                    <tr key={p.id}>
                      <td className="px-5 py-3 font-medium text-slate-900">{p.supplier_name}</td>
                      <td className="px-5 py-3 text-slate-500">{formatDate(p.purchase_date)}</td>
                      <td className="px-5 py-3 text-right font-semibold tabular-nums">{formatINR(p.total_amount)}</td>
                      <td className="px-5 py-3"><Badge status={p.payment_status}>{p.payment_status}</Badge></td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </Card>
      </div>
    </div>
  );
}
