import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowUpRight,
  Boxes,
  Clock,
  ExternalLink,
  Globe,
  PackageX,
  ReceiptIndianRupee,
  ShieldCheck,
  TrendingUp,
} from 'lucide-react';
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { apiRequest } from '../../lib/api';
import { formatDate, formatDateTime, formatINR } from '../../lib/format';
import { Badge, Button, Card, LoadingState, PageHeader } from '../../components/ui';

export default function OverviewPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    apiRequest('/pharmacy/overview')
      .then(setData)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingState message="Loading pharmacy dashboard..." />;
  if (error || !data) {
    return (
      <Card className="p-8 text-center">
        <p className="text-rose-600 font-medium">{error || 'Unable to load dashboard.'}</p>
      </Card>
    );
  }

  const k = data.kpis;
  const kpiCards = [
    { label: 'Total Products', value: k.total_products, icon: Boxes, color: 'text-brand-600 bg-brand-50' },
    { label: 'Available Stock Units', value: k.available_stock_units, icon: TrendingUp, color: 'text-emerald-600 bg-emerald-50' },
    { label: 'Low Stock Alerts', value: k.low_stock_count, icon: AlertTriangle, color: 'text-amber-600 bg-amber-50' },
    { label: 'Near Expiry (90d)', value: k.near_expiry_count, icon: Clock, color: 'text-orange-600 bg-orange-50' },
    { label: 'Expired Batches', value: k.expired_batch_count, icon: PackageX, color: 'text-rose-600 bg-rose-50' },
    { label: "Today's Sales", value: formatINR(k.today_sales), icon: ReceiptIndianRupee, color: 'text-brand-700 bg-brand-100' },
    { label: 'Monthly Sales', value: formatINR(k.monthly_sales), icon: TrendingUp, color: 'text-emerald-700 bg-emerald-100' },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Pharmacy Overview"
        subtitle="Live snapshot of stock, sales, expiry alerts, compliance, and your public website."
        actions={
          <>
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

      {/* KPI Strip */}
      <div className="grid grid-cols-2 md:grid-cols-4 xl:grid-cols-7 gap-3.5">
        {kpiCards.map((c) => (
          <Card key={c.label} className="p-4 flex flex-col justify-between">
            <div className="flex items-center justify-between mb-2">
              <div className={`h-8 w-8 rounded-xl flex items-center justify-center ${c.color}`}>
                <c.icon className="h-4 w-4" />
              </div>
            </div>
            <div>
              <p className="text-[11px] font-medium text-slate-500">{c.label}</p>
              <p className="text-lg font-bold text-brand-950 tabular-nums mt-0.5">{c.value}</p>
            </div>
          </Card>
        ))}
      </div>

      {/* Charts + Status Panel */}
      <div className="grid lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-2 p-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-base font-bold text-brand-950">7-Day Sales Trend</h2>
              <p className="text-xs text-slate-500">Completed GST invoices excluding cancelled bills</p>
            </div>
            <Link to="/dashboard/reports" className="text-xs font-semibold text-brand-700 hover:underline">
              Full Reports →
            </Link>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.sales_trend}>
                <defs>
                  <linearGradient id="pwSalesGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#059669" stopOpacity={0.28} />
                    <stop offset="95%" stopColor="#059669" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 12, fill: '#64748B' }} />
                <YAxis tick={{ fontSize: 12, fill: '#64748B' }} />
                <Tooltip formatter={(v: any) => formatINR(v)} />
                <Area type="monotone" dataKey="sales" stroke="#059669" strokeWidth={2.5} fill="url(#pwSalesGrad)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <div className="space-y-4">
          <Card className="p-5">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <Globe className="h-4 w-4 text-brand-600" />
                <h3 className="text-sm font-bold text-brand-950">Website Status</h3>
              </div>
              <Badge status={data.website.is_published ? 'active' : 'pending'}>
                {data.website.is_published ? 'Published' : 'Draft'}
              </Badge>
            </div>
            <p className="text-xs text-slate-600">URL: <code className="font-semibold text-brand-800">/p/{data.website.slug}</code></p>
            <p className="text-xs text-slate-500 mt-1">
              Last Stock Update: {formatDateTime(data.website.last_stock_published_at)}
            </p>
            <Link to="/dashboard/website" className="block mt-3">
              <Button variant="outline" size="sm" className="w-full">Manage Website &amp; QR</Button>
            </Link>
          </Card>

          <Card className="p-5">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <ShieldCheck className="h-4 w-4 text-brand-600" />
                <h3 className="text-sm font-bold text-brand-950">Disclosure Checklist</h3>
              </div>
              <Badge status={data.compliance.overall_status}>
                {data.compliance.score_percent}% Ready
              </Badge>
            </div>
            <div className="w-full h-2 bg-slate-100 rounded-full overflow-hidden">
              <div
                className="h-full bg-brand-600 rounded-full transition-all"
                style={{ width: `${data.compliance.score_percent}%` }}
              />
            </div>
            <p className="text-xs text-slate-500 mt-2">
              {data.compliance.stock_update_overdue
                ? 'Stock availability update is overdue — publish now.'
                : 'Disclosure status looks healthy.'}
            </p>
            <Link to="/dashboard/pharmacy" className="block mt-3">
              <Button variant="outline" size="sm" className="w-full">Review Disclosures</Button>
            </Link>
          </Card>

          <Card className="p-5 bg-brand-950 text-white border-brand-900">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-brand-300">Subscription</span>
              <Badge status={data.subscription.status}>{data.subscription.status.replace('_', ' ')}</Badge>
            </div>
            <p className="text-base font-bold mt-2">
              {data.subscription.product_type === 'one_time_website'
                ? 'One-Time Website (₹3,000)'
                : `Monthly SaaS (₹${data.subscription.price_inr}/mo)`}
            </p>
            <p className="text-xs text-brand-200 mt-1">
              Staff limit: {data.subscription.staff_limit} • Premises: {data.subscription.branch_limit}
            </p>
            <Link to="/dashboard/subscription" className="inline-block mt-3 text-xs font-semibold text-brand-300 hover:underline">
              Billing &amp; Renewal →
            </Link>
          </Card>
        </div>
      </div>

      {/* Recent Activity */}
      <div className="grid lg:grid-cols-2 gap-6">
        <Card className="overflow-hidden">
          <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
            <h3 className="text-sm font-bold text-brand-950">Recent Invoices</h3>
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
                    <tr key={inv.id} className="hover:bg-slate-50/70">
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
          <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
            <h3 className="text-sm font-bold text-brand-950">Recent Purchases</h3>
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
                    <tr key={p.id} className="hover:bg-slate-50/70">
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
