import { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { Copy, CreditCard, LifeBuoy } from 'lucide-react';
import { apiRequest } from '../../lib/api';
import { formatDateTime, formatINR } from '../../lib/format';
import { Badge, Button, Card, Input, LoadingState, PageHeader, Select, Textarea } from '../../components/ui';

export default function SubscriptionPage() {
  const [data, setData] = useState<any>(null);
  const [tickets, setTickets] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [payForm, setPayForm] = useState({ product_type: 'monthly_subscription', reference_id: '', payer_note: '' });
  const [ticketForm, setTicketForm] = useState({ subject: '', message: '', priority: 'normal' });

  const load = async () => {
    try {
      const [sub, tix] = await Promise.all([
        apiRequest('/subscriptions/current'),
        apiRequest('/subscriptions/tickets'),
      ]);
      setData(sub);
      setTickets(tix);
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
    try {
      const res = await apiRequest('/subscriptions/payments', { method: 'POST', body: JSON.stringify(payForm) });
      toast.success(res.message);
      setPayForm({ ...payForm, reference_id: '', payer_note: '' });
      load();
    } catch (err: any) { toast.error(err.message); }
  };

  const submitTicket = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest('/subscriptions/tickets', { method: 'POST', body: JSON.stringify(ticketForm) });
      toast.success('Support ticket submitted.');
      setTicketForm({ subject: '', message: '', priority: 'normal' });
      load();
    } catch (err: any) { toast.error(err.message); }
  };

  if (loading || !data) return <LoadingState />;

  const sub = data.subscription;
  const instr = data.payment_instructions;

  return (
    <div className="space-y-6">
      <PageHeader title="Subscription, Payments & Support" subtitle="Manage your PharmaWeb plan, submit manual UPI payment references, and contact support." />

      <div className="grid lg:grid-cols-2 gap-6">
        {/* Current Plan Card */}
        <Card className="p-6 bg-brand-950 text-white border-brand-900 space-y-4">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-brand-300 flex items-center gap-1.5">
              <CreditCard className="h-4 w-4" /> Current Plan
            </span>
            {sub && <Badge status={sub.status}>{sub.status.replace('_', ' ')}</Badge>}
          </div>
          <div>
            <h2 className="text-2xl font-extrabold">
              {sub?.product_type === 'one_time_website' ? 'One-Time Static Website' : 'PharmaWeb Monthly SaaS'}
            </h2>
            <p className="text-brand-200 text-sm mt-1">
              {formatINR(sub?.price_inr)} {sub?.product_type === 'one_time_website' ? 'one-time' : '/ month'}
            </p>
          </div>
          <div className="grid grid-cols-3 gap-3 pt-2 text-xs">
            <div className="bg-white/10 rounded-xl p-3">
              <p className="text-brand-200">Staff Limit</p>
              <p className="text-lg font-bold">{sub?.staff_limit ?? 3}</p>
            </div>
            <div className="bg-white/10 rounded-xl p-3">
              <p className="text-brand-200">Premises</p>
              <p className="text-lg font-bold">{sub?.branch_limit ?? 1}</p>
            </div>
            <div className="bg-white/10 rounded-xl p-3">
              <p className="text-brand-200">Expires</p>
              <p className="text-xs font-bold mt-1">{sub?.expires_at ? formatDateTime(sub.expires_at) : '—'}</p>
            </div>
          </div>
          <p className="text-xs text-brand-200/80 pt-2 border-t border-white/10">
            Razorpay live gateway interface is ready in backend config. Active billing currently uses manual UPI verification below.
          </p>
        </Card>

        {/* Manual UPI Payment Form */}
        <Card className="p-6 space-y-4">
          <h2 className="text-base font-bold text-brand-950">Manual UPI Payment Instructions</h2>
          <div className="p-4 rounded-xl bg-brand-50 border border-brand-200 flex items-center justify-between gap-2">
            <div>
              <p className="text-[11px] font-bold uppercase text-brand-700">Payee: {instr.payee_name}</p>
              <p className="text-base font-mono font-bold text-brand-950">{instr.upi_id}</p>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={() => {
                navigator.clipboard.writeText(instr.upi_id);
                toast.success('UPI ID copied!');
              }}
            >
              <Copy className="h-3.5 w-3.5" /> Copy
            </Button>
          </div>

          <form onSubmit={submitPayment} className="space-y-3">
            <Select label="Package / Purchase" value={payForm.product_type} onChange={(e) => setPayForm({ ...payForm, product_type: e.target.value })}>
              <option value="monthly_subscription">Monthly Subscription (₹{data.pricing.monthly_subscription_inr})</option>
              <option value="one_time_website">One-Time Website Package (₹{data.pricing.one_time_website_inr})</option>
              <option value="additional_branch">Additional Licensed Branch (₹{data.pricing.additional_branch_inr})</option>
            </Select>
            <Input label="UPI UTR / Transaction Reference ID *" placeholder="e.g. 436512345678" value={payForm.reference_id} onChange={(e) => setPayForm({ ...payForm, reference_id: e.target.value })} required />
            <Input label="Payer Name / Note" value={payForm.payer_note} onChange={(e) => setPayForm({ ...payForm, payer_note: e.target.value })} />
            <Button type="submit" className="w-full">Submit Payment Reference for Verification</Button>
          </form>
        </Card>
      </div>

      {/* Payment History */}
      <Card className="overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-100"><h3 className="text-sm font-bold text-brand-950">Payment History</h3></div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500">
              <tr><th className="text-left px-5 py-3">Date</th><th className="text-left px-5 py-3">Product</th><th className="text-left px-5 py-3">UTR Reference</th><th className="text-right px-5 py-3">Amount</th><th className="text-left px-5 py-3">Status</th></tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.payments.length === 0 ? <tr><td colSpan={5} className="px-5 py-8 text-center text-slate-400 text-xs">No payment submissions yet.</td></tr> : data.payments.map((p: any) => (
                <tr key={p.id}>
                  <td className="px-5 py-3 text-xs text-slate-500">{formatDateTime(p.created_at)}</td>
                  <td className="px-5 py-3 capitalize">{p.product_type.replace(/_/g, ' ')}</td>
                  <td className="px-5 py-3 font-mono text-xs">{p.reference_id}</td>
                  <td className="px-5 py-3 text-right font-bold tabular-nums">{formatINR(p.amount_inr)}</td>
                  <td className="px-5 py-3"><Badge status={p.status}>{p.status}</Badge></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Support Tickets */}
      <div className="grid lg:grid-cols-2 gap-6">
        <Card className="p-6 space-y-4">
          <h3 className="text-base font-bold text-brand-950 flex items-center gap-2"><LifeBuoy className="h-4 w-4 text-brand-600" /> Contact PharmaWeb Support</h3>
          <form onSubmit={submitTicket} className="space-y-3">
            <Input label="Subject *" value={ticketForm.subject} onChange={(e) => setTicketForm({ ...ticketForm, subject: e.target.value })} required />
            <Textarea label="Message *" rows={3} value={ticketForm.message} onChange={(e) => setTicketForm({ ...ticketForm, message: e.target.value })} required />
            <Button type="submit">Submit Support Ticket</Button>
          </form>
        </Card>
        <Card className="p-6 space-y-3">
          <h3 className="text-base font-bold text-brand-950">My Support Tickets</h3>
          {tickets.length === 0 ? <p className="text-xs text-slate-400">No tickets opened yet.</p> : tickets.map((t) => (
            <div key={t.id} className="p-3.5 rounded-xl border border-slate-200 bg-slate-50 text-xs space-y-1">
              <div className="flex justify-between items-center">
                <strong className="text-slate-900">{t.subject}</strong>
                <Badge status={t.status}>{t.status}</Badge>
              </div>
              <p className="text-slate-600">{t.message}</p>
              {t.admin_reply && <p className="text-brand-800 font-medium pt-1 border-t border-slate-200">Support Reply: {t.admin_reply}</p>}
            </div>
          ))}
        </Card>
      </div>
    </div>
  );
}
