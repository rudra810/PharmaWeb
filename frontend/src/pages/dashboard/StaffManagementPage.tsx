import { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { Plus } from 'lucide-react';
import { apiRequest } from '../../lib/api';
import { formatDateTime, roleLabel } from '../../lib/format';
import { Badge, Button, Card, Input, LoadingState, Modal, PageHeader, Select } from '../../components/ui';

export default function StaffManagementPage() {
  const [data, setData] = useState<any>({ items: [], staff_limit: 3, active_count: 1 });
  const [loading, setLoading] = useState(true);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ full_name: '', email: '', phone: '', role_name: 'pharmacy_staff', password: '' });

  const load = () => {
    apiRequest('/pharmacy/staff').then(setData).catch((e) => toast.error(e.message)).finally(() => setLoading(false));
  };
  useEffect(load, []);

  const addStaff = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest('/pharmacy/staff', { method: 'POST', body: JSON.stringify(form) });
      toast.success('Staff account created.');
      setOpen(false);
      setForm({ full_name: '', email: '', phone: '', role_name: 'pharmacy_staff', password: '' });
      load();
    } catch (err: any) { toast.error(err.message); }
  };

  const toggleActive = async (member: any) => {
    try {
      await apiRequest(`/pharmacy/staff/${member.id}`, { method: 'PUT', body: JSON.stringify({ is_active: !member.is_active }) });
      toast.success('Staff account status updated.');
      load();
    } catch (err: any) { toast.error(err.message); }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Staff Management"
        subtitle={`Up to ${data.staff_limit} staff accounts included in your current plan.`}
        actions={<Button onClick={() => setOpen(true)}><Plus className="h-4 w-4" /> Add Staff Account</Button>}
      />

      <Card className="overflow-hidden">
        {loading ? <LoadingState /> : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                <tr>
                  <th className="text-left px-5 py-3">Name</th>
                  <th className="text-left px-5 py-3">Email</th>
                  <th className="text-left px-5 py-3">Role</th>
                  <th className="text-left px-5 py-3">Last Login</th>
                  <th className="text-left px-5 py-3">Status</th>
                  <th className="text-right px-5 py-3">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.items.map((u: any) => (
                  <tr key={u.id}>
                    <td className="px-5 py-3 font-semibold text-brand-950">{u.full_name}</td>
                    <td className="px-5 py-3 text-slate-600">{u.email}</td>
                    <td className="px-5 py-3"><Badge>{roleLabel(u.role_name)}</Badge></td>
                    <td className="px-5 py-3 text-xs text-slate-500">{formatDateTime(u.last_login_at)}</td>
                    <td className="px-5 py-3"><Badge status={u.is_active ? 'active' : 'suspended'}>{u.is_active ? 'Active' : 'Inactive'}</Badge></td>
                    <td className="px-5 py-3 text-right">
                      {u.role_name !== 'pharmacy_owner' && (
                        <Button variant="outline" size="sm" onClick={() => toggleActive(u)}>
                          {u.is_active ? 'Deactivate' : 'Activate'}
                        </Button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Modal open={open} onClose={() => setOpen(false)} title="Create Staff Account">
        <form onSubmit={addStaff} className="space-y-4">
          <Input label="Full Name *" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} required />
          <Input label="Email Address *" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} required />
          <Input label="Phone" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
          <Select label="Role" value={form.role_name} onChange={(e) => setForm({ ...form, role_name: e.target.value })}>
            <option value="pharmacy_staff">Pharmacy Staff (POS Billing & Lookup)</option>
            <option value="pharmacist">Registered Pharmacist (Inventory, Batches & Billing)</option>
          </Select>
          <Input label="Temporary Password *" type="password" minLength={8} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} required />
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setOpen(false)}>Cancel</Button>
            <Button type="submit">Create Account</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
