import { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { Plus, Trash2 } from 'lucide-react';
import { apiRequest } from '../../lib/api';
import { Button, Card, Input, LoadingState, Modal, PageHeader } from '../../components/ui';

export function SuppliersPage() {
  const [rows, setRows] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ name: '', contact_person: '', phone: '', email: '', gstin: '', drug_licence_no: '', address: '' });

  const load = () => {
    apiRequest('/suppliers').then(setRows).catch((e) => toast.error(e.message)).finally(() => setLoading(false));
  };
  useEffect(load, []);

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest('/suppliers', { method: 'POST', body: JSON.stringify(form) });
      toast.success('Supplier added.');
      setOpen(false);
      setForm({ name: '', contact_person: '', phone: '', email: '', gstin: '', drug_licence_no: '', address: '' });
      load();
    } catch (err: any) { toast.error(err.message); }
  };

  return (
    <div className="space-y-6">
      <PageHeader title="Suppliers" subtitle="Manage wholesale distributors, GSTINs, and drug licence details." actions={<Button onClick={() => setOpen(true)}><Plus className="h-4 w-4" /> Add Supplier</Button>} />
      <Card className="overflow-hidden">
        {loading ? <LoadingState /> : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                <tr><th className="text-left px-5 py-3">Name</th><th className="text-left px-5 py-3">Contact</th><th className="text-left px-5 py-3">GSTIN</th><th className="text-left px-5 py-3">DL No</th><th className="text-right px-5 py-3">Actions</th></tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {rows.length === 0 ? <tr><td colSpan={5} className="px-5 py-10 text-center text-slate-400">No suppliers added yet.</td></tr> : rows.map((r) => (
                  <tr key={r.id}>
                    <td className="px-5 py-3 font-semibold text-brand-950">{r.name}</td>
                    <td className="px-5 py-3 text-slate-600">{r.contact_person} {r.phone && `• ${r.phone}`}</td>
                    <td className="px-5 py-3 font-mono text-xs">{r.gstin || '—'}</td>
                    <td className="px-5 py-3 font-mono text-xs">{r.drug_licence_no || '—'}</td>
                    <td className="px-5 py-3 text-right">
                      <Button variant="ghost" size="sm" onClick={async () => { await apiRequest(`/suppliers/${r.id}`, { method: 'DELETE' }); toast.success('Deleted'); load(); }}><Trash2 className="h-4 w-4 text-rose-500" /></Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
      <Modal open={open} onClose={() => setOpen(false)} title="Add Supplier">
        <form onSubmit={save} className="space-y-3">
          <Input label="Supplier Name *" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
          <div className="grid grid-cols-2 gap-3">
            <Input label="Contact Person" value={form.contact_person} onChange={(e) => setForm({ ...form, contact_person: e.target.value })} />
            <Input label="Phone" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
            <Input label="GSTIN" value={form.gstin} onChange={(e) => setForm({ ...form, gstin: e.target.value })} />
            <Input label="Drug Licence No" value={form.drug_licence_no} onChange={(e) => setForm({ ...form, drug_licence_no: e.target.value })} />
          </div>
          <Input label="Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
          <Input label="Address" value={form.address} onChange={(e) => setForm({ ...form, address: e.target.value })} />
          <div className="flex justify-end gap-2 pt-2"><Button type="button" variant="outline" onClick={() => setOpen(false)}>Cancel</Button><Button type="submit">Save Supplier</Button></div>
        </form>
      </Modal>
    </div>
  );
}

export function CustomersPage() {
  const [rows, setRows] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ name: '', phone: '', email: '', gstin: '', state: '', address: '' });

  const load = () => {
    apiRequest('/customers').then(setRows).catch((e) => toast.error(e.message)).finally(() => setLoading(false));
  };
  useEffect(load, []);

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest('/customers', { method: 'POST', body: JSON.stringify(form) });
      toast.success('Customer saved.');
      setOpen(false);
      setForm({ name: '', phone: '', email: '', gstin: '', state: '', address: '' });
      load();
    } catch (err: any) { toast.error(err.message); }
  };

  return (
    <div className="space-y-6">
      <PageHeader title="Customers" subtitle="Private customer directory — never exposed on your public website." actions={<Button onClick={() => setOpen(true)}><Plus className="h-4 w-4" /> Add Customer</Button>} />
      <Card className="overflow-hidden">
        {loading ? <LoadingState /> : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                <tr><th className="text-left px-5 py-3">Name</th><th className="text-left px-5 py-3">Phone</th><th className="text-left px-5 py-3">GSTIN</th><th className="text-left px-5 py-3">State</th><th className="text-right px-5 py-3">Actions</th></tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {rows.length === 0 ? <tr><td colSpan={5} className="px-5 py-10 text-center text-slate-400">No customers saved yet.</td></tr> : rows.map((r) => (
                  <tr key={r.id}>
                    <td className="px-5 py-3 font-semibold text-brand-950">{r.name}</td>
                    <td className="px-5 py-3 text-slate-600">{r.phone || '—'}</td>
                    <td className="px-5 py-3 font-mono text-xs">{r.gstin || '—'}</td>
                    <td className="px-5 py-3 text-slate-600">{r.state || '—'}</td>
                    <td className="px-5 py-3 text-right">
                      <Button variant="ghost" size="sm" onClick={async () => { await apiRequest(`/customers/${r.id}`, { method: 'DELETE' }); toast.success('Deleted'); load(); }}><Trash2 className="h-4 w-4 text-rose-500" /></Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
      <Modal open={open} onClose={() => setOpen(false)} title="Add Customer">
        <form onSubmit={save} className="space-y-3">
          <Input label="Customer Name *" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
          <div className="grid grid-cols-2 gap-3">
            <Input label="Phone" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
            <Input label="GSTIN" value={form.gstin} onChange={(e) => setForm({ ...form, gstin: e.target.value })} />
            <Input label="Email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
            <Input label="State" value={form.state} onChange={(e) => setForm({ ...form, state: e.target.value })} />
          </div>
          <Input label="Address" value={form.address} onChange={(e) => setForm({ ...form, address: e.target.value })} />
          <div className="flex justify-end gap-2 pt-2"><Button type="button" variant="outline" onClick={() => setOpen(false)}>Cancel</Button><Button type="submit">Save Customer</Button></div>
        </form>
      </Modal>
    </div>
  );
}
