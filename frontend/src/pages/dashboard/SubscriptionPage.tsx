import { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { CheckCircle2, Copy, Download } from 'lucide-react';
import { apiRequest, downloadFile } from '../../lib/api';
import { formatDate, formatDateTime, formatINR } from '../../lib/format';
import { useAuth } from '../../context/AuthContext';
import { Badge, Button, Card, Input, LoadingState, PageHeader, Select } from '../../components/ui';

export default function SubscriptionPage() {
  const { user, refreshUser } = useAuth();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [payForm, setPayForm] = useState({
    product_type: 'monthly_subscription',
    reference_id: '',
    payer_note: '',
  });

  const load = async () => {
    try {
      const sub = await apiRequest('/subscriptions/current');
      setData(sub);
      if (sub?.subscription?.product_type === 'one_time_website') {
        setPayForm((prev) => ({
          ...prev,
          product_type: sub.subscription.status === 'active' ? 'monthly_subscription' : 'one_time_website',
        }));
      }
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const submitPayment = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const res = await apiRequest('/subscriptions/payments', {
        method: 'POST',
        body: JSON.stringify(payForm),
      });
      toast.success(res.message);
      setPayForm({ ...payForm, reference_id: '', payer_note: '' });
      await load();
      await refreshUser();
    } catch (err: any) {
      toast.error(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  if (loading || !data) return <LoadingState message="Loading subscription details..." />;

  const sub = data.subscription;
  const ent = data.entitlements;
  const pricing = data.pricing;
  const instr = data.payment_instructions;
  const isPro = ent?.tier === 'pro';
  const slug = user?.branch?.slug || 'pharmacy';

  return (
    <div className="space-y-6">
      <PageHeader
        title="Subscription & Payments"
        subtitle="Review your current package, expiry status, available plans, UPI payment details, and verification history."
      />

      {/* Current Package Summary */}
      <Card className="p-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="space-y-1">
            <p className="text-xs font-medium uppercase tracking-wider text-slate-500">Current Package</p>
            <h2 className="text-xl font-bold text-slate-900">
              {sub?.product_type === 'one_time_website'
                ? 'One-Time Package (Basic)'
                : 'PharmaWeb Subscription (Full ERP)'}
            </h2>
            <p className="text-xs text-slate-600">
              {sub?.product_type === 'one_time_website'
                ? `${formatINR(sub.price_inr)} one-time • Compliance details, basic stock management & static website export`
                : `${formatINR(sub?.price_inr)} / month • Staff limit: ${sub?.staff_limit ?? 3} • Premises: ${sub?.branch_limit ?? 1}`}
            </p>
          </div>
          <div className="flex flex-col sm:items-end gap-1.5">
            {sub && <Badge status={ent?.status || sub.status}>{(ent?.status || sub.status).replace(/_/g, ' ')}</Badge>}
            <p className="text-xs text-slate-500">
              Expiry: {sub?.expires_at ? formatDate(sub.expires_at) : sub?.product_type === 'one_time_website' ? 'One-time (no recurring expiry)' : 'Pending activation'}
            </p>
          </div>
        </div>

        {/* One-time package downloads */}
        <div className="mt-5 pt-4 border-t border-slate-100 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs text-slate-600">
          <span>
            <strong>One-Time Package Downloads:</strong> Static HTML/CSS/JS source ZIP and printable QR code.
          </span>
          <div className="flex gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() =>
                downloadFile('/website/export-zip', `${slug}-static-website.zip`).catch((e) =>
                  toast.error(e.message)
                )
              }
            >
              <Download className="h-3.5 w-3.5" /> Website ZIP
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
      </Card>

      {/* Available Plans */}
      <div className="grid md:grid-cols-2 gap-4">
        <Card className={`p-5 space-y-3 ${!isPro ? 'border-brand-300 bg-brand-50/20' : ''}`}>
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-900">One-Time Package</h3>
            {!isPro && <Badge>Current</Badge>}
          </div>
          <p className="text-2xl font-bold text-slate-900 tabular-nums">
            {formatINR(pricing.one_time_website_inr)} <span className="text-xs font-normal text-slate-500">one-time</span>
          </p>
          <ul className="space-y-1.5 text-xs text-slate-600">
            <li className="flex items-center gap-2"><CheckCircle2 className="h-3.5 w-3.5 text-brand-600" /> Pharmacy Details &amp; licence compliance form</li>
            <li className="flex items-center gap-2"><CheckCircle2 className="h-3.5 w-3.5 text-brand-600" /> Simple Stock Management with alerts &amp; history</li>
            <li className="flex items-center gap-2"><CheckCircle2 className="h-3.5 w-3.5 text-brand-600" /> Exportable static website ZIP &amp; QR code</li>
          </ul>
          <Button
            variant="outline"
            size="sm"
            onClick={() => setPayForm({ ...payForm, product_type: 'one_time_website' })}
          >
            Select One-Time Payment
          </Button>
        </Card>

        <Card className={`p-5 space-y-3 ${isPro ? 'border-brand-300 bg-brand-50/20' : ''}`}>
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-900">Monthly Subscription (Full ERP)</h3>
            {isPro && <Badge status="active">Active Tier</Badge>}
          </div>
          <p className="text-2xl font-bold text-brand-900 tabular-nums">
            {formatINR(pricing.monthly_subscription_inr)} <span className="text-xs font-normal text-slate-500">/ month</span>
          </p>
          <ul className="space-y-1.5 text-xs text-slate-600">
            <li className="flex items-center gap-2"><CheckCircle2 className="h-3.5 w-3.5 text-brand-600" /> Everything in One-Time Package</li>
            <li className="flex items-center gap-2"><CheckCircle2 className="h-3.5 w-3.5 text-brand-600" /> GST Billing/POS, Sales, Purchases &amp; Reports</li>
            <li className="flex items-center gap-2"><CheckCircle2 className="h-3.5 w-3.5 text-brand-600" /> Managed Website, Suppliers, Customers &amp; 3 Staff</li>
          </ul>
          <Button
            size="sm"
            onClick={() => setPayForm({ ...payForm, product_type: 'monthly_subscription' })}
          >
            {isPro ? 'Renew Monthly Plan' : 'Upgrade to Monthly Plan'}
          </Button>
        </Card>
      </div>

      {/* UPI Payment & Reference Submission */}
      <Card className="p-6 space-y-4">
        <div>
          <h2 className="text-sm font-semibold text-slate-900">Pay via UPI &amp; Submit Reference</h2>
          <p className="text-xs text-slate-500 mt-0.5">{instr.instructions}</p>
        </div>

        <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <p className="text-[11px] font-medium text-slate-500">Payee: {instr.payee_name}</p>
            <p className="text-base font-mono font-bold text-slate-900">{instr.upi_id}</p>
          </div>
          <Button
            variant="outline"
            size="sm"
            onClick={() => {
              navigator.clipboard.writeText(instr.upi_id);
              toast.success('UPI ID copied.');
            }}
          >
            <Copy className="h-3.5 w-3.5" /> Copy UPI ID
          </Button>
        </div>

        <form onSubmit={submitPayment} className="grid sm:grid-cols-3 gap-3 items-end">
          <Select
            label="Plan / Action"
            value={payForm.product_type}
            onChange={(e) => setPayForm({ ...payForm, product_type: e.target.value })}
          >
            <option value="monthly_subscription">Monthly Subscription ({formatINR(pricing.monthly_subscription_inr)})</option>
            <option value="one_time_website">One-Time Package ({formatINR(pricing.one_time_website_inr)})</option>
            <option value="additional_branch">Additional Branch ({formatINR(pricing.additional_branch_inr)})</option>
          </Select>
          <Input
            label="UPI UTR / Reference ID *"
            placeholder="12-digit reference ID"
            value={payForm.reference_id}
            onChange={(e) => setPayForm({ ...payForm, reference_id: e.target.value })}
            required
          />
          <Button type="submit" loading={submitting}>Submit for Verification</Button>
          <div className="sm:col-span-3">
            <Input
              label="Payer Name / Note (optional)"
              placeholder="Account holder name or remarks"
              value={payForm.payer_note}
              onChange={(e) => setPayForm({ ...payForm, payer_note: e.target.value })}
            />
          </div>
        </form>
      </Card>

      {/* Payment Verification History */}
      <Card className="overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-100">
          <h3 className="text-sm font-semibold text-slate-900">Payment History &amp; Verification Status</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-[11px] uppercase text-slate-500">
              <tr>
                <th className="text-left px-5 py-3">Date</th>
                <th className="text-left px-5 py-3">Package</th>
                <th className="text-left px-5 py-3">Reference ID</th>
                <th className="text-right px-5 py-3">Amount</th>
                <th className="text-left px-5 py-3">Status</th>
                <th className="text-left px-5 py-3">Notes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.payments.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-5 py-8 text-center text-slate-400 text-xs">
                    No payment references submitted yet.
                  </td>
                </tr>
              ) : (
                data.payments.map((p: any) => (
                  <tr key={p.id}>
                    <td className="px-5 py-3 text-xs text-slate-500">{formatDateTime(p.created_at)}</td>
                    <td className="px-5 py-3 text-xs capitalize">{p.product_type.replace(/_/g, ' ')}</td>
                    <td className="px-5 py-3 font-mono text-xs">{p.reference_id}</td>
                    <td className="px-5 py-3 text-right font-semibold tabular-nums">{formatINR(p.amount_inr)}</td>
                    <td className="px-5 py-3"><Badge status={p.status}>{p.status}</Badge></td>
                    <td className="px-5 py-3 text-xs text-slate-500">{p.admin_notes || p.payer_note || '—'}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
