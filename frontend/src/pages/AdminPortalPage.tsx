import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { toast } from 'sonner';
import { Building2, CreditCard, ExternalLink, FileCheck, LifeBuoy, LogOut, ShieldCheck } from 'lucide-react';
import { apiRequest, downloadFile } from '../lib/api';
import { formatDateTime, formatINR } from '../lib/format';
import { useAuth } from '../context/AuthContext';
import { BrandLogo } from '../components/BrandLogo';
import { SeoHead } from '../components/SeoHead';
import { Badge, Button, Card, LoadingState, PageHeader } from '../components/ui';

type TabId = 'overview' | 'tenants' | 'licences' | 'payments' | 'invoices' | 'tickets' | 'audit';

export default function AdminPortalPage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [tab, setTab] = useState<TabId>('overview');
  const [overview, setOverview] = useState<any>(null);
  const [tenants, setTenants] = useState<any[]>([]);
  const [licences, setLicences] = useState<any[]>([]);
  const [payments, setPayments] = useState<any[]>([]);
  const [invoices, setInvoices] = useState<any[]>([]);
  const [tickets, setTickets] = useState<any[]>([]);
  const [logs, setLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  const loadAll = async () => {
    try {
      const [ov, tn, lc, pm, inv, tk, lg] = await Promise.all([
        apiRequest('/admin/overview'),
        apiRequest('/admin/tenants'),
        apiRequest('/admin/licences'),
        apiRequest('/admin/payments'),
        apiRequest('/admin/invoices'),
        apiRequest('/admin/tickets'),
        apiRequest('/admin/audit-logs?limit=80'),
      ]);
      setOverview(ov);
      setTenants(tn);
      setLicences(lc);
      setPayments(pm);
      setInvoices(inv);
      setTickets(tk);
      setLogs(lg);
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const setTenantStatus = async (id: string, status: string) => {
    await apiRequest(`/admin/tenants/${id}/status`, { method: 'PATCH', body: JSON.stringify({ status }) });
    toast.success(`Tenant status set to ${status}.`);
    loadAll();
  };

  const reviewLicence = async (id: string, status: string) => {
    await apiRequest(`/admin/licences/${id}`, { method: 'PATCH', body: JSON.stringify({ verification_status: status, verification_notes: `Reviewed by ${user?.email}` }) });
    toast.success(`Licence marked ${status}.`);
    loadAll();
  };

  const reviewPayment = async (id: string, status: string) => {
    await apiRequest(`/admin/payments/${id}`, { method: 'PATCH', body: JSON.stringify({ status, extend_days: 30, admin_notes: `Verified by ${user?.email}` }) });
    toast.success(`Payment ${status}. Subscription updated.`);
    loadAll();
  };

  const replyTicket = async (id: string) => {
    const reply = window.prompt('Enter support reply:');
    if (!reply) return;
    await apiRequest(`/admin/tickets/${id}`, { method: 'PATCH', body: JSON.stringify({ status: 'resolved', admin_reply: reply }) });
    toast.success('Reply saved & ticket resolved.');
    loadAll();
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <SeoHead title="Admin Portal | PharmaWeb" description="Private PharmaWeb admin portal." path="/admin" noindex />
      <header className="h-16 bg-brand-950 text-white px-4 sm:px-8 flex items-center justify-between sticky top-0 z-30">
        <div className="flex items-center gap-3">
          <BrandLogo dark className="h-8 w-auto" />
          <span className="px-2.5 py-0.5 rounded-full bg-brand-600 text-[10px] font-bold uppercase tracking-wider">Super Admin</span>
        </div>
        <div className="flex items-center gap-3 text-xs">
          <span className="hidden sm:inline text-brand-200">{user?.email}</span>
          <Button variant="outline" size="sm" onClick={() => { logout(); navigate('/login'); }} className="bg-transparent text-white border-white/30 hover:bg-white/10">
            <LogOut className="h-3.5 w-3.5" /> Sign Out
          </Button>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
        <PageHeader title="Platform Super-Admin Portal" subtitle="Manage tenants, verify drug licences, approve manual UPI payments, and monitor PharmaWeb operations." />

        <div className="flex flex-wrap gap-2">
          {[
            { id: 'overview', label: 'Overview', icon: ShieldCheck },
            { id: 'tenants', label: `Pharmacies (${tenants.length})`, icon: Building2 },
            { id: 'licences', label: `Licences (${licences.length})`, icon: FileCheck },
            { id: 'payments', label: `Payments (${payments.length})`, icon: CreditCard },
            { id: 'invoices', label: `Invoices (${invoices.length})`, icon: FileCheck },
            { id: 'tickets', label: `Support (${tickets.length})`, icon: LifeBuoy },
            { id: 'audit', label: 'Audit Logs', icon: ShieldCheck },
          ].map((t) => (
            <button
              key={t.id}
              onClick={() => setTab(t.id as TabId)}
              className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold border transition-colors ${tab === t.id ? 'bg-brand-600 text-white border-brand-600' : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-50'}`}
            >
              <t.icon className="h-3.5 w-3.5" /> {t.label}
            </button>
          ))}
        </div>

        {loading ? (
          <LoadingState />
        ) : tab === 'overview' && overview ? (
          <div className="space-y-6">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              {[
                { label: 'Total Pharmacies', val: overview.kpis.total_pharmacies },
                { label: 'Active Subscriptions', val: overview.kpis.active_subscriptions },
                { label: 'One-Time Website Sales', val: overview.kpis.one_time_website_purchases },
                { label: 'MRR (Active ₹499/mo)', val: formatINR(overview.kpis.mrr_inr) },
                { label: 'Expired Subscriptions', val: overview.kpis.expired_subscriptions },
                { label: 'Pending UPI Payments', val: overview.kpis.pending_payments },
                { label: 'Pending Licence Reviews', val: overview.kpis.pending_licences },
                { label: 'Open Support Tickets', val: overview.kpis.open_tickets },
              ].map((c) => (
                <Card key={c.label} className="p-5">
                  <p className="text-xs text-slate-500 font-medium">{c.label}</p>
                  <p className="text-2xl font-extrabold text-brand-950 tabular-nums mt-1">{c.val}</p>
                </Card>
              ))}
            </div>
          </div>
        ) : tab === 'tenants' ? (
          <Card className="overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                  <tr><th className="text-left p-4">Pharmacy</th><th className="text-left p-4">Owner</th><th className="text-left p-4">Plan / Sub</th><th className="text-left p-4">Website</th><th className="text-left p-4">Status</th><th className="text-right p-4">Actions</th></tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {tenants.map((t) => (
                    <tr key={t.id}>
                      <td className="p-4"><div className="font-bold text-brand-950">{t.name}</div><div className="text-xs text-slate-500">{t.city} {t.state}</div></td>
                      <td className="p-4 text-xs"><div>{t.owner_name}</div><div className="text-slate-500">{t.email}</div></td>
                      <td className="p-4 text-xs"><Badge status={t.subscription?.status || 'trial'}>{t.subscription?.status || 'none'}</Badge><div className="text-slate-500 mt-1">{t.plan_type.replace(/_/g, ' ')}</div></td>
                      <td className="p-4 text-xs">{t.website_slug ? <Link to={`/p/${t.website_slug}`} target="_blank" className="text-brand-700 font-medium inline-flex items-center gap-1 hover:underline">/p/{t.website_slug} <ExternalLink className="h-3 w-3" /></Link> : '—'}</td>
                      <td className="p-4"><Badge status={t.status}>{t.status}</Badge></td>
                      <td className="p-4 text-right space-x-2">
                        {t.status !== 'active' && <Button size="sm" onClick={() => setTenantStatus(t.id, 'active')}>Activate</Button>}
                        {t.status !== 'suspended' && <Button size="sm" variant="danger" onClick={() => setTenantStatus(t.id, 'suspended')}>Suspend</Button>}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        ) : tab === 'licences' ? (
          <Card className="overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                  <tr><th className="text-left p-4">Pharmacy</th><th className="text-left p-4">Licence No</th><th className="text-left p-4">Holder</th><th className="text-left p-4">Status</th><th className="text-right p-4">Review</th></tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {licences.map((l) => (
                    <tr key={l.id}>
                      <td className="p-4 font-semibold">{l.company_name}</td>
                      <td className="p-4 font-mono text-xs">{l.licence_number}</td>
                      <td className="p-4 text-xs">{l.holder_name}</td>
                      <td className="p-4"><Badge status={l.verification_status}>{l.verification_status}</Badge></td>
                      <td className="p-4 text-right space-x-1 whitespace-nowrap">
                        {l.has_document && <Button size="sm" variant="outline" onClick={() => downloadFile(`/admin/licences/${l.id}/document`, l.document_filename || 'doc')}>Doc</Button>}
                        <Button size="sm" onClick={() => reviewLicence(l.id, 'verified')}>Verify</Button>
                        <Button size="sm" variant="danger" onClick={() => reviewLicence(l.id, 'rejected')}>Reject</Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        ) : tab === 'payments' ? (
          <Card className="overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                  <tr><th className="text-left p-4">Pharmacy</th><th className="text-left p-4">Product</th><th className="text-left p-4">UTR Ref</th><th className="text-right p-4">Amount</th><th className="text-left p-4">Status</th><th className="text-right p-4">Action</th></tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {payments.map((p) => (
                    <tr key={p.id}>
                      <td className="p-4 font-semibold">{p.company_name}</td>
                      <td className="p-4 text-xs capitalize">{p.product_type.replace(/_/g, ' ')}</td>
                      <td className="p-4 font-mono text-xs">{p.reference_id}</td>
                      <td className="p-4 text-right font-bold tabular-nums">{formatINR(p.amount_inr)}</td>
                      <td className="p-4"><Badge status={p.payment_state === 'PAYMENT_VERIFIED' ? 'active' : p.payment_state === 'PAYMENT_PENDING' ? 'pending' : 'expired'}>{(p.payment_state || p.status).replace(/_/g, ' ')}</Badge></td>
                      <td className="p-4 text-right space-x-1 whitespace-nowrap">
                        {p.status === 'pending' && (
                          <>
                            <Button size="sm" onClick={() => reviewPayment(p.id, 'verified')}>Verify</Button>
                            <Button size="sm" variant="danger" onClick={() => reviewPayment(p.id, 'rejected')}>Reject</Button>
                          </>
                        )}
                        {p.payment_state === 'PAYMENT_VERIFIED' && (
                          <Button size="sm" variant="danger" onClick={() => reviewPayment(p.id, 'refunded')}>Refund</Button>
                        )}
                        {p.payment_state === 'PAYMENT_VERIFIED' && p.invoice_status !== 'generated' && (
                          <Button size="sm" variant="outline" onClick={async () => { await apiRequest(`/admin/payments/${p.id}/retry-invoice`, { method: 'POST' }); toast.success('Invoice generated.'); loadAll(); }}>Retry Inv</Button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        ) : tab === 'invoices' ? (
          <Card className="overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                  <tr><th className="text-left p-4">Invoice No</th><th className="text-left p-4">Pharmacy</th><th className="text-left p-4">Ref / Payment ID</th><th className="text-right p-4">Total</th><th className="text-left p-4">Status</th><th className="text-right p-4">PDF</th></tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {invoices.length === 0 ? (
                    <tr><td colSpan={6} className="p-8 text-center text-slate-400 text-xs">No SaaS invoices generated yet.</td></tr>
                  ) : invoices.map((inv) => (
                    <tr key={inv.id}>
                      <td className="p-4 font-mono text-xs font-semibold">{inv.invoice_number}</td>
                      <td className="p-4 text-xs"><div className="font-semibold">{inv.buyer_name}</div><div className="text-slate-500">{inv.buyer_state}</div></td>
                      <td className="p-4 font-mono text-xs">{inv.razorpay_payment_id || inv.payment_reference}</td>
                      <td className="p-4 text-right font-bold tabular-nums">{formatINR(inv.total_amount)}</td>
                      <td className="p-4"><Badge status={inv.payment_status === 'PAID' ? 'active' : 'expired'}>{inv.payment_status}</Badge></td>
                      <td className="p-4 text-right">
                        <Button size="sm" variant="outline" onClick={() => downloadFile(`/admin/invoices/${inv.id}/pdf`, `${inv.invoice_number}.pdf`)}>PDF</Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        ) : tab === 'tickets' ? (
          <Card className="p-6 space-y-3">
            {tickets.length === 0 ? <p className="text-sm text-slate-400">No support tickets.</p> : tickets.map((t) => (
              <div key={t.id} className="p-4 rounded-xl border border-slate-200 bg-white flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2"><strong className="text-sm">{t.subject}</strong><Badge status={t.status}>{t.status}</Badge></div>
                  <p className="text-xs text-slate-500">{t.company_name} • {formatDateTime(t.created_at)}</p>
                  <p className="text-sm text-slate-700 mt-1">{t.message}</p>
                  {t.admin_reply && <p className="text-xs text-brand-700 mt-1 font-medium">Reply: {t.admin_reply}</p>}
                </div>
                {t.status !== 'resolved' && <Button size="sm" onClick={() => replyTicket(t.id)}>Reply &amp; Resolve</Button>}
              </div>
            ))}
          </Card>
        ) : (
          <Card className="overflow-hidden">
            <div className="overflow-x-auto max-h-[600px]">
              <table className="w-full text-xs">
                <thead className="bg-slate-50 uppercase text-slate-500">
                  <tr><th className="text-left p-3">Time</th><th className="text-left p-3">Actor</th><th className="text-left p-3">Role</th><th className="text-left p-3">Action</th><th className="text-left p-3">Entity</th></tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {logs.map((l) => (
                    <tr key={l.id}>
                      <td className="p-3 text-slate-500">{formatDateTime(l.created_at)}</td>
                      <td className="p-3 font-medium">{l.actor_email}</td>
                      <td className="p-3">{l.actor_role}</td>
                      <td className="p-3 font-mono text-brand-800">{l.action}</td>
                      <td className="p-3 text-slate-500">{l.entity_type}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        )}
      </main>
    </div>
  );
}
