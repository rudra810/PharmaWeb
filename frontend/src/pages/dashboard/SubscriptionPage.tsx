import { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { AlertCircle, CheckCircle2, Copy, CreditCard, Download, FileText, RefreshCw } from 'lucide-react';
import { apiRequest, downloadFile } from '../../lib/api';
import { formatDate, formatDateTime, formatINR } from '../../lib/format';
import { useAuth } from '../../context/AuthContext';
import { Badge, Button, Card, Input, LoadingState, PageHeader, Select } from '../../components/ui';
import { BrandLogo } from '../../components/BrandLogo';

declare global {
  interface Window {
    Razorpay?: any;
  }
}

function loadRazorpayScript(): Promise<boolean> {
  if (window.Razorpay) return Promise.resolve(true);
  return new Promise((resolve) => {
    const script = document.createElement('script');
    script.src = 'https://checkout.razorpay.com/v1/checkout.js';
    script.onload = () => resolve(true);
    script.onerror = () => resolve(false);
    document.body.appendChild(script);
  });
}

export default function SubscriptionPage() {
  const { user, refreshUser } = useAuth();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [rzpLoading, setRzpLoading] = useState(false);
  const [payForm, setPayForm] = useState({
    product_type: 'one_time_website',
    reference_id: '',
    payer_note: '',
  });

  const load = async () => {
    try {
      const sub = await apiRequest('/subscriptions/current');
      setData(sub);
      const isPaidBasic =
        sub?.entitlements?.has_verified_payment && sub?.entitlements?.tier === 'basic';
      setPayForm((prev) => ({
        ...prev,
        product_type: isPaidBasic ? 'monthly_subscription' : sub?.subscription?.product_type || 'one_time_website',
      }));
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const startRazorpayCheckout = async (productType: string) => {
    setRzpLoading(true);
    try {
      const loaded = await loadRazorpayScript();
      if (!loaded) {
        toast.error('Unable to load Razorpay Checkout script. Check your internet connection.');
        return;
      }
      // Backend strictly determines payable amount — no amount sent from frontend!
      const order = await fetch('/api/billing/create-order', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${localStorage.getItem('pw_access_token') || ''}`,
        },
        body: JSON.stringify({ product_type: productType }),
      });
      const orderData = await order.json();
      if (!order.ok) {
        throw new Error(orderData.detail || 'Unable to create Razorpay order.');
      }

      const rzp = new window.Razorpay({
        key: orderData.key_id,
        amount: orderData.amount,
        currency: orderData.currency,
        name: 'PharmaWeb',
        description: productType === 'one_time_website' ? 'One-Time Package' : 'Monthly Subscription',
        order_id: orderData.order_id,
        prefill: {
          name: user?.full_name || '',
          email: user?.email || '',
          contact: user?.phone || '',
        },
        theme: { color: '#059669' },
        handler: async (response: any) => {
          try {
            const vRes = await fetch('/api/billing/verify-payment', {
              method: 'POST',
              headers: {
                'Content-Type': 'application/json',
                Authorization: `Bearer ${localStorage.getItem('pw_access_token') || ''}`,
              },
              body: JSON.stringify({
                razorpay_order_id: response.razorpay_order_id,
                razorpay_payment_id: response.razorpay_payment_id,
                razorpay_signature: response.razorpay_signature,
              }),
            });
            const vData = await vRes.json();
            if (!vRes.ok) throw new Error(vData.detail || 'Payment verification failed.');
            toast.success('Payment verified and package activated!');
            await load();
            await refreshUser();
          } catch (err: any) {
            toast.error(err.message);
            await load();
          }
        },
        modal: {
          ondismiss: () => {
            toast.info('Checkout closed. Access remains locked until payment is verified.');
            load();
          },
        },
      });
      rzp.open();
    } catch (err: any) {
      toast.error(err.message);
    } finally {
      setRzpLoading(false);
    }
  };

  const submitManualPayment = async (e: React.FormEvent) => {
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

  const reconcileOrder = async (paymentId: string) => {
    try {
      const res = await fetch(`/api/billing/reconcile/${paymentId}`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${localStorage.getItem('pw_access_token') || ''}` },
      });
      const json = await res.json();
      if (!res.ok) throw new Error(json.detail || 'Reconciliation failed.');
      toast.success(`Status updated: ${json.payment.payment_state}`);
      await load();
      await refreshUser();
    } catch (err: any) {
      toast.error(err.message);
    }
  };

  const retryInvoice = async (paymentId: string) => {
    try {
      const res = await fetch(`/api/billing/invoices/${paymentId}/retry`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${localStorage.getItem('pw_access_token') || ''}` },
      });
      const json = await res.json();
      if (!res.ok) throw new Error(json.detail || 'Invoice retry failed.');
      toast.success(`Invoice ${json.invoice_number} generated.`);
      await load();
    } catch (err: any) {
      toast.error(err.message);
    }
  };

  const downloadSaasInvoice = async (invoiceId: string, invoiceNumber: string) => {
    try {
      const res = await fetch(`/api/billing/invoices/${invoiceId}/pdf`, {
        headers: { Authorization: `Bearer ${localStorage.getItem('pw_access_token') || ''}` },
      });
      if (!res.ok) throw new Error('Unable to download invoice PDF.');
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${invoiceNumber}.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err: any) {
      toast.error(err.message);
    }
  };

  if (loading || !data) return <LoadingState message="Loading billing status..." />;

  const sub = data.subscription;
  const ent = data.entitlements;
  const pricing = data.pricing;
  const instr = data.payment_instructions;
  const isVerified = !!ent?.has_verified_payment;
  const isPro = ent?.tier === 'pro';
  const paymentState = ent?.payment_state || 'UNPAID';
  const slug = user?.branch?.slug || 'pharmacy';

  return (
    <div className="space-y-6">
      <PageHeader
        title="Subscription & Payments"
        subtitle="Verified payment status, Razorpay checkout, manual UPI verification, and downloadable invoices."
      />

      {!isVerified && (
        <div className="rounded-xl border border-amber-300 bg-amber-50 p-4 flex items-start gap-3 text-sm text-amber-900">
          <AlertCircle className="h-5 w-5 shrink-0 mt-0.5" />
          <div>
            <p className="font-semibold">Payment Required — Current State: {paymentState.replace(/_/g, ' ')}</p>
            <p className="text-xs mt-0.5 text-amber-800">
              All paid pharmacy features remain locked until the backend confirms your payment.
            </p>
          </div>
        </div>
      )}

      {/* Current Package Summary */}
      <Card className="p-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-start gap-3">
            <BrandLogo variant="icon" className="h-10 w-10 shrink-0 mt-0.5" />
            <div className="space-y-1">
              <p className="text-xs font-medium uppercase tracking-wider text-slate-500">Current Package</p>
            <h2 className="text-xl font-bold text-slate-900">
              {sub?.product_type === 'one_time_website'
                ? 'One-Time Package (Basic)'
                : 'PharmaWeb Subscription (Full ERP)'}
            </h2>
            <p className="text-xs text-slate-600">
              {sub?.product_type === 'one_time_website'
                ? `${formatINR(pricing.one_time_website_inr)} one-time • Compliance details, basic stock management & static website export`
                : `${formatINR(pricing.monthly_subscription_inr)} / month • Staff limit: ${sub?.staff_limit ?? 3} • Premises: ${sub?.branch_limit ?? 1}`}
            </p>
            </div>
          </div>
          <div className="flex flex-col sm:items-end gap-1.5">
            <Badge status={isVerified ? 'active' : paymentState === 'PAYMENT_PENDING' ? 'pending' : 'expired'}>
              {paymentState.replace(/_/g, ' ')}
            </Badge>
            <p className="text-xs text-slate-500">
              Expiry: {sub?.expires_at ? formatDate(sub.expires_at) : isVerified && sub?.product_type === 'one_time_website' ? 'One-time (no expiry)' : 'Pending verified payment'}
            </p>
          </div>
        </div>

        {isVerified && (
          <div className="mt-5 pt-4 border-t border-slate-100 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs text-slate-600">
            <span>
              <strong>Included Downloads:</strong> Export your static website ZIP and printable QR code.
            </span>
            <div className="flex gap-2">
              <Button variant="outline" size="sm" onClick={() => downloadFile('/website/export-zip', `${slug}-static-website.zip`).catch((e) => toast.error(e.message))}>
                <Download className="h-3.5 w-3.5" /> Website ZIP
              </Button>
              <Button variant="outline" size="sm" onClick={() => downloadFile('/website/qr.png', `${slug}-qr.png`).catch((e) => toast.error(e.message))}>
                QR PNG
              </Button>
            </div>
          </div>
        )}
      </Card>

      {/* Available Plans */}
      <div className="grid md:grid-cols-2 gap-4">
        <Card className={`p-5 space-y-3 ${isVerified && !isPro ? 'border-brand-300 bg-brand-50/20' : ''}`}>
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-900">One-Time Package</h3>
            {isVerified && !isPro && <Badge status="active">Active</Badge>}
          </div>
          <p className="text-2xl font-bold text-slate-900 tabular-nums">
            {formatINR(pricing.one_time_website_inr)} <span className="text-xs font-normal text-slate-500">one-time</span>
          </p>
          <ul className="space-y-1.5 text-xs text-slate-600">
            <li className="flex items-center gap-2"><CheckCircle2 className="h-3.5 w-3.5 text-brand-600" /> Pharmacy Details &amp; licence compliance form</li>
            <li className="flex items-center gap-2"><CheckCircle2 className="h-3.5 w-3.5 text-brand-600" /> Simple Stock Management with alerts &amp; history</li>
            <li className="flex items-center gap-2"><CheckCircle2 className="h-3.5 w-3.5 text-brand-600" /> Static website ZIP &amp; printable QR code</li>
          </ul>
          <div className="flex flex-wrap gap-2 pt-1">
            {data.razorpay_configured && (
              <Button size="sm" loading={rzpLoading} onClick={() => startRazorpayCheckout('one_time_website')}>
                <CreditCard className="h-3.5 w-3.5" /> Pay with Razorpay
              </Button>
            )}
            <Button variant="outline" size="sm" onClick={() => setPayForm({ ...payForm, product_type: 'one_time_website' })}>
              Pay via UPI
            </Button>
          </div>
        </Card>

        <Card className={`p-5 space-y-3 ${isPro ? 'border-brand-300 bg-brand-50/20' : ''}`}>
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-900">Monthly Subscription (Full ERP)</h3>
            {isPro && <Badge status="active">Active</Badge>}
          </div>
          <p className="text-2xl font-bold text-brand-900 tabular-nums">
            {formatINR(pricing.monthly_subscription_inr)} <span className="text-xs font-normal text-slate-500">/ month</span>
          </p>
          <ul className="space-y-1.5 text-xs text-slate-600">
            <li className="flex items-center gap-2"><CheckCircle2 className="h-3.5 w-3.5 text-brand-600" /> Everything in One-Time Package</li>
            <li className="flex items-center gap-2"><CheckCircle2 className="h-3.5 w-3.5 text-brand-600" /> GST Billing/POS, Sales, Purchases &amp; Reports</li>
            <li className="flex items-center gap-2"><CheckCircle2 className="h-3.5 w-3.5 text-brand-600" /> Managed Website, Suppliers, Customers &amp; 3 Staff</li>
          </ul>
          <div className="flex flex-wrap gap-2 pt-1">
            {data.razorpay_configured && (
              <Button size="sm" loading={rzpLoading} onClick={() => startRazorpayCheckout('monthly_subscription')}>
                <CreditCard className="h-3.5 w-3.5" /> Pay with Razorpay
              </Button>
            )}
            <Button variant="outline" size="sm" onClick={() => setPayForm({ ...payForm, product_type: 'monthly_subscription' })}>
              {isPro ? 'Renew via UPI' : 'Upgrade via UPI'}
            </Button>
          </div>
        </Card>
      </div>

      {!data.razorpay_configured && (
        <p className="text-xs text-slate-500">
          Online Razorpay checkout activates automatically once server credentials (<code>RAZORPAY_KEY_ID</code>, <code>RAZORPAY_KEY_SECRET</code>, <code>RAZORPAY_WEBHOOK_SECRET</code>) are configured. Manual UPI verification is active below.
        </p>
      )}

      {/* Manual UPI Payment */}
      <Card className="p-6 space-y-4">
        <div>
          <h2 className="text-sm font-semibold text-slate-900">Manual UPI Payment &amp; Reference Submission</h2>
          <p className="text-xs text-slate-500 mt-0.5">{instr.instructions}</p>
        </div>

        <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <p className="text-[11px] font-medium text-slate-500">Payee: {instr.payee_name}</p>
            <p className="text-base font-mono font-bold text-slate-900">{instr.upi_id}</p>
          </div>
          <Button variant="outline" size="sm" onClick={() => { navigator.clipboard.writeText(instr.upi_id); toast.success('UPI ID copied.'); }}>
            <Copy className="h-3.5 w-3.5" /> Copy UPI ID
          </Button>
        </div>

        <form onSubmit={submitManualPayment} className="grid sm:grid-cols-3 gap-3 items-end">
          <Select label="Plan" value={payForm.product_type} onChange={(e) => setPayForm({ ...payForm, product_type: e.target.value })}>
            <option value="one_time_website">One-Time Package ({formatINR(pricing.one_time_website_inr)})</option>
            <option value="monthly_subscription">Monthly Subscription ({formatINR(pricing.monthly_subscription_inr)})</option>
            <option value="additional_branch">Additional Branch ({formatINR(pricing.additional_branch_inr)})</option>
          </Select>
          <Input label="UPI UTR / Reference ID *" placeholder="12-digit reference ID" value={payForm.reference_id} onChange={(e) => setPayForm({ ...payForm, reference_id: e.target.value })} required />
          <Button type="submit" loading={submitting}>Submit for Verification</Button>
          <div className="sm:col-span-3">
            <Input label="Payer Name / Note (optional)" value={payForm.payer_note} onChange={(e) => setPayForm({ ...payForm, payer_note: e.target.value })} />
          </div>
        </form>
      </Card>

      {/* Invoices & Receipts */}
      <Card className="overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-100">
          <h3 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
            <FileText className="h-4 w-4 text-brand-600" /> Invoices &amp; Payment Receipts
          </h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-[11px] uppercase text-slate-500">
              <tr>
                <th className="text-left px-5 py-3">Invoice No</th>
                <th className="text-left px-5 py-3">Issued</th>
                <th className="text-left px-5 py-3">Package</th>
                <th className="text-right px-5 py-3">Amount</th>
                <th className="text-left px-5 py-3">Status</th>
                <th className="text-right px-5 py-3">Download</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(!data.invoices || data.invoices.length === 0) ? (
                <tr><td colSpan={6} className="px-5 py-8 text-center text-slate-400 text-xs">Invoices appear here only after payment is verified.</td></tr>
              ) : (
                data.invoices.map((inv: any) => (
                  <tr key={inv.id}>
                    <td className="px-5 py-3 font-mono text-xs font-semibold text-brand-900">{inv.invoice_number}</td>
                    <td className="px-5 py-3 text-xs text-slate-500">{formatDateTime(inv.issued_at)}</td>
                    <td className="px-5 py-3 text-xs text-slate-700">{inv.package_description}</td>
                    <td className="px-5 py-3 text-right font-semibold tabular-nums">{formatINR(inv.total_amount)}</td>
                    <td className="px-5 py-3"><Badge status={inv.payment_status === 'PAID' ? 'active' : 'expired'}>{inv.payment_status}</Badge></td>
                    <td className="px-5 py-3 text-right">
                      <Button variant="outline" size="sm" onClick={() => downloadSaasInvoice(inv.id, inv.invoice_number)}>
                        <Download className="h-3.5 w-3.5" /> PDF
                      </Button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Payment History */}
      <Card className="overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-100">
          <h3 className="text-sm font-semibold text-slate-900">Payment History</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-[11px] uppercase text-slate-500">
              <tr>
                <th className="text-left px-5 py-3">Date</th>
                <th className="text-left px-5 py-3">Provider</th>
                <th className="text-left px-5 py-3">Reference / Order</th>
                <th className="text-right px-5 py-3">Amount</th>
                <th className="text-left px-5 py-3">State</th>
                <th className="text-right px-5 py-3">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.payments.length === 0 ? (
                <tr><td colSpan={6} className="px-5 py-8 text-center text-slate-400 text-xs">No payment attempts yet.</td></tr>
              ) : (
                data.payments.map((p: any) => (
                  <tr key={p.id}>
                    <td className="px-5 py-3 text-xs text-slate-500">{formatDateTime(p.created_at)}</td>
                    <td className="px-5 py-3 text-xs uppercase">{p.provider}</td>
                    <td className="px-5 py-3 font-mono text-xs">{p.razorpay_payment_id || p.razorpay_order_id || p.reference_id}</td>
                    <td className="px-5 py-3 text-right font-semibold tabular-nums">{formatINR(p.amount_inr)}</td>
                    <td className="px-5 py-3">
                      <Badge status={p.payment_state === 'PAYMENT_VERIFIED' ? 'active' : p.payment_state === 'PAYMENT_PENDING' ? 'pending' : 'expired'}>
                        {(p.payment_state || p.status).replace(/_/g, ' ')}
                      </Badge>
                    </td>
                    <td className="px-5 py-3 text-right space-x-1 whitespace-nowrap">
                      {p.provider === 'razorpay' && ['PAYMENT_PENDING', 'PAYMENT_REVIEW_REQUIRED'].includes(p.payment_state) && (
                        <Button variant="outline" size="sm" onClick={() => reconcileOrder(p.id)}>
                          <RefreshCw className="h-3.5 w-3.5" /> Reconcile
                        </Button>
                      )}
                      {p.payment_state === 'PAYMENT_VERIFIED' && p.invoice_status === 'failed' && (
                        <Button variant="outline" size="sm" onClick={() => retryInvoice(p.id)}>
                          Retry Invoice
                        </Button>
                      )}
                    </td>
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
