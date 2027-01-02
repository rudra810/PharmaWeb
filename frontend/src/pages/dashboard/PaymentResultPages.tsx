import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { AlertTriangle, ArrowRight, CheckCircle2, Clock, Download, RefreshCw, XCircle } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { formatDateTime, formatINR } from '../../lib/format';
import { Badge, Button, Card, LoadingState } from '../../components/ui';
import { BrandLogo } from '../../components/BrandLogo';

interface BillingStatusResponse {
  entitlements: {
    tier: string;
    product_type: string;
    status: string;
    payment_state?: string;
    has_verified_payment?: boolean;
  };
  latest_payment: {
    id: string;
    product_type: string;
    amount_inr: number;
    provider: string;
    payment_state: string;
    reference_id: string;
    razorpay_order_id?: string | null;
    razorpay_payment_id?: string | null;
    failure_reason?: string | null;
    invoice_id?: string | null;
    invoice_status?: string | null;
    created_at: string;
  } | null;
}

function useVerifiedBillingStatus() {
  const { refreshUser } = useAuth();
  const [data, setData] = useState<BillingStatusResponse | null>(null);
  const [error, setError] = useState<string>('');
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const token = localStorage.getItem('pw_access_token') || '';
      const res = await fetch('/api/billing/status', {
        headers: { Authorization: `Bearer ${token}` },
      });
      const json = await res.json();
      if (!res.ok) throw new Error(json.detail || 'Unable to verify billing status.');
      setData(json);
      await refreshUser();
    } catch (err: any) {
      setError(err.message || 'Unable to verify billing status.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return { data, error, loading, reload: load };
}

export function PaymentSuccessPage() {
  const { data, error, loading, reload } = useVerifiedBillingStatus();

  if (loading) {
    return <LoadingState message="Confirming payment status with the server..." />;
  }

  const verified = Boolean(data?.entitlements?.has_verified_payment);
  const payment = data?.latest_payment;
  const state = data?.entitlements?.payment_state || payment?.payment_state || 'UNPAID';

  const downloadInvoice = async () => {
    if (!payment?.invoice_id) return;
    const token = localStorage.getItem('pw_access_token') || '';
    const res = await fetch(`/api/billing/invoices/${payment.invoice_id}/pdf`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!res.ok) return;
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `pharmaweb-invoice-${payment.invoice_id}.pdf`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="max-w-xl mx-auto py-8 space-y-4">
      <Card className="p-8 text-center space-y-4">
        <div className="flex justify-center pb-1">
          <BrandLogo variant="horizontal" className="h-8 w-auto" />
        </div>
        {error ? (
          <>
            <AlertTriangle className="h-12 w-12 text-amber-500 mx-auto" />
            <h1 className="text-xl font-bold text-slate-900">Unable to Verify Payment Status</h1>
            <p className="text-sm text-slate-600">{error}</p>
            <Button onClick={reload} variant="outline">
              <RefreshCw className="h-4 w-4" /> Retry Verification
            </Button>
          </>
        ) : verified ? (
          <>
            <div className="h-14 w-14 rounded-2xl bg-brand-50 text-brand-600 flex items-center justify-center mx-auto">
              <CheckCircle2 className="h-8 w-8" />
            </div>
            <h1 className="text-2xl font-bold text-brand-950">Payment Confirmed</h1>
            <p className="text-sm text-slate-600">
              Our backend has verified your payment and activated your package entitlements.
            </p>
            {payment && (
              <div className="rounded-xl bg-slate-50 border border-slate-200 p-4 text-left text-xs space-y-1.5">
                <div className="flex justify-between">
                  <span className="text-slate-500">Status</span>
                  <Badge status="active">{state.replace(/_/g, ' ')}</Badge>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Amount</span>
                  <span className="font-bold text-slate-900">{formatINR(payment.amount_inr)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Reference</span>
                  <span className="font-mono text-slate-700">{payment.razorpay_payment_id || payment.reference_id}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Date</span>
                  <span className="text-slate-700">{formatDateTime(payment.created_at)}</span>
                </div>
              </div>
            )}
            <div className="flex flex-wrap justify-center gap-3 pt-2">
              {payment?.invoice_id && (
                <Button variant="outline" onClick={downloadInvoice}>
                  <Download className="h-4 w-4" /> Download Invoice PDF
                </Button>
              )}
              <Link to="/dashboard">
                <Button>
                  Open Dashboard <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
            </div>
          </>
        ) : (
          <>
            <div className="h-14 w-14 rounded-2xl bg-amber-50 text-amber-600 flex items-center justify-center mx-auto">
              <Clock className="h-8 w-8" />
            </div>
            <h1 className="text-2xl font-bold text-slate-900">Payment Not Yet Verified</h1>
            <p className="text-sm text-slate-600">
              Current server status is <strong>{state.replace(/_/g, ' ')}</strong>. Visiting this page does not unlock paid features until payment confirmation is recorded by the backend.
            </p>
            <div className="flex flex-wrap justify-center gap-3 pt-2">
              <Button variant="outline" onClick={reload}>
                <RefreshCw className="h-4 w-4" /> Check Again
              </Button>
              <Link to="/dashboard/subscription">
                <Button>Go to Subscription &amp; Payments</Button>
              </Link>
            </div>
          </>
        )}
      </Card>
    </div>
  );
}

export function PaymentFailedPage() {
  const { data, loading, reload } = useVerifiedBillingStatus();

  if (loading) {
    return <LoadingState message="Checking latest payment state..." />;
  }

  const payment = data?.latest_payment;
  const state = data?.entitlements?.payment_state || payment?.payment_state || 'PAYMENT_FAILED';

  return (
    <div className="max-w-xl mx-auto py-8 space-y-4">
      <Card className="p-8 text-center space-y-4">
        <div className="flex justify-center pb-1">
          <BrandLogo variant="horizontal" className="h-8 w-auto" />
        </div>
        <div className="h-14 w-14 rounded-2xl bg-rose-50 text-rose-600 flex items-center justify-center mx-auto">
          <XCircle className="h-8 w-8" />
        </div>
        <h1 className="text-2xl font-bold text-slate-900">Payment Incomplete or Failed</h1>
        <p className="text-sm text-slate-600">
          Server status: <strong>{state.replace(/_/g, ' ')}</strong>. Paid pharmacy features remain locked until a payment is verified.
        </p>
        {payment?.failure_reason && (
          <div className="rounded-xl bg-rose-50 border border-rose-200 p-3 text-xs text-rose-800">
            {payment.failure_reason}
          </div>
        )}
        <div className="flex flex-wrap justify-center gap-3 pt-2">
          <Button variant="outline" onClick={reload}>
            <RefreshCw className="h-4 w-4" /> Refresh Status
          </Button>
          <Link to="/dashboard/subscription">
            <Button>Try Payment Again</Button>
          </Link>
          <Link to="/dashboard/support">
            <Button variant="outline">Contact Support</Button>
          </Link>
        </div>
      </Card>
    </div>
  );
}
