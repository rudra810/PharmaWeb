import { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { Archive, Edit2, Plus, Search } from 'lucide-react';
import { apiRequest } from '../../lib/api';
import { Badge, Button, Card, Input, LoadingState, Modal, PageHeader, Select } from '../../components/ui';

const EMPTY_MED = {
  brand_name: '',
  generic_name: '',
  composition: '',
  manufacturer: '',
  strength: '',
  dosage_form: 'Tablet',
  pack_size: '10 units',
  hsn_code: '3004',
  gst_rate: 12,
  barcode: '',
  category: 'General',
  schedule_tag: 'OTC / Non-Rx',
  description: '',
  show_on_public_site: true,
};

export default function MedicineCataloguePage() {
  const [meds, setMeds] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [modalOpen, setModalOpen] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [form, setForm] = useState<any>(EMPTY_MED);

  const load = async (q = search) => {
    try {
      const data = await apiRequest(`/inventory/medicines?search=${encodeURIComponent(q)}`);
      setMeds(data);
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load('');
  }, []);

  const openCreate = () => {
    setEditingId(null);
    setForm(EMPTY_MED);
    setModalOpen(true);
  };

  const openEdit = (m: any) => {
    setEditingId(m.id);
    setForm({ ...EMPTY_MED, ...m });
    setModalOpen(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      if (editingId) {
        await apiRequest(`/inventory/medicines/${editingId}`, { method: 'PUT', body: JSON.stringify(form) });
        toast.success('Medicine updated.');
      } else {
        await apiRequest('/inventory/medicines', { method: 'POST', body: JSON.stringify(form) });
        toast.success('Medicine added to catalogue.');
      }
      setModalOpen(false);
      load();
    } catch (err: any) {
      toast.error(err.message);
    }
  };

  const archiveMed = async (id: string) => {
    try {
      await apiRequest(`/inventory/medicines/${id}`, { method: 'DELETE' });
      toast.success('Medicine archived.');
      load();
    } catch (err: any) {
      toast.error(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Medicine Catalogue"
        subtitle="Master product records with HSN codes, configurable GST rates, barcodes, and public visibility."
        actions={<Button onClick={openCreate}><Plus className="h-4 w-4" /> Add Medicine</Button>}
      />

      <Card className="overflow-hidden">
        <div className="p-4 border-b border-slate-100">
          <div className="relative max-w-md">
            <Search className="h-4 w-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <Input
              className="pl-9"
              placeholder="Search medicines..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                load(e.target.value);
              }}
            />
          </div>
        </div>
        {loading ? (
          <LoadingState />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                <tr>
                  <th className="text-left px-5 py-3">Brand / Generic</th>
                  <th className="text-left px-5 py-3">Manufacturer</th>
                  <th className="text-left px-5 py-3">Strength &amp; Form</th>
                  <th className="text-left px-5 py-3">HSN / GST</th>
                  <th className="text-left px-5 py-3">Barcode</th>
                  <th className="text-left px-5 py-3">Public Site</th>
                  <th className="text-right px-5 py-3">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {meds.length === 0 ? (
                  <tr><td colSpan={7} className="px-5 py-10 text-center text-slate-400">No medicines yet. Click &quot;Add Medicine&quot; to begin.</td></tr>
                ) : (
                  meds.map((m) => (
                    <tr key={m.id} className="hover:bg-slate-50/70">
                      <td className="px-5 py-3">
                        <div className="font-semibold text-brand-950">{m.brand_name}</div>
                        <div className="text-xs text-slate-500">{m.generic_name}</div>
                      </td>
                      <td className="px-5 py-3 text-slate-600">{m.manufacturer || '—'}</td>
                      <td className="px-5 py-3 text-slate-600">{[m.strength, m.dosage_form].filter(Boolean).join(' • ') || '—'}</td>
                      <td className="px-5 py-3 tabular-nums text-xs">{m.hsn_code} / {m.gst_rate}%</td>
                      <td className="px-5 py-3 font-mono text-xs text-slate-500">{m.barcode || '—'}</td>
                      <td className="px-5 py-3">
                        <Badge status={m.show_on_public_site ? 'active' : 'pending'}>
                          {m.show_on_public_site ? 'Visible' : 'Hidden'}
                        </Badge>
                      </td>
                      <td className="px-5 py-3 text-right whitespace-nowrap">
                        <Button variant="ghost" size="sm" onClick={() => openEdit(m)}><Edit2 className="h-3.5 w-3.5" /></Button>
                        <Button variant="ghost" size="sm" onClick={() => archiveMed(m.id)}><Archive className="h-3.5 w-3.5 text-rose-500" /></Button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title={editingId ? 'Edit Medicine' : 'Add Medicine'} size="lg">
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid sm:grid-cols-2 gap-4">
            <Input label="Brand Name *" value={form.brand_name} onChange={(e) => setForm({ ...form, brand_name: e.target.value })} required />
            <Input label="Generic Name" value={form.generic_name} onChange={(e) => setForm({ ...form, generic_name: e.target.value })} />
            <Input label="Composition" value={form.composition} onChange={(e) => setForm({ ...form, composition: e.target.value })} />
            <Input label="Manufacturer" value={form.manufacturer} onChange={(e) => setForm({ ...form, manufacturer: e.target.value })} />
            <Input label="Strength" value={form.strength} onChange={(e) => setForm({ ...form, strength: e.target.value })} placeholder="e.g. 650mg" />
            <Select label="Dosage Form" value={form.dosage_form} onChange={(e) => setForm({ ...form, dosage_form: e.target.value })}>
              {['Tablet', 'Capsule', 'Syrup', 'Injection', 'Ointment', 'Drops', 'Sachet', 'Device', 'Other'].map((f) => <option key={f}>{f}</option>)}
            </Select>
            <Input label="HSN Code" value={form.hsn_code} onChange={(e) => setForm({ ...form, hsn_code: e.target.value })} />
            <Select label="GST Rate (%)" value={String(form.gst_rate)} onChange={(e) => setForm({ ...form, gst_rate: Number(e.target.value) })}>
              {[0, 5, 12, 18, 28].map((r) => <option key={r} value={r}>{r}% GST</option>)}
            </Select>
            <Input label="Barcode" value={form.barcode} onChange={(e) => setForm({ ...form, barcode: e.target.value })} />
            <Input label="Category" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} />
          </div>
          <label className="flex items-center gap-2 text-sm text-slate-700">
            <input type="checkbox" checked={form.show_on_public_site} onChange={(e) => setForm({ ...form, show_on_public_site: e.target.checked })} />
            Include this medicine on public website availability listing
          </label>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setModalOpen(false)}>Cancel</Button>
            <Button type="submit">{editingId ? 'Save Changes' : 'Add Medicine'}</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
