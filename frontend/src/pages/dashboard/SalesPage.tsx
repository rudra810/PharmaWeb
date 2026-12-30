import { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { Ban, Download, RotateCcw, Search, Share2 } from 'lucide-react';
import { apiRequest, downloadFile } from '../../lib/api';
import { formatDateTime, formatINR } from '../../lib/format';
import { Badge, Button, Card, Input, LoadingState, Modal, PageHeader } from '../../components/ui';

export default function SalesPage() {
  const [sales, setSales] = useState<any[]>([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState<any>(null);
  const [cancelReason, setCancelReason] = useState('Customer requested cancellation');
  const [cancelTarget, setCancelTarget] = useState<any>(null);
  const [returnTarget, setReturnTarget] = useState<any>(null);
  const [returnQtys, setReturnQtys] = useState<Record<string, number>>({});

  const load = async (q = search) => {
    try {
      const data = await apiRequest(`/billing/sales?search=${encodeURIComponent(q)}`);
      setSales(data);
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load('');
  }, []);

  const handleCancel = async () => {
    try {
      await apiRequest(`/billing/sales/${cancelTarget.id}/cancel`, {
        method: 'POST',
        body: JSON.stringify({ reason: cancelReason }),
      });
      toast.success(`Invoice ${cancelTarget.invoice_number} cancelled & stock restored.`);
      setCancelTarget(null);
      load();
    } catch (err: any) {
      toast.error(err.message);
    }
  };

  const handleReturn = async () => {
    const items = Object.entries(returnQtys)
      .filter(([, q]) => q > 0)
      .map(([sale_item_id, quantity]) => ({ sale_item_id, quantity }));
    if (!items.length) {
      toast.error('Enter return quantity for at least one item.');
      return;
    }
    try {
      const res = await apiRequest(`/billing/sales/${returnTarget.id}/returns`, {
        method: 'POST',
        body: JSON.stringify({ reason: 'Customer return', items }),
      });
      toast.success(`Return ${res.return_number} processed (Refund: ${formatINR(res.refund_amount)}).`);
      setReturnTarget(null);
      setReturnQtys({});
      load();
    } catch (err: any) {
      toast.error(err.message);
    }
  };

  const shareWA = (s: any) => {
    const msg = `Invoice ${s.invoice_number} | Amount: ₹${s.grand_total.toFixed(2)} | Customer: ${s.customer_name}`;
    window.open(`https://wa.me/?text=${encodeURIComponent(msg)}`, '_blank', 'noopener,noreferrer');
  };

  return (
    <div className="space-y-6">
      <PageHeader title="Sales & Invoices" subtitle="Complete invoice history, PDF downloads, cancellations, and sales returns." />

      <Card className="overflow-hidden">
        <div className="p-4 border-b border-slate-100">
          <div className="relative max-w-md">
            <Search className="h-4 w-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <Input
              className="pl-9"
              placeholder="Search invoice number, customer, phone..."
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
                  <th className="text-left px-5 py-3">Invoice</th>
                  <th className="text-left px-5 py-3">Customer</th>
                  <th className="text-left px-5 py-3">Date</th>
                  <th className="text-left px-5 py-3">Payment</th>
                  <th className="text-right px-5 py-3">Total</th>
                  <th className="text-left px-5 py-3">Status</th>
                  <th className="text-right px-5 py-3">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {sales.length === 0 ? (
                  <tr><td colSpan={7} className="px-5 py-10 text-center text-slate-400">No sales invoices yet.</td></tr>
                ) : (
                  sales.map((s) => (
                    <tr key={s.id} className="hover:bg-slate-50/70">
                      <td className="px-5 py-3 font-semibold text-brand-900">
                        <button onClick={() => setSelected(s)} className="hover:underline">{s.invoice_number}</button>
                      </td>
                      <td className="px-5 py-3 text-slate-700">{s.customer_name}</td>
                      <td className="px-5 py-3 text-xs text-slate-500">{formatDateTime(s.created_at)}</td>
                      <td className="px-5 py-3 uppercase text-xs font-medium text-slate-600">{s.payment_method}</td>
                      <td className="px-5 py-3 text-right font-bold tabular-nums">{formatINR(s.grand_total)}</td>
                      <td className="px-5 py-3"><Badge status={s.status}>{s.status.replace('_', ' ')}</Badge></td>
                      <td className="px-5 py-3 text-right whitespace-nowrap">
                        <Button variant="ghost" size="sm" title="Download PDF" onClick={() => downloadFile(`/billing/sales/${s.id}/pdf`, `${s.invoice_number}.pdf`)}>
                          <Download className="h-3.5 w-3.5" />
                        </Button>
                        <Button variant="ghost" size="sm" title="Share WhatsApp" onClick={() => shareWA(s)}>
                          <Share2 className="h-3.5 w-3.5" />
                        </Button>
                        {s.status !== 'cancelled' && s.status !== 'returned' && (
                          <>
                            <Button variant="ghost" size="sm" title="Sales Return" onClick={() => { setReturnTarget(s); setReturnQtys({}); }}>
                              <RotateCcw className="h-3.5 w-3.5 text-amber-600" />
                            </Button>
                            <Button variant="ghost" size="sm" title="Cancel Invoice" onClick={() => setCancelTarget(s)}>
                              <Ban className="h-3.5 w-3.5 text-rose-500" />
                            </Button>
                          </>
                        )}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Modal open={!!selected} onClose={() => setSelected(null)} title={`Invoice ${selected?.invoice_number || ''}`} size="lg">
        {selected && (
          <div className="space-y-4 text-sm">
            <div className="grid sm:grid-cols-3 gap-3 bg-slate-50 p-4 rounded-xl">
              <div><span className="text-xs text-slate-500 block">Customer</span><strong>{selected.customer_name}</strong></div>
              <div><span className="text-xs text-slate-500 block">Tax Mode</span>{selected.tax_mode} ({selected.pricing_mode})</div>
              <div><span className="text-xs text-slate-500 block">Grand Total</span><strong className="text-brand-800">{formatINR(selected.grand_total)}</strong></div>
            </div>
            <table className="w-full text-xs border border-slate-200 rounded-xl overflow-hidden">
              <thead className="bg-slate-50">
                <tr>
                  <th className="text-left p-2.5">Medicine</th>
                  <th className="text-left p-2.5">Batch</th>
                  <th className="text-right p-2.5">Qty</th>
                  <th className="text-right p-2.5">Returned</th>
                  <th className="text-right p-2.5">Total</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {selected.items.map((it: any) => (
                  <tr key={it.id}>
                    <td className="p-2.5 font-medium">{it.medicine_name}</td>
                    <td className="p-2.5 font-mono">{it.batch_number}</td>
                    <td className="p-2.5 text-right">{it.quantity}</td>
                    <td className="p-2.5 text-right text-amber-700">{it.returned_qty}</td>
                    <td className="p-2.5 text-right font-semibold tabular-nums">{formatINR(it.line_total)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Modal>

      <Modal open={!!cancelTarget} onClose={() => setCancelTarget(null)} title="Cancel Invoice">
        <div className="space-y-4">
          <p className="text-sm text-slate-600">
            Cancelling <strong>{cancelTarget?.invoice_number}</strong> restores all unreturned quantities back into batch stock and logs an audit entry.
          </p>
          <Input label="Cancellation Reason" value={cancelReason} onChange={(e) => setCancelReason(e.target.value)} />
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setCancelTarget(null)}>Back</Button>
            <Button variant="danger" onClick={handleCancel}>Confirm Cancellation</Button>
          </div>
        </div>
      </Modal>

      <Modal open={!!returnTarget} onClose={() => setReturnTarget(null)} title={`Sales Return: ${returnTarget?.invoice_number || ''}`}>
        {returnTarget && (
          <div className="space-y-4">
            <p className="text-xs text-slate-500">Enter quantities to return to inventory.</p>
            {returnTarget.items.map((it: any) => {
              const maxRet = it.quantity - it.returned_qty;
              return (
                <div key={it.id} className="flex items-center justify-between gap-3 p-3 rounded-xl bg-slate-50 border border-slate-200 text-sm">
                  <div>
                    <p className="font-semibold">{it.medicine_name}</p>
                    <p className="text-xs text-slate-500">Batch {it.batch_number} • Returnable: {maxRet}</p>
                  </div>
                  <input
                    type="number"
                    min={0}
                    max={maxRet}
                    className="w-20 text-right rounded-lg border border-slate-300 px-2 py-1"
                    value={returnQtys[it.id] || 0}
                    onChange={(e) => setReturnQtys({ ...returnQtys, [it.id]: Math.min(maxRet, Math.max(0, Number(e.target.value))) })}
                  />
                </div>
              );
            })}
            <div className="flex justify-end gap-2">
              <Button variant="outline" onClick={() => setReturnTarget(null)}>Cancel</Button>
              <Button onClick={handleReturn}>Process Return</Button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
