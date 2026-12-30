import { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { Plus } from 'lucide-react';
import { apiRequest } from '../../lib/api';
import { formatDate, formatINR } from '../../lib/format';
import { Badge, Button, Card, Input, LoadingState, Modal, PageHeader, Select } from '../../components/ui';

export default function PurchasesPage() {
  const [purchases, setPurchases] = useState<any[]>([]);
  const [suppliers, setSuppliers] = useState<any[]>([]);
  const [meds, setMeds] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [modalOpen, setModalOpen] = useState(false);

  const [form, setForm] = useState({
    supplier_id: '',
    supplier_invoice_no: '',
    purchase_date: new Date().toISOString().slice(0, 10),
    payment_status: 'paid',
    medicine_id: '',
    batch_number: '',
    expiry_date: '',
    quantity: '50',
    purchase_price: '0',
    selling_price: '0',
    mrp: '0',
    gst_rate: '12',
  });

  const load = async () => {
    try {
      const [p, s, m] = await Promise.all([
        apiRequest('/purchases'),
        apiRequest('/suppliers'),
        apiRequest('/inventory/medicines'),
      ]);
      setPurchases(p);
      setSuppliers(s);
      setMeds(m);
      setForm((prev) => ({
        ...prev,
        supplier_id: prev.supplier_id || s[0]?.id || '',
        medicine_id: prev.medicine_id || m[0]?.id || '',
      }));
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest('/purchases', {
        method: 'POST',
        body: JSON.stringify({
          supplier_id: form.supplier_id || null,
          supplier_invoice_no: form.supplier_invoice_no,
          purchase_date: form.purchase_date,
          payment_status: form.payment_status,
          items: [
            {
              medicine_id: form.medicine_id,
              batch_number: form.batch_number,
              expiry_date: form.expiry_date,
              quantity: Number(form.quantity),
              purchase_price: Number(form.purchase_price),
              selling_price: Number(form.selling_price),
              mrp: Number(form.mrp || form.selling_price),
              gst_rate: Number(form.gst_rate),
            },
          ],
        }),
      });
      toast.success('Purchase recorded & batch stock updated.');
      setModalOpen(false);
      load();
    } catch (err: any) {
      toast.error(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Purchases & Stock Inward"
        subtitle="Record supplier invoices and automatically create or replenish batch inventory."
        actions={<Button onClick={() => setModalOpen(true)}><Plus className="h-4 w-4" /> Record Purchase</Button>}
      />

      <Card className="overflow-hidden">
        {loading ? (
          <LoadingState />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                <tr>
                  <th className="text-left px-5 py-3">Date</th>
                  <th className="text-left px-5 py-3">Supplier</th>
                  <th className="text-left px-5 py-3">Invoice No</th>
                  <th className="text-right px-5 py-3">GST</th>
                  <th className="text-right px-5 py-3">Total</th>
                  <th className="text-left px-5 py-3">Payment</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {purchases.length === 0 ? (
                  <tr><td colSpan={6} className="px-5 py-10 text-center text-slate-400">No purchases recorded yet.</td></tr>
                ) : (
                  purchases.map((p) => (
                    <tr key={p.id} className="hover:bg-slate-50/70">
                      <td className="px-5 py-3 text-slate-600">{formatDate(p.purchase_date)}</td>
                      <td className="px-5 py-3 font-medium text-brand-950">{p.supplier_name}</td>
                      <td className="px-5 py-3 font-mono text-xs">{p.supplier_invoice_no || '—'}</td>
                      <td className="px-5 py-3 text-right tabular-nums text-slate-600">{formatINR(p.gst_total)}</td>
                      <td className="px-5 py-3 text-right font-bold tabular-nums">{formatINR(p.total_amount)}</td>
                      <td className="px-5 py-3"><Badge status={p.payment_status}>{p.payment_status}</Badge></td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Record Stock Purchase" size="lg">
        <form onSubmit={submit} className="space-y-4">
          <div className="grid sm:grid-cols-2 gap-4">
            <Select label="Supplier" value={form.supplier_id} onChange={(e) => setForm({ ...form, supplier_id: e.target.value })}>
              <option value="">Direct Purchase</option>
              {suppliers.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
            </Select>
            <Input label="Supplier Invoice No" value={form.supplier_invoice_no} onChange={(e) => setForm({ ...form, supplier_invoice_no: e.target.value })} />
            <Input label="Purchase Date" type="date" value={form.purchase_date} onChange={(e) => setForm({ ...form, purchase_date: e.target.value })} required />
            <Select label="Payment Status" value={form.payment_status} onChange={(e) => setForm({ ...form, payment_status: e.target.value })}>
              <option value="paid">Paid</option>
              <option value="pending">Pending</option>
            </Select>
            <Select label="Medicine *" value={form.medicine_id} onChange={(e) => setForm({ ...form, medicine_id: e.target.value })} required>
              {meds.map((m) => <option key={m.id} value={m.id}>{m.brand_name}</option>)}
            </Select>
            <Input label="Batch Number *" value={form.batch_number} onChange={(e) => setForm({ ...form, batch_number: e.target.value })} required />
            <Input label="Expiry Date *" type="date" value={form.expiry_date} onChange={(e) => setForm({ ...form, expiry_date: e.target.value })} required />
            <Input label="Quantity *" type="number" min={1} value={form.quantity} onChange={(e) => setForm({ ...form, quantity: e.target.value })} required />
            <Input label="Purchase Price (₹)" type="number" step="0.01" value={form.purchase_price} onChange={(e) => setForm({ ...form, purchase_price: e.target.value })} required />
            <Input label="Selling Price (₹)" type="number" step="0.01" value={form.selling_price} onChange={(e) => setForm({ ...form, selling_price: e.target.value })} required />
            <Input label="MRP (₹)" type="number" step="0.01" value={form.mrp} onChange={(e) => setForm({ ...form, mrp: e.target.value })} />
            <Input label="GST Rate (%)" type="number" value={form.gst_rate} onChange={(e) => setForm({ ...form, gst_rate: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setModalOpen(false)}>Cancel</Button>
            <Button type="submit">Save Purchase</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
