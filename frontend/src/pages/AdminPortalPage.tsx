import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { toast } from 'sonner';
import {
  Building2,
  CreditCard,
  Download,
  ExternalLink,
  Eye,
  FileCheck,
  Layers,
  LifeBuoy,
  LogOut,
  RefreshCw,
  Search,
  Settings,
  ShieldCheck,
  Users,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { apiRequest, downloadFile } from '../lib/api';
import { formatDate, formatDateTime, formatINR } from '../lib/format';
import { useAuth } from '../context/AuthContext';
import { BrandLogo } from '../components/BrandLogo';
import { SeoHead } from '../components/SeoHead';
import { Badge, Button, Card, Input, LoadingState, Modal, PageHeader, Select, Textarea } from '../components/ui';
import { AdminAuditTab, AdminSettingsTab, AdminSupportTab, AdminUsersTab } from './admin/AdminExtraTabs';

type TabId =
  | 'overview'
  | 'tenants'
  | 'subscriptions'
  | 'licences'
  | 'payments'
  | 'invoices'
  | 'users'
  | 'tickets'
  | 'settings'
  | 'audit';

export default function AdminPortalPage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [tab, setTab] = useState<TabId>('overview');
  const [periodDays, setPeriodDays] = useState<number>(30);
  const [loading, setLoading] = useState(true);

  const [overview, setOverview] = useState<any>(null);
  const [tenants, setTenants] = useState<any[]>([]);
  const [tenantSearch, setTenantSearch] = useState('');
  const [tenantStatusFilter, setTenantStatusFilter] = useState('');
  const [tenantPlanFilter, setTenantPlanFilter] = useState('');
  const [tenantDetail, setTenantDetail] = useState<any | null>(null);
  const [tenantEditForm, setTenantEditForm] = useState({ name: '', owner_name: '', phone: '', state: '', gstin: '', notes: '', reason: '' });

  const [subscriptions, setSubscriptions] = useState<any[]>([]);
  const [subPlanFilter, setSubPlanFilter] = useState('');
  const [subStatusFilter, setSubStatusFilter] = useState('');
  const [editingSub, setEditingSub] = useState<any | null>(null);
  const [subForm, setSubForm] = useState({ product_type: '', status: '', staff_limit: 3, branch_limit: 1, extend_days: '', notes: '', reason: '' });

  const [licences, setLicences] = useState<any[]>([]);
  const [payments, setPayments] = useState<any[]>([]);
  const [paymentStateFilter, setPaymentStateFilter] = useState('');
  const [refundTarget, setRefundTarget] = useState<any | null>(null);
  const [refundReason, setRefundReason] = useState('');

  const [invoices, setInvoices] = useState<any[]>([]);
  const [users, setUsers] = useState<any[]>([]);
  const [userSearch, setUserSearch] = useState('');
  const [userRoleFilter, setUserRoleFilter] = useState('');

  const [tickets, setTickets] = useState<any[]>([]);
  const [ticketStatusFilter, setTicketStatusFilter] = useState('');
  const [ticketPriorityFilter, setTicketPriorityFilter] = useState('');

  const [settingsData, setSettingsData] = useState<Record<string, any>>({});
  const [logs, setLogs] = useState<any[]>([]);
  const [auditActionFilter, setAuditActionFilter] = useState('');

  const loadAll = async (daysOverride?: number) => {
    const d = daysOverride ?? periodDays;
    try {
      const [ov, tn, sb, lc, pm, inv, us, tk, st, lg] = await Promise.all([
        apiRequest(`/admin/overview?days=${d}`),
        apiRequest(`/admin/tenants?search=${encodeURIComponent(tenantSearch)}&status_filter=${encodeURIComponent(tenantStatusFilter)}&plan_filter=${encodeURIComponent(tenantPlanFilter)}`),
        apiRequest(`/admin/subscriptions?plan=${encodeURIComponent(subPlanFilter)}&status_filter=${encodeURIComponent(subStatusFilter)}`),
        apiRequest('/admin/licences'),
        apiRequest(`/admin/payments?state=${encodeURIComponent(paymentStateFilter)}`),
        apiRequest('/admin/invoices'),
        apiRequest(`/admin/users?search=${encodeURIComponent(userSearch)}&role=${encodeURIComponent(userRoleFilter)}`),
        apiRequest(`/admin/tickets?status_filter=${encodeURIComponent(ticketStatusFilter)}&priority=${encodeURIComponent(ticketPriorityFilter)}`),
        apiRequest('/admin/settings'),
        apiRequest(`/admin/audit-logs?action=${encodeURIComponent(auditActionFilter)}&limit=100`),
      ]);
      setOverview(ov);
      setTenants(tn);
      setSubscriptions(sb);
      setLicences(lc);
      setPayments(pm);
      setInvoices(inv);
      setUsers(us);
      setTickets(tk);
      setSettingsData(st);
      setLogs(lg);
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleSignOut = async () => {
    await logout();
    navigate('/login');
  };

  const openTenantDetail = async (id: string) => {
    try {
      const detail = await apiRequest(`/admin/tenants/${id}`);
      setTenantDetail(detail);
      setTenantEditForm({
        name: detail.company.name || '',
        owner_name: detail.company.owner_name || '',
        phone: detail.company.phone || '',
        state: detail.company.state || '',
        gstin: detail.company.gstin || '',
        notes: detail.company.notes || '',
        reason: '',
      });
    } catch (e: any) {
      toast.error(e.message);
    }
  };

  const saveTenantEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!tenantDetail) return;
    try {
      await apiRequest(`/admin/tenants/${tenantDetail.company.id}`, {
        method: 'PATCH',
        body: JSON.stringify({ ...tenantEditForm, reason: tenantEditForm.reason || 'Admin edit' }),
      });
      toast.success('Pharmacy updated.');
      setTenantDetail(null);
      loadAll();
    } catch (err: any) {
      toast.error(err.message);
    }
  };

  const setTenantStatus = async (id: string, status: string) => {
    if (status === 'suspended' || status === 'rejected') {
      if (!window.confirm(`Are you sure you want to mark this pharmacy as ${status}?`)) return;
    }
    try {
      await apiRequest(`/admin/tenants/${id}/status`, { method: 'PATCH', body: JSON.stringify({ status, notes: `Set to ${status} by ${user?.email}` }) });
      toast.success(`Pharmacy status updated to ${status}.`);
      loadAll();
    } catch (e: any) {
      toast.error(e.message);
    }
  };

  const openSubEdit = (s: any) => {
    setEditingSub(s);
    setSubForm({
      product_type: s.product_type,
      status: s.status,
      staff_limit: s.staff_limit,
      branch_limit: s.branch_limit,
      extend_days: '',
      notes: s.notes || '',
      reason: '',
    });
  };

  const saveSubEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingSub) return;
    if (subForm.reason.trim().length < 3) {
      toast.error('Please enter an audit reason (min 3 characters).');
      return;
    }
    try {
      const payload: any = {
        product_type: subForm.product_type,
        status: subForm.status,
        staff_limit: Number(subForm.staff_limit),
        branch_limit: Number(subForm.branch_limit),
        notes: subForm.notes,
        reason: subForm.reason.trim(),
      };
      if (subForm.extend_days) payload.extend_days = Number(subForm.extend_days);
      await apiRequest(`/admin/subscriptions/${editingSub.id}`, {
        method: 'PATCH',
        body: JSON.stringify(payload),
      });
      toast.success('Subscription updated and audited.');
      setEditingSub(null);
      loadAll();
    } catch (err: any) {
      toast.error(err.message);
    }
  };

  const reviewLicence = async (id: string, status: string) => {
    if (status === 'rejected' && !window.confirm('Reject this drug licence document?')) return;
    try {
      await apiRequest(`/admin/licences/${id}`, {
        method: 'PATCH',
        body: JSON.stringify({ verification_status: status, verification_notes: `Reviewed by ${user?.email}` }),
      });
      toast.success(`Licence marked ${status}.`);
      loadAll();
    } catch (e: any) {
      toast.error(e.message);
    }
  };

  const reviewPayment = async (p: any, status: string) => {
    if (status === 'rejected' && !window.confirm('Reject this payment?')) return;
    let admin_notes = `Reviewed by ${user?.email}`;
    let override_verified_evidence = false;
    if (status === 'verified' && p.provider === 'razorpay' && !p.razorpay_payment_id) {
      const evidence = window.prompt('This is an online Razorpay order without a captured payment ID. Enter verified reconciliation evidence (or Cancel):');
      if (!evidence || evidence.trim().length < 5) return;
      admin_notes = evidence.trim();
      override_verified_evidence = true;
    }
    try {
      await apiRequest(`/admin/payments/${p.id}`, {
        method: 'PATCH',
        body: JSON.stringify({ status, extend_days: 30, admin_notes, override_verified_evidence }),
      });
      toast.success(`Payment ${status}.`);
      loadAll();
    } catch (e: any) {
      toast.error(e.message);
    }
  };

  const handleRefund = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!refundTarget || refundReason.trim().length < 3) {
      toast.error('Please enter a refund reason (min 3 characters).');
      return;
    }
    try {
      await apiRequest(`/admin/payments/${refundTarget.id}/refund`, {
        method: 'POST',
        body: JSON.stringify({ reason: refundReason.trim() }),
      });
      toast.success('Refund processed and access revoked.');
      setRefundTarget(null);
      setRefundReason('');
      loadAll();
    } catch (err: any) {
      toast.error(err.message);
    }
  };

  const tabs: { id: TabId; label: string; icon: any }[] = [
    { id: 'overview', label: 'Overview', icon: ShieldCheck },
    { id: 'tenants', label: `Pharmacies (${tenants.length})`, icon: Building2 },
    { id: 'subscriptions', label: `Subscriptions (${subscriptions.length})`, icon: Layers },
    { id: 'licences', label: `Licences (${licences.length})`, icon: FileCheck },
    { id: 'payments', label: `Payments (${payments.length})`, icon: CreditCard },
    { id: 'invoices', label: `Invoices (${invoices.length})`, icon: FileCheck },
    { id: 'users', label: `Users (${users.length})`, icon: Users },
    { id: 'tickets', label: `Support (${tickets.length})`, icon: LifeBuoy },
    { id: 'settings', label: 'Settings', icon: Settings },
    { id: 'audit', label: 'Audit Logs', icon: ShieldCheck },
  ];

  return (
    <div className="min-h-screen bg-slate-50">
      <SeoHead title="Admin Portal | PharmaWeb" description="Private PharmaWeb admin portal." path="/admin" noindex />
      <header className="h-16 bg-brand-950 text-white px-4 sm:px-8 flex items-center justify-between sticky top-0 z-30">
        <div className="flex items-center gap-3">
          <BrandLogo dark className="h-7 w-auto" />
          <span className="px-2.5 py-0.5 rounded-full bg-brand-600 text-[10px] font-bold uppercase tracking-wider">Super Admin</span>
        </div>
        <div className="flex items-center gap-3 text-xs">
          <Button variant="outline" size="sm" onClick={() => loadAll()} className="bg-transparent text-white border-white/30 hover:bg-white/10">
            <RefreshCw className="h-3.5 w-3.5" /> Refresh
          </Button>
          <span className="hidden sm:inline text-brand-200">{user?.email}</span>
          <Button variant="outline" size="sm" onClick={handleSignOut} className="bg-transparent text-white border-white/30 hover:bg-white/10">
            <LogOut className="h-3.5 w-3.5" /> Sign Out
          </Button>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
        <PageHeader
          title="Platform Super-Admin Portal"
          subtitle="Live database-driven management for pharmacies, subscriptions, payments, SaaS invoices, users, support, settings, and immutable audit logs."
        />

        <div className="flex flex-wrap gap-2">
          {tabs.map((t) => (
            <button
              key={t.id}
              onClick={() => setTab(t.id)}
              className={`inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold border transition-colors ${tab === t.id ? 'bg-brand-600 text-white border-brand-600' : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-50'}`}
            >
              <t.icon className="h-3.5 w-3.5" /> {t.label}
            </button>
          ))}
        </div>

        {loading ? (
          <LoadingState message="Loading live platform data..." />
        ) : tab === 'overview' && overview ? (
          <div className="space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <p className="text-xs text-slate-500">All figures are computed live from the database.</p>
              <div className="flex items-center gap-2">
                {[7, 30, 90, 365].map((d) => (
                  <Button
                    key={d}
                    size="sm"
                    variant={periodDays === d ? 'primary' : 'outline'}
                    onClick={() => { setPeriodDays(d); loadAll(d); }}
                  >
                    {d === 365 ? '1Y' : `${d}D`}
                  </Button>
                ))}
              </div>
            </div>

            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              {[
                { label: 'Total Pharmacies', val: overview.kpis.total_pharmacies },
                { label: 'Active Pharmacies', val: overview.kpis.active_pharmacies },
                { label: 'Pending Approval', val: overview.kpis.pending_approval_pharmacies },
                { label: 'Suspended Pharmacies', val: overview.kpis.suspended_pharmacies },
                { label: 'Active Subscriptions', val: overview.kpis.active_subscriptions },
                { label: 'Expired Subscriptions', val: overview.kpis.expired_subscriptions },
                { label: 'One-Time Sales', val: overview.kpis.one_time_website_purchases },
                { label: 'Conversion Rate', val: `${overview.kpis.conversion_rate_percent}%` },
                { label: 'MRR (Verified)', val: formatINR(overview.kpis.mrr_inr) },
                { label: 'Total Collection', val: formatINR(overview.kpis.total_collection_inr) },
                { label: 'Pending Payments', val: overview.kpis.pending_payments },
                { label: 'Failed Payments', val: overview.kpis.failed_payments },
                { label: 'Refunds', val: overview.kpis.refunded_payments },
                { label: `New Registrations (${periodDays}d)`, val: overview.kpis.new_registrations },
                { label: 'Pending Licences', val: overview.kpis.pending_licences },
                { label: 'Open Support Tickets', val: overview.kpis.open_tickets },
              ].map((c) => (
                <Card key={c.label} className="p-4">
                  <p className="text-[11px] text-slate-500 font-medium">{c.label}</p>
                  <p className="text-xl font-extrabold text-brand-950 tabular-nums mt-1">{c.val}</p>
                </Card>
              ))}
            </div>

            <div className="grid lg:grid-cols-2 gap-6">
              <Card className="p-5">
                <h3 className="text-sm font-bold text-slate-900 mb-3">Verified Revenue Trend</h3>
                <div className="h-56">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={overview.trend || []}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip formatter={(val: any) => formatINR(Number(val))} />
                      <Area type="monotone" dataKey="revenue" stroke="#059669" fill="#d1fae5" strokeWidth={2} />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              </Card>
              <Card className="p-5">
                <h3 className="text-sm font-bold text-slate-900 mb-3">Daily Pharmacy Registrations</h3>
                <div className="h-56">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={overview.trend || []}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="registrations" fill="#065f46" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </Card>
            </div>
          </div>
        ) : tab === 'tenants' ? (
          <div className="space-y-4">
            <Card className="p-4 flex flex-col sm:flex-row gap-3 items-stretch sm:items-end">
              <div className="flex-1">
                <Input label="Search pharmacies" placeholder="Name, owner, email, state..." value={tenantSearch} onChange={(e) => setTenantSearch(e.target.value)} />
              </div>
              <div className="w-full sm:w-48">
                <Select label="Package" value={tenantPlanFilter} onChange={(e) => setTenantPlanFilter(e.target.value)}>
                  <option value="">All Packages</option>
                  <option value="one_time_website">One-Time Package</option>
                  <option value="monthly_subscription">Subscription</option>
                </Select>
              </div>
              <div className="w-full sm:w-44">
                <Select label="Status" value={tenantStatusFilter} onChange={(e) => setTenantStatusFilter(e.target.value)}>
                  <option value="">All Statuses</option>
                  <option value="active">Active</option>
                  <option value="pending_approval">Pending Approval</option>
                  <option value="suspended">Suspended</option>
                  <option value="rejected">Rejected</option>
                </Select>
              </div>
              <Button variant="outline" onClick={() => loadAll()}><Search className="h-3.5 w-3.5" /> Filter</Button>
            </Card>
            <Card className="overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                    <tr>
                      <th className="text-left p-4">Pharmacy</th>
                      <th className="text-left p-4">Owner Details</th>
                      <th className="text-left p-4">Package</th>
                      <th className="text-left p-4">Payment</th>
                      <th className="text-left p-4">Created / Last Login</th>
                      <th className="text-left p-4">Status</th>
                      <th className="text-right p-4">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {tenants.map((t) => (
                      <tr key={t.id}>
                        <td className="p-4">
                          <div className="flex items-center gap-1.5 flex-wrap">
                            <span className="font-bold text-brand-950">{t.name}</span>
                            {t.is_demo && (
                              <span className="px-1.5 py-0.5 rounded bg-slate-200 text-slate-700 text-[10px] font-bold uppercase tracking-wider">
                                Demo
                              </span>
                            )}
                          </div>
                          <div className="text-xs text-slate-500">{t.city} {t.state} • {t.licence_count} licence(s)</div>
                          {t.website_slug && (
                            <Link to={`/p/${t.website_slug}`} target="_blank" className="text-[11px] text-brand-700 font-medium inline-flex items-center gap-1 hover:underline mt-0.5">
                              /p/{t.website_slug} <ExternalLink className="h-3 w-3" />
                            </Link>
                          )}
                        </td>
                        <td className="p-4 text-xs">
                          <div className="font-medium text-slate-900">{t.owner_name}</div>
                          <div className="text-slate-500">{t.email}</div>
                          {t.phone && <div className="text-slate-500">{t.phone}</div>}
                        </td>
                        <td className="p-4 text-xs">
                          {t.plan_type === 'one_time_website' ? (
                            <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-teal-50 text-teal-800 border border-teal-200">
                              One-Time Package
                            </span>
                          ) : (
                            <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
                              Subscription
                            </span>
                          )}
                        </td>
                        <td className="p-4 text-xs">
                          <Badge status={t.subscription?.payment_state === 'PAYMENT_VERIFIED' ? 'active' : 'pending'}>
                            {t.payment_status_label || (t.subscription?.payment_state || 'UNPAID').replace(/_/g, ' ')}
                          </Badge>
                        </td>
                        <td className="p-4 text-xs text-slate-600 whitespace-nowrap">
                          <div><span className="text-slate-400">Created:</span> {formatDate(t.created_at)}</div>
                          <div className="mt-0.5"><span className="text-slate-400">Last login:</span> {formatDateTime(t.last_login_at)}</div>
                        </td>
                        <td className="p-4"><Badge status={t.status}>{t.status.replace(/_/g, ' ')}</Badge></td>
                        <td className="p-4 text-right space-x-1 whitespace-nowrap">
                          <Button size="sm" variant="outline" onClick={() => openTenantDetail(t.id)}><Eye className="h-3.5 w-3.5" /> Details</Button>
                          {t.status !== 'active' && <Button size="sm" onClick={() => setTenantStatus(t.id, 'active')}>Approve</Button>}
                          {t.status !== 'suspended' && <Button size="sm" variant="danger" onClick={() => setTenantStatus(t.id, 'suspended')}>Suspend</Button>}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          </div>
        ) : tab === 'subscriptions' ? (
          <div className="space-y-4">
            <Card className="p-4 flex flex-col sm:flex-row gap-3 items-stretch sm:items-end">
              <div className="w-full sm:w-56">
                <Select label="Plan" value={subPlanFilter} onChange={(e) => setSubPlanFilter(e.target.value)}>
                  <option value="">All Plans</option>
                  <option value="one_time_website">One-Time Package</option>
                  <option value="monthly_subscription">Monthly Subscription</option>
                </Select>
              </div>
              <div className="w-full sm:w-48">
                <Select label="Status" value={subStatusFilter} onChange={(e) => setSubStatusFilter(e.target.value)}>
                  <option value="">All Statuses</option>
                  <option value="active">Active</option>
                  <option value="pending_payment">Pending Payment</option>
                  <option value="expired">Expired</option>
                  <option value="cancelled">Cancelled</option>
                  <option value="suspended">Suspended</option>
                </Select>
              </div>
              <Button variant="outline" onClick={() => loadAll()}>Apply</Button>
            </Card>
            <Card className="overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                    <tr>
                      <th className="text-left p-4">Pharmacy</th>
                      <th className="text-left p-4">Plan</th>
                      <th className="text-left p-4">State</th>
                      <th className="text-left p-4">Limits</th>
                      <th className="text-left p-4">Expiry</th>
                      <th className="text-right p-4">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {subscriptions.map((s) => (
                      <tr key={s.id}>
                        <td className="p-4 font-semibold">{s.company_name}</td>
                        <td className="p-4 text-xs capitalize">{s.product_type.replace(/_/g, ' ')}</td>
                        <td className="p-4 text-xs">
                          <Badge status={s.status === 'active' && s.payment_state === 'PAYMENT_VERIFIED' ? 'active' : 'pending'}>{s.status}</Badge>
                          <div className="text-[11px] text-slate-500 mt-1">{s.payment_state}</div>
                        </td>
                        <td className="p-4 text-xs text-slate-600">{s.staff_limit} staff / {s.branch_limit} branch</td>
                        <td className="p-4 text-xs text-slate-500">{s.expires_at ? formatDate(s.expires_at) : '—'}</td>
                        <td className="p-4 text-right">
                          <Button size="sm" variant="outline" onClick={() => openSubEdit(s)}>Manage</Button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          </div>
        ) : tab === 'licences' ? (
          <Card className="overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                  <tr>
                    <th className="text-left p-4">Pharmacy</th>
                    <th className="text-left p-4">Licence No</th>
                    <th className="text-left p-4">Holder</th>
                    <th className="text-left p-4">Valid Until</th>
                    <th className="text-left p-4">Status</th>
                    <th className="text-right p-4">Review</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {licences.map((l) => (
                    <tr key={l.id}>
                      <td className="p-4 font-semibold">{l.company_name}</td>
                      <td className="p-4 font-mono text-xs">{l.licence_number}</td>
                      <td className="p-4 text-xs">{l.holder_name}</td>
                      <td className="p-4 text-xs text-slate-500">{l.valid_until ? formatDate(l.valid_until) : '—'}</td>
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
          <div className="space-y-4">
            <Card className="p-4 flex flex-wrap items-end justify-between gap-3">
              <div className="flex items-end gap-3">
                <div className="w-56">
                  <Select label="Payment State" value={paymentStateFilter} onChange={(e) => setPaymentStateFilter(e.target.value)}>
                    <option value="">All States</option>
                    <option value="PAYMENT_VERIFIED">PAYMENT_VERIFIED</option>
                    <option value="PAYMENT_PENDING">PAYMENT_PENDING</option>
                    <option value="PAYMENT_FAILED">PAYMENT_FAILED</option>
                    <option value="PAYMENT_REVIEW_REQUIRED">PAYMENT_REVIEW_REQUIRED</option>
                    <option value="REFUNDED">REFUNDED</option>
                  </Select>
                </div>
                <Button variant="outline" onClick={() => loadAll()}>Apply</Button>
              </div>
              <Button variant="outline" size="sm" onClick={() => downloadFile('/admin/payments/export', 'pharmaweb-payments.csv')}>
                <Download className="h-3.5 w-3.5" /> Export CSV
              </Button>
            </Card>
            <Card className="overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                    <tr>
                      <th className="text-left p-4">Pharmacy</th>
                      <th className="text-left p-4">Provider / Product</th>
                      <th className="text-left p-4">Ref / Razorpay ID</th>
                      <th className="text-right p-4">Amount</th>
                      <th className="text-left p-4">State</th>
                      <th className="text-right p-4">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {payments.map((p) => (
                      <tr key={p.id}>
                        <td className="p-4 font-semibold">{p.company_name}</td>
                        <td className="p-4 text-xs">
                          <div className="uppercase font-semibold text-slate-700">{p.provider}</div>
                          <div className="text-slate-500 capitalize">{p.product_type.replace(/_/g, ' ')}</div>
                        </td>
                        <td className="p-4 font-mono text-xs">{p.razorpay_payment_id || p.razorpay_order_id || p.reference_id}</td>
                        <td className="p-4 text-right font-bold tabular-nums">{formatINR(p.amount_inr)}</td>
                        <td className="p-4">
                          <Badge status={p.payment_state === 'PAYMENT_VERIFIED' ? 'active' : p.payment_state === 'PAYMENT_PENDING' ? 'pending' : 'expired'}>
                            {(p.payment_state || p.status).replace(/_/g, ' ')}
                          </Badge>
                        </td>
                        <td className="p-4 text-right space-x-1 whitespace-nowrap">
                          {p.status === 'pending' && (
                            <>
                              <Button size="sm" onClick={() => reviewPayment(p, 'verified')}>Verify</Button>
                              <Button size="sm" variant="danger" onClick={() => reviewPayment(p, 'rejected')}>Reject</Button>
                            </>
                          )}
                          {p.payment_state === 'PAYMENT_VERIFIED' && p.provider !== 'demo' && (
                            <Button size="sm" variant="danger" onClick={() => { setRefundTarget(p); setRefundReason(''); }}>Refund</Button>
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
          </div>
        ) : tab === 'invoices' ? (
          <Card className="overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                  <tr>
                    <th className="text-left p-4">Invoice No</th>
                    <th className="text-left p-4">Pharmacy</th>
                    <th className="text-left p-4">Tax Mode</th>
                    <th className="text-left p-4">Ref / Payment ID</th>
                    <th className="text-right p-4">Total</th>
                    <th className="text-left p-4">Status</th>
                    <th className="text-right p-4">PDF</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {invoices.length === 0 ? (
                    <tr><td colSpan={7} className="p-8 text-center text-slate-400 text-xs">No PharmaWeb SaaS invoices generated yet.</td></tr>
                  ) : invoices.map((inv) => (
                    <tr key={inv.id}>
                      <td className="p-4 font-mono text-xs font-semibold">{inv.invoice_number}</td>
                      <td className="p-4 text-xs"><div className="font-semibold">{inv.buyer_name}</div><div className="text-slate-500">{inv.buyer_state}</div></td>
                      <td className="p-4 text-xs uppercase text-slate-600">{inv.tax_mode}</td>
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
        ) : tab === 'users' ? (
          <AdminUsersTab
            users={users}
            onReload={() => loadAll()}
            search={userSearch}
            setSearch={setUserSearch}
            roleFilter={userRoleFilter}
            setRoleFilter={setUserRoleFilter}
          />
        ) : tab === 'tickets' ? (
          <AdminSupportTab
            tickets={tickets}
            onReload={() => loadAll()}
            statusFilter={ticketStatusFilter}
            setStatusFilter={setTicketStatusFilter}
            priorityFilter={ticketPriorityFilter}
            setPriorityFilter={setTicketPriorityFilter}
          />
        ) : tab === 'settings' ? (
          <AdminSettingsTab settings={settingsData} onReload={() => loadAll()} />
        ) : (
          <AdminAuditTab
            logs={logs}
            actionFilter={auditActionFilter}
            setActionFilter={setAuditActionFilter}
            onReload={() => loadAll()}
          />
        )}
      </main>

      {/* Pharmacy Detail & Edit Modal */}
      <Modal open={!!tenantDetail} onClose={() => setTenantDetail(null)} title={tenantDetail?.company?.name || 'Pharmacy Detail'} size="lg">
        {tenantDetail && (
          <div className="space-y-6">
            <form onSubmit={saveTenantEdit} className="space-y-3">
              <div className="grid sm:grid-cols-2 gap-3">
                <Input label="Pharmacy Name" value={tenantEditForm.name} onChange={(e) => setTenantEditForm({ ...tenantEditForm, name: e.target.value })} />
                <Input label="Owner Name" value={tenantEditForm.owner_name} onChange={(e) => setTenantEditForm({ ...tenantEditForm, owner_name: e.target.value })} />
                <Input label="Phone" value={tenantEditForm.phone} onChange={(e) => setTenantEditForm({ ...tenantEditForm, phone: e.target.value })} />
                <Input label="State" value={tenantEditForm.state} onChange={(e) => setTenantEditForm({ ...tenantEditForm, state: e.target.value })} />
                <Input label="GSTIN" value={tenantEditForm.gstin} onChange={(e) => setTenantEditForm({ ...tenantEditForm, gstin: e.target.value })} />
                <Input label="Audit Reason" placeholder="Reason for update" value={tenantEditForm.reason} onChange={(e) => setTenantEditForm({ ...tenantEditForm, reason: e.target.value })} />
              </div>
              <Textarea label="Internal Admin Notes" rows={2} value={tenantEditForm.notes} onChange={(e) => setTenantEditForm({ ...tenantEditForm, notes: e.target.value })} />
              <div className="flex justify-end"><Button type="submit" size="sm">Save Pharmacy Details</Button></div>
            </form>
            <div className="grid sm:grid-cols-2 gap-4 text-xs">
              <div className="p-3 rounded-xl bg-slate-50 border border-slate-200">
                <p className="font-bold text-slate-800 mb-1">Branches ({tenantDetail.branches.length})</p>
                {tenantDetail.branches.map((b: any) => <div key={b.id}>{b.name} — {b.city}, {b.state}</div>)}
              </div>
              <div className="p-3 rounded-xl bg-slate-50 border border-slate-200">
                <p className="font-bold text-slate-800 mb-1">Users ({tenantDetail.users.length})</p>
                {tenantDetail.users.map((u: any) => <div key={u.id}>{u.full_name} ({u.role_name}) — {u.email}</div>)}
              </div>
              <div className="p-3 rounded-xl bg-slate-50 border border-slate-200">
                <p className="font-bold text-slate-800 mb-1">Licences ({tenantDetail.licences.length})</p>
                {tenantDetail.licences.map((l: any) => <div key={l.id}>{l.licence_type}: {l.licence_number} ({l.verification_status})</div>)}
              </div>
              <div className="p-3 rounded-xl bg-slate-50 border border-slate-200">
                <p className="font-bold text-slate-800 mb-1">Payments ({tenantDetail.payments.length})</p>
                {tenantDetail.payments.slice(0, 5).map((p: any) => <div key={p.id}>{formatINR(p.amount_inr)} — {p.payment_state} ({p.provider})</div>)}
              </div>
            </div>
          </div>
        )}
      </Modal>

      {/* Subscription Management Modal */}
      <Modal open={!!editingSub} onClose={() => setEditingSub(null)} title={`Manage Subscription — ${editingSub?.company_name || ''}`}>
        <form onSubmit={saveSubEdit} className="space-y-4">
          <div className="grid sm:grid-cols-2 gap-3">
            <Select label="Plan" value={subForm.product_type} onChange={(e) => setSubForm({ ...subForm, product_type: e.target.value })}>
              <option value="one_time_website">One-Time Package</option>
              <option value="monthly_subscription">Monthly Subscription</option>
            </Select>
            <Select label="Status" value={subForm.status} onChange={(e) => setSubForm({ ...subForm, status: e.target.value })}>
              <option value="active">Active</option>
              <option value="pending_payment">Pending Payment</option>
              <option value="expired">Expired</option>
              <option value="cancelled">Cancelled</option>
              <option value="suspended">Suspended</option>
            </Select>
            <Input label="Staff Limit" type="number" min={1} max={100} value={subForm.staff_limit} onChange={(e) => setSubForm({ ...subForm, staff_limit: Number(e.target.value) })} />
            <Input label="Branch Limit" type="number" min={1} max={100} value={subForm.branch_limit} onChange={(e) => setSubForm({ ...subForm, branch_limit: Number(e.target.value) })} />
            <Input label="Extend Expiry (days, optional)" type="number" min={1} max={3650} placeholder="e.g. 30" value={subForm.extend_days} onChange={(e) => setSubForm({ ...subForm, extend_days: e.target.value })} />
          </div>
          <Textarea label="Notes" rows={2} value={subForm.notes} onChange={(e) => setSubForm({ ...subForm, notes: e.target.value })} />
          <Input label="Mandatory Audit Reason *" required minLength={3} placeholder="Explain why this subscription is being changed..." value={subForm.reason} onChange={(e) => setSubForm({ ...subForm, reason: e.target.value })} />
          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={() => setEditingSub(null)}>Cancel</Button>
            <Button type="submit">Save &amp; Audit</Button>
          </div>
        </form>
      </Modal>

      {/* Refund Confirmation Modal */}
      <Modal open={!!refundTarget} onClose={() => setRefundTarget(null)} title="Confirm Payment Refund" size="sm">
        <form onSubmit={handleRefund} className="space-y-4">
          <p className="text-xs text-slate-600">
            Refunding <strong>{formatINR(refundTarget?.amount_inr || 0)}</strong> for <strong>{refundTarget?.company_name}</strong> will revoke package access immediately.
          </p>
          <Input label="Mandatory Refund Reason *" required minLength={3} value={refundReason} onChange={(e) => setRefundReason(e.target.value)} />
          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={() => setRefundTarget(null)}>Cancel</Button>
            <Button type="submit" variant="danger">Confirm Refund</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
