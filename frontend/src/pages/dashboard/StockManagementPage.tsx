import { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { AlertTriangle, Edit2, History, Plus, Search } from 'lucide-react';
import { apiRequest } from '../../lib/api';
import { formatDate, formatDateTime, formatINR } from '../../lib/format';
import { Badge, Button, Card, Input, LoadingState, Modal, PageHeader } from '../../components/ui';

const EMPTY_FORM = {
  medicine_name: '',
  generic_name: '',
  composition: '',
  manufacturer: '',
  batch_number: '',
  expiry_date: '',
  quantity: '10',
  min_stock_threshold: '10',
  mrp: '0',
  purchase_price: '0',
  supplier_name: '',
  supplier_contact: '',
  reason: 'Stock updated',
};

export default function StockManagementPage() {
  const [items, setItems] = useState<any[]>([]);
  const [summary, setSummary] = useState({ total_entries: 0, total_units: 0, low_stock_count: 0, near_expiry_count: 0, expired_count: 0 });
  const [search, setSearch] = useState('');
  const [filter, setFilter] = useState('all');
  const [loading, setLoading] = useState(true);

  const [modalOpen, setModalOpen] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [saving, setSaving] = useState(false);

  const [historyOpen, setHistoryOpen] = useState(false);
  const [historyRows, setHistoryRows] = useState<any[]>([]);
  const [historyTitle, setHistoryTitle] = useState('Stock History');

  const load = async (q = search, f = filter) => {
    try {
      const res = await apiRequest(`/stock?search=${encodeURIComponent(q)}&filter_type=${f}`);
      setItems(res.items || []);
      setSummary(res.summary || summary);
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(search, filter);
  }, [filter]);

  const openAdd = () => {
    setEditingId(null);
    setForm(EMPTY_FORM);
    setModalOpen(true);
  };

  const openEdit = (row: any) => {
    setEditingId(row.id);
    setForm({
      medicine_name: row.medicine_name || '',
      generic_name: row.generic_name || '',
      composition: row.composition || '',
      manufacturer: row.manufacturer || '',
      batch_number: row.batch_number || '',
      expiry_date: row.expiry_date || '',
      quantity: String(row.quantity ?? 0),
      min_stock_threshold: String(row.min_stock_threshold ?? 10),
      mrp: String(row.mrp ?? 0),
      purchase_price: String(row.purchase_price ?? 0),
      supplier_name: row.supplier_name || '',
      supplier_contact: row.supplier_contact || '',
      reason: 'Updated stock details',
    });
    setModalOpen(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    const payload = {
      medicine_name: form.medicine_name,
      generic_name: form.generic_name,
      composition: form.composition,
      manufacturer: form.manufacturer,
      batch_number: form.batch_number,
      expiry_date: form.expiry_date,
      quantity: Number(form.quantity),
      min_stock_threshold: Number(form.min_stock_threshold),
      mrp: Number(form.mrp),
      purchase_price: Number(form.purchase_price),
      supplier_name: form.supplier_name,
      supplier_contact: form.supplier_contact,
      ...(editingId ? { reason: form.reason } : {}),
    };
    try {
      if (editingId) {
        await apiRequest(`/stock/${editingId}`, { method: 'PUT', body: JSON.stringify(payload) });
        toast.success('Stock entry updated.');
      } else {
        await apiRequest('/stock', { method: 'POST', body: JSON.stringify(payload) });
        toast.success('Medicine stock added.');
      }
      setModalOpen(false);
      load();
    } catch (err: any) {
      toast.error(err.message);
    } finally {
      setSaving(false);
    }
  };

  const openHistory = async (batchId = '', label = 'All Stock History') => {
    try {
      const data = await apiRequest(`/stock/history?batch_id=${encodeURIComponent(batchId)}`);
      setHistoryRows(data);
      setHistoryTitle(label);
      setHistoryOpen(true);
    } catch (e: any) {
      toast.error(e.message);
    }
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Stock Management"
        subtitle="Add medicines, update quantities, track expiry dates, low stock, and supplier info in one place."
        actions={
          <>
            <Button variant="outline" size="sm" onClick={() => openHistory('', 'Stock History')}>
              <History className="h-4 w-4" /> Stock History
            </Button>
            <Button size="sm" onClick={openAdd}>
              <Plus className="h-4 w-4" /> Add Medicine Stock
            </Button>
          </>
        }
      />

      {/* Alert strip (only shown when real alerts exist) */}
      {(summary.expired_count > 0 || summary.near_expiry_count > 0 || summary.low_stock_count > 0) && (
        <div className="rounded-xl border border-amber-200 bg-amber-50/70 px-4 py-3 flex flex-wrap items-center gap-x-5 gap-y-1 text-xs text-amber-900">
          <span className="inline-flex items-center gap-1.5 font-semibold">
            <AlertTriangle className="h-3.5 w-3.5" /> Alerts:
          </span>
          {summary.expired_count > 0 && (
            <button onClick={() => setFilter('expired')} className="hover:underline font-medium text-rose-700">
              {summary.expired_count} expired
            </button>
          )}
          {summary.near_expiry_count > 0 && (
            <button onClick={() => setFilter('near_expiry')} className="hover:underline font-medium">
              {summary.near_expiry_count} near expiry (90d)
            </button>
          )}
          {summary.low_stock_count > 0 && (
            <button onClick={() => setFilter('low_stock')} className="hover:underline font-medium">
              {summary.low_stock_count} low stock
            </button>
          )}
        </div>
      )}

      {/* Search + Simple Filter Tabs */}
      <Card className="overflow-hidden">
        <div className="p-4 border-b border-slate-100 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="relative flex-1 max-w-sm">
            <Search className="h-4 w-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <Input
              className="pl-9"
              placeholder="Search medicine, generic, batch, supplier..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                load(e.target.value, filter);
              }}
            />
          </div>
          <div className="flex flex-wrap gap-1.5">
            {[
              { id: 'all', label: `All (${summary.total_entries})` },
              { id: 'low_stock', label: `Low Stock (${summary.low_stock_count})` },
              { id: 'near_expiry', label: `Near Expiry (${summary.near_expiry_count})` },
              { id: 'expired', label: `Expired (${summary.expired_count})` },
            ].map((t) => (
              <button
                key={t.id}
                onClick={() => setFilter(t.id)}
                className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors ${
                  filter === t.id
                    ? 'bg-brand-50 text-brand-800 border-brand-200'
                    : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>
        </div>

        {loading ? (
          <LoadingState message="Loading stock..." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-[11px] uppercase text-slate-500">
                <tr>
                  <th className="text-left px-4 py-3">Medicine / Generic</th>
                  <th className="text-left px-4 py-3">Batch &amp; Expiry</th>
                  <th className="text-right px-4 py-3">Qty</th>
                  <th className="text-right px-4 py-3">MRP / Cost</th>
                  <th className="text-left px-4 py-3">Supplier</th>
                  <th className="text-left px-4 py-3">Status</th>
                  <th className="text-right px-4 py-3">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {items.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="px-4 py-12 text-center text-slate-400 text-sm">
                      No stock entries found. Click &quot;Add Medicine Stock&quot; to record your first item.
                    </td>
                  </tr>
                ) : (
                  items.map((row) => (
                    <tr key={row.id} className="hover:bg-slate-50/60">
                      <td className="px-4 py-3">
                        <div className="font-semibold text-slate-900">{row.medicine_name}</div>
                        <div className="text-xs text-slate-500">
                          {[row.generic_name, row.manufacturer].filter(Boolean).join(' • ') || row.composition || '—'}
                        </div>
                      </td>
                      <td className="px-4 py-3 text-xs">
                        <div className="font-mono font-medium text-slate-800">{row.batch_number}</div>
                        <div className="text-slate-500">{formatDate(row.expiry_date)}</div>
                      </td>
                      <td className="px-4 py-3 text-right font-semibold tabular-nums">
                        {row.quantity}
                        {row.low_stock && <span className="block text-[10px] font-medium text-amber-700">Low</span>}
                      </td>
                      <td className="px-4 py-3 text-right text-xs tabular-nums">
                        <div className="font-medium text-slate-900">{formatINR(row.mrp)}</div>
                        <div className="text-slate-400">Cost: {formatINR(row.purchase_price)}</div>
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-600">
                        {row.supplier_name || '—'}
                        {row.supplier_contact && <div className="text-slate-400">{row.supplier_contact}</div>}
                      </td>
                      <td className="px-4 py-3">
                        <Badge status={row.expiry_status}>
                          {row.expiry_status === 'good' ? 'OK' : row.expiry_status.replace('_', ' ')}
                        </Badge>
                      </td>
                      <td className="px-4 py-3 text-right whitespace-nowrap">
                        <Button variant="ghost" size="sm" onClick={() => openEdit(row)} title="Edit Stock">
                          <Edit2 className="h-3.5 w-3.5" /> Edit
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => openHistory(row.id, `History: ${row.medicine_name} (${row.batch_number})`)}
                          title="View History"
                        >
                          <History className="h-3.5 w-3.5" />
                        </Button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {/* Add / Edit Stock Modal */}
      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editingId ? 'Update Stock Entry' : 'Add Medicine Stock'}
        size="lg"
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid sm:grid-cols-2 gap-4">
            <Input label="Medicine Name *" value={form.medicine_name} onChange={(e) => setForm({ ...form, medicine_name: e.target.value })} required />
            <Input label="Generic Name" value={form.generic_name} onChange={(e) => setForm({ ...form, generic_name: e.target.value })} />
            <Input label="Composition" value={form.composition} onChange={(e) => setForm({ ...form, composition: e.target.value })} />
            <Input label="Manufacturer" value={form.manufacturer} onChange={(e) => setForm({ ...form, manufacturer: e.target.value })} />
            <Input label="Batch Number *" value={form.batch_number} onChange={(e) => setForm({ ...form, batch_number: e.target.value })} required />
            <Input label="Expiry Date *" type="date" value={form.expiry_date} onChange={(e) => setForm({ ...form, expiry_date: e.target.value })} required />
            <Input label="Quantity *" type="number" min={0} value={form.quantity} onChange={(e) => setForm({ ...form, quantity: e.target.value })} required />
            <Input label="Low-Stock Alert Threshold" type="number" min={0} value={form.min_stock_threshold} onChange={(e) => setForm({ ...form, min_stock_threshold: e.target.value })} />
            <Input label="MRP (₹)" type="number" step="0.01" min={0} value={form.mrp} onChange={(e) => setForm({ ...form, mrp: e.target.value })} />
            <Input label="Purchase Price (₹)" type="number" step="0.01" min={0} value={form.purchase_price} onChange={(e) => setForm({ ...form, purchase_price: e.target.value })} />
            <Input label="Supplier Name" value={form.supplier_name} onChange={(e) => setForm({ ...form, supplier_name: e.target.value })} placeholder="Distributor name" />
            <Input label="Supplier Phone / Note" value={form.supplier_contact} onChange={(e) => setForm({ ...form, supplier_contact: e.target.value })} placeholder="Optional" />
          </div>
          {editingId && (
            <Input label="Update Note (for Stock History)" value={form.reason} onChange={(e) => setForm({ ...form, reason: e.target.value })} />
          )}
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setModalOpen(false)}>Cancel</Button>
            <Button type="submit" loading={saving}>{editingId ? 'Save Changes' : 'Add Stock'}</Button>
          </div>
        </form>
      </Modal>

      {/* Stock History Modal */}
      <Modal open={historyOpen} onClose={() => setHistoryOpen(false)} title={historyTitle} size="lg">
        <div className="overflow-x-auto max-h-96">
          <table className="w-full text-xs">
            <thead className="bg-slate-50 uppercase text-slate-500">
              <tr>
                <th className="text-left p-2.5">Date</th>
                <th className="text-left p-2.5">Medicine / Batch</th>
                <th className="text-right p-2.5">Change</th>
                <th className="text-right p-2.5">Balance</th>
                <th className="text-left p-2.5">Notes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {historyRows.length === 0 ? (
                <tr><td colSpan={5} className="p-6 text-center text-slate-400">No stock history recorded yet.</td></tr>
              ) : (
                historyRows.map((h) => (
                  <tr key={h.id}>
                    <td className="p-2.5 text-slate-500">{formatDateTime(h.created_at)}</td>
                    <td className="p-2.5 font-medium">{h.medicine_name} <span className="font-mono text-slate-500">({h.batch_number})</span></td>
                    <td className={`p-2.5 text-right font-semibold tabular-nums ${h.quantity_change >= 0 ? 'text-brand-700' : 'text-rose-600'}`}>
                      {h.quantity_change > 0 ? `+${h.quantity_change}` : h.quantity_change}
                    </td>
                    <td className="p-2.5 text-right font-semibold tabular-nums">{h.balance_after}</td>
                    <td className="p-2.5 text-slate-500">{h.notes}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </Modal>
    </div>
  );
}
