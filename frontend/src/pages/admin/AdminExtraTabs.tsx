import { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { KeyRound, Save, Search, ShieldAlert, UserCheck, UserX } from 'lucide-react';
import { apiRequest } from '../../lib/api';
import { formatDateTime } from '../../lib/format';
import { Badge, Button, Card, Input, Modal, Select, Textarea } from '../../components/ui';

export function AdminUsersTab({
  users,
  onReload,
  search,
  setSearch,
  roleFilter,
  setRoleFilter,
}: {
  users: any[];
  onReload: () => void;
  search: string;
  setSearch: (v: string) => void;
  roleFilter: string;
  setRoleFilter: (v: string) => void;
}) {
  const [resetTarget, setResetTarget] = useState<any | null>(null);
  const [newPassword, setNewPassword] = useState('');
  const [resetReason, setResetReason] = useState('');
  const [saving, setSaving] = useState(false);

  const toggleActive = async (u: any) => {
    const next = !u.is_active;
    const msg = next
      ? `Reactivate account ${u.email}?`
      : `Deactivate account ${u.email}? Existing sessions will be revoked immediately.`;
    if (!window.confirm(msg)) return;
    try {
      await apiRequest(`/admin/users/${u.id}`, {
        method: 'PATCH',
        body: JSON.stringify({ is_active: next, reason: next ? 'Admin reactivated account' : 'Admin deactivated account' }),
      });
      toast.success(`User ${next ? 'activated' : 'deactivated'}.`);
      onReload();
    } catch (e: any) {
      toast.error(e.message);
    }
  };

  const handleResetPassword = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!resetTarget) return;
    setSaving(true);
    try {
      await apiRequest(`/admin/users/${resetTarget.id}/reset-password`, {
        method: 'POST',
        body: JSON.stringify({ new_password: newPassword, reason: resetReason || 'Admin password reset' }),
      });
      toast.success('Password reset and existing sessions revoked.');
      setResetTarget(null);
      setNewPassword('');
      setResetReason('');
      onReload();
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-4">
      <Card className="p-4 flex flex-col sm:flex-row gap-3 items-stretch sm:items-end">
        <div className="flex-1">
          <Input
            label="Search users"
            placeholder="Name, email, or phone..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <div className="w-full sm:w-52">
          <Select label="Role" value={roleFilter} onChange={(e) => setRoleFilter(e.target.value)}>
            <option value="">All Roles</option>
            <option value="super_admin">Super Admin</option>
            <option value="pharmacy_owner">Pharmacy Owner</option>
            <option value="pharmacist">Pharmacist</option>
            <option value="pharmacy_staff">Pharmacy Staff</option>
          </Select>
        </div>
        <Button variant="outline" onClick={onReload}>
          <Search className="h-3.5 w-3.5" /> Filter
        </Button>
      </Card>

      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500">
              <tr>
                <th className="text-left p-4">User</th>
                <th className="text-left p-4">Role</th>
                <th className="text-left p-4">Pharmacy</th>
                <th className="text-left p-4">Last Login</th>
                <th className="text-left p-4">Status</th>
                <th className="text-right p-4">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.length === 0 ? (
                <tr><td colSpan={6} className="p-8 text-center text-xs text-slate-400">No users matched.</td></tr>
              ) : (
                users.map((u) => (
                  <tr key={u.id}>
                    <td className="p-4">
                      <div className="font-semibold text-slate-900">{u.full_name}</div>
                      <div className="text-xs text-slate-500">{u.email} {u.phone ? `• ${u.phone}` : ''}</div>
                    </td>
                    <td className="p-4 text-xs capitalize">{u.role_name.replace(/_/g, ' ')}</td>
                    <td className="p-4 text-xs text-slate-600">{u.company_name}</td>
                    <td className="p-4 text-xs text-slate-500">{u.last_login_at ? formatDateTime(u.last_login_at) : 'Never'}</td>
                    <td className="p-4">
                      <Badge status={u.is_active ? 'active' : 'suspended'}>{u.is_active ? 'active' : 'inactive'}</Badge>
                    </td>
                    <td className="p-4 text-right space-x-1 whitespace-nowrap">
                      <Button size="sm" variant="outline" onClick={() => { setResetTarget(u); setNewPassword(''); setResetReason(''); }}>
                        <KeyRound className="h-3.5 w-3.5" /> Reset PW
                      </Button>
                      <Button size="sm" variant={u.is_active ? 'danger' : 'primary'} onClick={() => toggleActive(u)}>
                        {u.is_active ? <><UserX className="h-3.5 w-3.5" /> Deactivate</> : <><UserCheck className="h-3.5 w-3.5" /> Activate</>}
                      </Button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </Card>

      <Modal open={!!resetTarget} onClose={() => setResetTarget(null)} title={`Reset Password — ${resetTarget?.email || ''}`} size="sm">
        <form onSubmit={handleResetPassword} className="space-y-4">
          <p className="text-xs text-slate-600">Setting a new password will immediately revoke all active JWT sessions for this user.</p>
          <Input
            label="New Password (min 8 chars) *"
            type="password"
            minLength={8}
            required
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
          />
          <Input
            label="Audit Reason *"
            required
            placeholder="e.g. Owner requested lockout recovery"
            value={resetReason}
            onChange={(e) => setResetReason(e.target.value)}
          />
          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={() => setResetTarget(null)}>Cancel</Button>
            <Button type="submit" loading={saving}>Reset Password</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}

export function AdminSupportTab({
  tickets,
  onReload,
  statusFilter,
  setStatusFilter,
  priorityFilter,
  setPriorityFilter,
}: {
  tickets: any[];
  onReload: () => void;
  statusFilter: string;
  setStatusFilter: (v: string) => void;
  priorityFilter: string;
  setPriorityFilter: (v: string) => void;
}) {
  const [editing, setEditing] = useState<any | null>(null);
  const [form, setForm] = useState({ status: 'open', priority: 'normal', internal_notes: '', admin_reply: '' });
  const [saving, setSaving] = useState(false);

  const openTicket = (t: any) => {
    setEditing(t);
    setForm({
      status: t.status || 'open',
      priority: t.priority || 'normal',
      internal_notes: t.internal_notes || '',
      admin_reply: t.admin_reply || '',
    });
  };

  const saveTicket = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editing) return;
    setSaving(true);
    try {
      await apiRequest(`/admin/tickets/${editing.id}`, {
        method: 'PATCH',
        body: JSON.stringify(form),
      });
      toast.success('Support ticket updated.');
      setEditing(null);
      onReload();
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-4">
      <Card className="p-4 flex flex-col sm:flex-row gap-3 items-stretch sm:items-end">
        <div className="w-full sm:w-48">
          <Select label="Status" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="">All Statuses</option>
            <option value="open">Open</option>
            <option value="pending">Pending</option>
            <option value="resolved">Resolved</option>
            <option value="closed">Closed</option>
          </Select>
        </div>
        <div className="w-full sm:w-48">
          <Select label="Priority" value={priorityFilter} onChange={(e) => setPriorityFilter(e.target.value)}>
            <option value="">All Priorities</option>
            <option value="low">Low</option>
            <option value="normal">Normal</option>
            <option value="high">High</option>
            <option value="urgent">Urgent</option>
          </Select>
        </div>
        <Button variant="outline" onClick={onReload}>Apply</Button>
      </Card>

      <Card className="p-6 space-y-3">
        {tickets.length === 0 ? (
          <p className="text-sm text-slate-400 text-center py-6">No support tickets match the selected filters.</p>
        ) : (
          tickets.map((t) => (
            <div key={t.id} className="p-4 rounded-xl border border-slate-200 bg-white flex flex-col sm:flex-row sm:items-start justify-between gap-3">
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <strong className="text-sm text-slate-900">{t.subject}</strong>
                  <Badge status={t.status}>{t.status}</Badge>
                  <Badge className="uppercase text-[10px]">{t.priority}</Badge>
                </div>
                <p className="text-xs text-slate-500">{t.company_name} • {formatDateTime(t.created_at)}</p>
                <p className="text-sm text-slate-700">{t.message}</p>
                {t.admin_reply && <p className="text-xs text-brand-700 font-medium">Reply: {t.admin_reply}</p>}
                {t.internal_notes && <p className="text-xs text-amber-700 bg-amber-50 px-2.5 py-1 rounded-lg inline-block">Internal Note: {t.internal_notes}</p>}
              </div>
              <Button size="sm" variant="outline" onClick={() => openTicket(t)}>Manage</Button>
            </div>
          ))
        )}
      </Card>

      <Modal open={!!editing} onClose={() => setEditing(null)} title={`Ticket: ${editing?.subject || ''}`}>
        <form onSubmit={saveTicket} className="space-y-4">
          <p className="text-xs text-slate-600 bg-slate-50 p-3 rounded-xl">{editing?.message}</p>
          <div className="grid sm:grid-cols-2 gap-3">
            <Select label="Status" value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
              <option value="open">Open</option>
              <option value="pending">Pending</option>
              <option value="resolved">Resolved</option>
              <option value="closed">Closed</option>
            </Select>
            <Select label="Priority" value={form.priority} onChange={(e) => setForm({ ...form, priority: e.target.value })}>
              <option value="low">Low</option>
              <option value="normal">Normal</option>
              <option value="high">High</option>
              <option value="urgent">Urgent</option>
            </Select>
          </div>
          <Textarea label="Reply (visible to pharmacy)" rows={3} value={form.admin_reply} onChange={(e) => setForm({ ...form, admin_reply: e.target.value })} />
          <Textarea label="Internal Admin Notes (hidden from pharmacy)" rows={2} value={form.internal_notes} onChange={(e) => setForm({ ...form, internal_notes: e.target.value })} />
          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={() => setEditing(null)}>Cancel</Button>
            <Button type="submit" loading={saving}>Save Changes</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}

export function AdminSettingsTab({ settings, onReload }: { settings: Record<string, any>; onReload: () => void }) {
  const [pricing, setPricing] = useState<any>({});
  const [policies, setPolicies] = useState<any>({});
  const [taxConfig, setTaxConfig] = useState<any>({});
  const [payInstr, setPayInstr] = useState<any>({});
  const [savingKey, setSavingKey] = useState<string>('');

  useEffect(() => {
    setPricing(settings?.pricing?.value_json || {});
    setPolicies(settings?.subscription_policies?.value_json || {});
    setTaxConfig(settings?.tax_config?.value_json || {});
    setPayInstr(settings?.payment_instructions?.value_json || {});
  }, [settings]);

  const saveKey = async (key: string, value_json: Record<string, any>) => {
    setSavingKey(key);
    try {
      await apiRequest(`/admin/settings/${key}`, {
        method: 'PUT',
        body: JSON.stringify({ value_json }),
      });
      toast.success(`Saved "${key}" settings.`);
      onReload();
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setSavingKey('');
    }
  };

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 flex items-start gap-3 text-xs text-amber-900">
        <ShieldAlert className="h-4 w-4 shrink-0 mt-0.5" />
        <div>
          <strong>Security policy:</strong> Secret keys (<code>RAZORPAY_KEY_SECRET</code>, <code>RAZORPAY_WEBHOOK_SECRET</code>, <code>SECRET_KEY</code>, <code>SUPABASE_SERVICE_ROLE_KEY</code>) are never displayed or stored here. Configure secrets strictly through deployment environment variables.
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <Card className="p-6 space-y-4">
          <h3 className="text-sm font-bold text-slate-900">Pricing &amp; Plan Limits</h3>
          <div className="grid sm:grid-cols-2 gap-3">
            <Input label="One-Time Package (₹)" type="number" value={pricing.one_time_website_inr ?? 3000} onChange={(e) => setPricing({ ...pricing, one_time_website_inr: Number(e.target.value) })} />
            <Input label="Monthly Subscription (₹)" type="number" value={pricing.monthly_subscription_inr ?? 499} onChange={(e) => setPricing({ ...pricing, monthly_subscription_inr: Number(e.target.value) })} />
            <Input label="Additional Branch (₹)" type="number" value={pricing.additional_branch_inr ?? 299} onChange={(e) => setPricing({ ...pricing, additional_branch_inr: Number(e.target.value) })} />
            <Input label="Default Staff Limit" type="number" value={pricing.default_staff_limit ?? 3} onChange={(e) => setPricing({ ...pricing, default_staff_limit: Number(e.target.value) })} />
            <Input label="Default Branch Limit" type="number" value={pricing.default_branch_limit ?? 1} onChange={(e) => setPricing({ ...pricing, default_branch_limit: Number(e.target.value) })} />
            <Input label="Annual Price (₹, inactive by default)" type="number" placeholder="Not set" value={pricing.annual_subscription_inr ?? ''} onChange={(e) => setPricing({ ...pricing, annual_subscription_inr: e.target.value === '' ? null : Number(e.target.value) })} />
          </div>
          <label className="flex items-center gap-2 text-xs text-slate-700">
            <input type="checkbox" checked={Boolean(pricing.annual_subscription_active)} onChange={(e) => setPricing({ ...pricing, annual_subscription_active: e.target.checked })} />
            Enable annual subscription plan (keep unchecked until price is approved)
          </label>
          <Button size="sm" loading={savingKey === 'pricing'} onClick={() => saveKey('pricing', pricing)}>
            <Save className="h-3.5 w-3.5" /> Save Pricing
          </Button>
        </Card>

        <Card className="p-6 space-y-4">
          <h3 className="text-sm font-bold text-slate-900">Subscription Policies</h3>
          <div className="space-y-3">
            <Input label="Grace Period (days)" type="number" min={0} max={90} value={policies.grace_period_days ?? 0} onChange={(e) => setPolicies({ ...policies, grace_period_days: Number(e.target.value) })} />
            <label className="flex items-center gap-2 text-xs text-slate-700">
              <input type="checkbox" checked={Boolean(policies.allow_trial)} onChange={(e) => setPolicies({ ...policies, allow_trial: e.target.checked })} />
              Allow trial access without verified payment (default OFF for strict enforcement)
            </label>
            <label className="flex items-center gap-2 text-xs text-slate-700">
              <input type="checkbox" checked={Boolean(policies.require_pharmacy_approval)} onChange={(e) => setPolicies({ ...policies, require_pharmacy_approval: e.target.checked })} />
              Require Super Admin approval for new pharmacy registrations
            </label>
            <label className="flex items-center gap-2 text-xs text-slate-700">
              <input type="checkbox" checked={Boolean(policies.maintenance_mode)} onChange={(e) => setPolicies({ ...policies, maintenance_mode: e.target.checked })} />
              Maintenance mode flag
            </label>
          </div>
          <Button size="sm" loading={savingKey === 'subscription_policies'} onClick={() => saveKey('subscription_policies', policies)}>
            <Save className="h-3.5 w-3.5" /> Save Policies
          </Button>
        </Card>

        <Card className="p-6 space-y-4">
          <h3 className="text-sm font-bold text-slate-900">Seller Tax / Invoice Configuration</h3>
          <div className="grid sm:grid-cols-2 gap-3">
            <Input label="Legal Name" value={taxConfig.platform_legal_name || ''} onChange={(e) => setTaxConfig({ ...taxConfig, platform_legal_name: e.target.value })} />
            <Input label="State" value={taxConfig.platform_state || ''} onChange={(e) => setTaxConfig({ ...taxConfig, platform_state: e.target.value })} />
            <Input label="GSTIN (leave blank if unregistered)" value={taxConfig.platform_gstin || ''} onChange={(e) => setTaxConfig({ ...taxConfig, platform_gstin: e.target.value })} />
            <Input label="GST Rate (%)" type="number" min={0} max={28} value={taxConfig.platform_gst_rate ?? 0} onChange={(e) => setTaxConfig({ ...taxConfig, platform_gst_rate: Number(e.target.value) })} />
            <div className="sm:col-span-2">
              <Input label="Registered Address" value={taxConfig.platform_address || ''} onChange={(e) => setTaxConfig({ ...taxConfig, platform_address: e.target.value })} />
            </div>
          </div>
          <Button size="sm" loading={savingKey === 'tax_config'} onClick={() => saveKey('tax_config', taxConfig)}>
            <Save className="h-3.5 w-3.5" /> Save Tax Config
          </Button>
        </Card>

        <Card className="p-6 space-y-4">
          <h3 className="text-sm font-bold text-slate-900">Manual UPI &amp; Payment Provider</h3>
          <div className="grid sm:grid-cols-2 gap-3">
            <Select label="Provider Mode" value={payInstr.provider || 'manual_upi'} onChange={(e) => setPayInstr({ ...payInstr, provider: e.target.value })}>
              <option value="manual_upi">Manual UPI</option>
              <option value="razorpay">Razorpay</option>
            </Select>
            <Input label="UPI ID" value={payInstr.upi_id || ''} onChange={(e) => setPayInstr({ ...payInstr, upi_id: e.target.value })} />
            <div className="sm:col-span-2">
              <Input label="Payee Name" value={payInstr.payee_name || ''} onChange={(e) => setPayInstr({ ...payInstr, payee_name: e.target.value })} />
            </div>
            <div className="sm:col-span-2">
              <Textarea label="Payment Instructions" rows={2} value={payInstr.instructions || ''} onChange={(e) => setPayInstr({ ...payInstr, instructions: e.target.value })} />
            </div>
          </div>
          <Button size="sm" loading={savingKey === 'payment_instructions'} onClick={() => saveKey('payment_instructions', payInstr)}>
            <Save className="h-3.5 w-3.5" /> Save Payment Info
          </Button>
        </Card>
      </div>
    </div>
  );
}

export function AdminAuditTab({
  logs,
  actionFilter,
  setActionFilter,
  onReload,
}: {
  logs: any[];
  actionFilter: string;
  setActionFilter: (v: string) => void;
  onReload: () => void;
}) {
  return (
    <div className="space-y-4">
      <Card className="p-4 flex flex-col sm:flex-row gap-3 items-stretch sm:items-end">
        <div className="flex-1">
          <Input
            label="Filter by action"
            placeholder="e.g. admin_login, payment, subscription, setting..."
            value={actionFilter}
            onChange={(e) => setActionFilter(e.target.value)}
          />
        </div>
        <Button variant="outline" onClick={onReload}>Filter</Button>
      </Card>
      <p className="text-xs text-slate-500">Audit logs are append-only and read-only. No edit or delete endpoints exist.</p>
      <Card className="overflow-hidden">
        <div className="overflow-x-auto max-h-[650px]">
          <table className="w-full text-xs">
            <thead className="bg-slate-50 uppercase text-slate-500 sticky top-0">
              <tr>
                <th className="text-left p-3">Time</th>
                <th className="text-left p-3">Actor / IP</th>
                <th className="text-left p-3">Action</th>
                <th className="text-left p-3">Entity</th>
                <th className="text-left p-3">Reason</th>
                <th className="text-left p-3">Changes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {logs.length === 0 ? (
                <tr><td colSpan={6} className="p-8 text-center text-slate-400">No audit records found.</td></tr>
              ) : (
                logs.map((l) => (
                  <tr key={l.id} className="align-top">
                    <td className="p-3 text-slate-500 whitespace-nowrap">{formatDateTime(l.created_at)}</td>
                    <td className="p-3">
                      <div className="font-medium text-slate-900">{l.actor_email}</div>
                      <div className="text-[11px] text-slate-500">{l.actor_role} {l.ip_address ? `• ${l.ip_address}` : ''}</div>
                    </td>
                    <td className="p-3 font-mono text-brand-800 whitespace-nowrap">{l.action}</td>
                    <td className="p-3 text-slate-600">{l.entity_type}</td>
                    <td className="p-3 text-slate-700 max-w-[200px]">{l.reason || '—'}</td>
                    <td className="p-3 font-mono text-[10px] text-slate-600 max-w-[260px] break-all">
                      {l.previous_value && Object.keys(l.previous_value).length > 0 && (
                        <div><span className="text-rose-600">-</span> {JSON.stringify(l.previous_value)}</div>
                      )}
                      {l.new_value && Object.keys(l.new_value).length > 0 && (
                        <div><span className="text-emerald-700">+</span> {JSON.stringify(l.new_value)}</div>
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
