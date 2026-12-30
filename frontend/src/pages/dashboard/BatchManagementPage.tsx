import { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { History, Plus, SlidersHorizontal } from 'lucide-react';
import { apiRequest } from '../../lib/api';
import { formatDate, formatDateTime, formatINR } from '../../lib/format';
import { Badge, Button, Card, Input, LoadingState, Modal, PageHeader, Select } from '../../components/ui';

export default function BatchManagementPage() {
  const [batches, setBatches] = useState<any[]>([]);
  const [meds, setMeds] = useState<any[]>([]);
  const [txs, setTxs] = useState<any[]>([]);
  const [filter, setFilter] = useState('all');
  const [loading, setLoading] = useState(true);
  const [addModal, setAddModal] = useState(false);
  const [adjustBatch, setAdjustBatch] = useState<any>(null);
  const [txModal, setTxModal] = useState(false);

  const [form, setForm] = useState({
    medicine_id: '',
    batch_number: '',
    expiry_date: '',
    purchase_price: '0',
    selling_price: '0',
    mrp: '0',
    available_qty: '50',
    min_stock_threshold: '10',
    rack_location: '',
  });
  const [adjForm, setAdjForm] = useState({ quantity_change: '0', reason: 'Stock count correction' });

  const load = async (f = filter) => {
    try {
      const [b, m] = await Promise.all([
        apiRequest(`/inventory/batches?filter_type=${f}`),
        apiRequest('/inventory/medicines'),
      ]);
      setBatches(b);
      setMeds(m);
      if (m.length && !form.medicine_id) {
        setForm((prev) => ({ ...prev, medicine_id: m[0].id }));
      }
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(filter);
  }, [filter]);

  const handleAddBatch = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest('/inventory/batches', {
        method: 'POST',
        body: JSON.stringify({
          ...form,
          purchase_price: Number(form.purchase_price),
          selling_price: Number(form.selling_price),
          mrp: Number(form.mrp || form.selling_price),
          available_qty: Number(form.available_qty),
          min_stock_threshold: Number(form.min_stock_threshold),
        }),
      });
      toast.success('Batch stock added.');
      setAddModal(false);
      setForm({ ...form, batch_number: '', expiry_date: '', available_qty: '50' });
      load();
    } catch (err: any) {
      toast.error(err.message);
    }
  };

  const handleAdjust = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest(`/inventory/batches/${adjustBatch.id}/adjust`, {
        method: 'POST',
        body: JSON.stringify({
          quantity_change: Number(adjForm.quantity_change),
          reason: adjForm.reason,
        }),
      });
      toast.success('Batch quantity adjusted.');
      setAdjustBatch(null);
      load();
    } catch (err: any) {
      toast.error(err.message);
    }
  };

  const openHistory = async (batchId = '') => {
    const data = await apiRequest(`/inventory/transactions?batch_id=${batchId}`);
    setTxs(data);
    setTxModal(true);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Batch Management & Expiry"
        subtitle="Track batch numbers, expiry dates, stock thresholds, and immutable stock movement history."
        actions={
          <>
            <Button variant="outline" size="sm" onClick={() => openHistory('')}>
              <History className="h-4 w-4" /> Stock Ledger
            </Button>
            <Button size="sm" onClick={() => setAddModal(true)}>
              <Plus className="h-4 w-4" /> Add Batch Stock
            </Button>
          </>
        }
      />

      <div className="flex flex-wrap gap-2">
        {[
          { id: 'all', label: 'All Batches' },
          { id: 'near_expiry', label: 'Near Expiry (90d)' },
          { id: 'expired', label: 'Expired' },
          { id: 'low_stock', label: 'Low Stock' },
        ].map((t) => (
          <button
            key={t.id}
            onClick={() => setFilter(t.id)}
            className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold border transition-colors ${
              filter === t.id
                ? 'bg-brand-600 text-white border-brand-600'
                : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      <Card className="overflow-hidden">
        {loading ? (
          <LoadingState />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                <tr>
                  <th className="text-left px-5 py-3">Medicine</th>
                  <th className="text-left px-5 py-3">Batch No</th>
                  <th className="text-left px-5 py-3">Expiry</th>
                  <th className="text-right px-5 py-3">Cost / Sell / MRP</th>
                  <th className="text-right px-5 py-3">Qty</th>
                  <th className="text-left px-5 py-3">Status</th>
                  <th className="text-right px-5 py-3">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {batches.length === 0 ? (
                  <tr><td colSpan={7} className="px-5 py-10 text-center text-slate-400">No batches found for this filter.</td></tr>
                ) : (
                  batches.map((b) => (
                    <tr key={b.id} className="hover:bg-slate-50/70">
                      <td className="px-5 py-3">
                        <div className="font-semibold text-brand-950">{b.medicine_name}</div>
                        <div className="text-xs text-slate-500">{b.generic_name}</div>
                      </td>
                      <td className="px-5 py-3 font-mono text-xs">{b.batch_number}</td>
                      <td className="px-5 py-3 text-xs">{formatDate(b.expiry_date)}</td>
                      <td className="px-5 py-3 text-right text-xs tabular-nums">
                        {formatINR(b.purchase_price)} / <strong>{formatINR(b.selling_price)}</strong> / {formatINR(b.mrp)}
                      </td>
                      <td className="px-5 py-3 text-right font-bold tabular-nums">{b.available_qty}</td>
                      <td className="px-5 py-3">
                        <Badge status={b.expiry_status}>{b.expiry_status.replace('_', ' ')}</Badge>
                      </td>
                      <td className="px-5 py-3 text-right whitespace-nowrap">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => {
                            setAdjustBatch(b);
                            setAdjForm({ quantity_change: '0', reason: 'Stock count correction' });
                          }}
                        >
                          <SlidersHorizontal className="h-3.5 w-3.5" /> Adjust
                        </Button>
                        <Button variant="ghost" size="sm" onClick={() => openHistory(b.id)}>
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

      <Modal open={addModal} onClose={() => setAddModal(false)} title="Add Batch Stock">
        <form onSubmit={handleAddBatch} className="space-y-4">
          <Select label="Medicine *" value={form.medicine_id} onChange={(e) => setForm({ ...form, medicine_id: e.target.value })} required>
            {meds.map((m) => <option key={m.id} value={m.id}>{m.brand_name} ({m.strength})</option>)}
          </Select>
          <div className="grid grid-cols-2 gap-4">
            <Input label="Batch Number *" value={form.batch_number} onChange={(e) => setForm({ ...form, batch_number: e.target.value })} required />
            <Input label="Expiry Date *" type="date" value={form.expiry_date} onChange={(e) => setForm({ ...form, expiry_date: e.target.value })} required />
            <Input label="Purchase Price (₹)" type="number" step="0.01" value={form.purchase_price} onChange={(e) => setForm({ ...form, purchase_price: e.target.value })} required />
            <Input label="Selling Price (₹)" type="number" step="0.01" value={form.selling_price} onChange={(e) => setForm({ ...form, selling_price: e.target.value })} required />
            <Input label="MRP (₹)" type="number" step="0.01" value={form.mrp} onChange={(e) => setForm({ ...form, mrp: e.target.value })} />
            <Input label="Quantity *" type="number" min={0} value={form.available_qty} onChange={(e) => setForm({ ...form, available_qty: e.target.value })} required />
            <Input label="Min Stock Alert" type="number" min={0} value={form.min_stock_threshold} onChange={(e) => setForm({ ...form, min_stock_threshold: e.target.value })} />
            <Input label="Rack Location" value={form.rack_location} onChange={(e) => setForm({ ...form, rack_location: e.target.value })} placeholder="A-02" />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setAddModal(false)}>Cancel</Button>
            <Button type="submit">Add Stock</Button>
          </div>
        </form>
      </Modal>

      <Modal open={!!adjustBatch} onClose={() => setAdjustBatch(null)} title={`Adjust Stock: ${adjustBatch?.batch_number || ''}`}>
        <form onSubmit={handleAdjust} className="space-y-4">
          <p className="text-sm text-slate-600">Current quantity: <strong>{adjustBatch?.available_qty}</strong>. Use negative numbers to deduct damaged/lost units.</p>
          <Input label="Quantity Change (+ / -)" type="number" value={adjForm.quantity_change} onChange={(e) => setAdjForm({ ...adjForm, quantity_change: e.target.value })} required />
          <Input label="Reason" value={adjForm.reason} onChange={(e) => setAdjForm({ ...adjForm, reason: e.target.value })} required />
          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={() => setAdjustBatch(null)}>Cancel</Button>
            <Button type="submit">Apply Adjustment</Button>
          </div>
        </form>
      </Modal>

      <Modal open={txModal} onClose={() => setTxModal(false)} title="Batch Stock Movement History" size="lg">
        <div className="overflow-x-auto max-h-96">
          <table className="w-full text-xs">
            <thead className="bg-slate-50 uppercase text-slate-500">
              <tr>
                <th className="text-left p-2.5">Date</th>
                <th className="text-left p-2.5">Medicine / Batch</th>
                <th className="text-left p-2.5">Type</th>
                <th className="text-right p-2.5">Change</th>
                <th className="text-right p-2.5">Balance</th>
                <th className="text-left p-2.5">Notes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {txs.map((t) => (
                <tr key={t.id}>
                  <td className="p-2.5 text-slate-500">{formatDateTime(t.created_at)}</td>
                  <td className="p-2.5 font-medium">{t.medicine_name} <span className="font-mono text-slate-500">({t.batch_number})</span></td>
                  <td className="p-2.5 uppercase">{t.tx_type}</td>
                  <td className={`p-2.5 text-right font-bold tabular-nums ${t.quantity_change >= 0 ? 'text-emerald-700' : 'text-rose-600'}`}>
                    {t.quantity_change > 0 ? `+${t.quantity_change}` : t.quantity_change}
                  </td>
                  <td className="p-2.5 text-right font-semibold tabular-nums">{t.balance_after}</td>
                  <td className="p-2.5 text-slate-500">{t.notes}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Modal>
    </div>
  );
}
