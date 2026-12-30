import { useEffect, useMemo, useState } from 'react';
import { toast } from 'sonner';
import {
  CheckCircle2,
  Download,
  Plus,
  Printer,
  Search,
  Share2,
  Trash2,
} from 'lucide-react';
import { apiRequest, downloadFile } from '../../lib/api';
import { formatDate, formatINR } from '../../lib/format';
import { Badge, Button, Card, Input, Modal, PageHeader, Select } from '../../components/ui';

interface CartLine {
  medicine_id: string;
  brand_name: string;
  hsn_code: string;
  gst_rate: number;
  batch_id: string; // '' = FEFO auto
  batch_label: string;
  available_qty: number;
  quantity: number;
  unit_price: number;
  discount_percent: number;
  batches: any[];
}

function calcLine(line: CartLine, pricingMode: string, taxMode: string) {
  const gross = line.unit_price * line.quantity;
  const disc = gross * (line.discount_percent / 100);
  const afterDisc = gross - disc;
  const div = 1 + line.gst_rate / 100;
  let taxable = afterDisc;
  let gst = 0;
  let total = afterDisc;
  if (pricingMode === 'inclusive') {
    taxable = line.gst_rate > 0 ? afterDisc / div : afterDisc;
    gst = afterDisc - taxable;
    total = afterDisc;
  } else {
    taxable = afterDisc;
    gst = taxable * (line.gst_rate / 100);
    total = taxable + gst;
  }
  const cgst = taxMode === 'intra_state' ? gst / 2 : 0;
  const sgst = taxMode === 'intra_state' ? gst / 2 : 0;
  const igst = taxMode === 'inter_state' ? gst : 0;
  return { gross, disc, taxable, cgst, sgst, igst, total };
}

export default function PosBillingPage() {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<any[]>([]);
  const [cart, setCart] = useState<CartLine[]>([]);
  const [customerName, setCustomerName] = useState('Walk-in Customer');
  const [customerPhone, setCustomerPhone] = useState('');
  const [customerGstin, setCustomerGstin] = useState('');
  const [taxMode, setTaxMode] = useState<'intra_state' | 'inter_state'>('intra_state');
  const [pricingMode, setPricingMode] = useState<'inclusive' | 'exclusive'>('inclusive');
  const [paymentMethod, setPaymentMethod] = useState('cash');
  const [notes, setNotes] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [idempotencyKey, setIdempotencyKey] = useState(() => crypto.randomUUID());
  const [completedSale, setCompletedSale] = useState<any>(null);

  const searchMeds = async (q: string) => {
    try {
      const data = await apiRequest(`/billing/pos/search?q=${encodeURIComponent(q)}`);
      setResults(data);
    } catch (e: any) {
      toast.error(e.message);
    }
  };

  useEffect(() => {
    searchMeds('');
  }, []);

  const addToCart = (med: any) => {
    if (!med.batches?.length) {
      toast.error(`${med.brand_name} has no available non-expired stock.`);
      return;
    }
    const existingIdx = cart.findIndex((c) => c.medicine_id === med.id);
    if (existingIdx >= 0) {
      const next = [...cart];
      next[existingIdx].quantity += 1;
      setCart(next);
      return;
    }
    const first = med.batches[0];
    setCart((prev) => [
      ...prev,
      {
        medicine_id: med.id,
        brand_name: med.brand_name,
        hsn_code: med.hsn_code || '3004',
        gst_rate: Number(med.gst_rate),
        batch_id: '', // Default FEFO auto allocation
        batch_label: `FEFO Auto (${first.batch_number})`,
        available_qty: med.available_qty,
        quantity: 1,
        unit_price: Number(first.selling_price),
        discount_percent: 0,
        batches: med.batches,
      },
    ]);
  };

  const totals = useMemo(() => {
    let subtotal = 0, discount = 0, taxable = 0, cgst = 0, sgst = 0, igst = 0, rawTotal = 0;
    for (const line of cart) {
      const c = calcLine(line, pricingMode, taxMode);
      subtotal += c.gross;
      discount += c.disc;
      taxable += c.taxable;
      cgst += c.cgst;
      sgst += c.sgst;
      igst += c.igst;
      rawTotal += c.total;
    }
    const grand = Math.round(rawTotal);
    const roundOff = grand - rawTotal;
    return { subtotal, discount, taxable, cgst, sgst, igst, roundOff, grand };
  }, [cart, pricingMode, taxMode]);

  const submitSale = async () => {
    if (!cart.length) {
      toast.error('Add at least one medicine to generate a bill.');
      return;
    }
    setSubmitting(true);
    try {
      const sale = await apiRequest('/billing/sales', {
        method: 'POST',
        body: JSON.stringify({
          customer_name: customerName || 'Walk-in Customer',
          customer_phone: customerPhone,
          customer_gstin: customerGstin,
          tax_mode: taxMode,
          pricing_mode: pricingMode,
          payment_method: paymentMethod,
          idempotency_key: idempotencyKey,
          notes,
          items: cart.map((c) => ({
            medicine_id: c.medicine_id,
            batch_id: c.batch_id || null,
            quantity: Number(c.quantity),
            unit_price: Number(c.unit_price),
            discount_percent: Number(c.discount_percent),
          })),
        }),
      });
      setCompletedSale(sale);
      setCart([]);
      setCustomerName('Walk-in Customer');
      setCustomerPhone('');
      setCustomerGstin('');
      setNotes('');
      setIdempotencyKey(crypto.randomUUID());
      searchMeds(query);
      toast.success(`Invoice ${sale.invoice_number} created!`);
    } catch (err: any) {
      toast.error(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const shareWhatsApp = (sale: any) => {
    const text = `Invoice ${sale.invoice_number}\nCustomer: ${sale.customer_name}\nTotal: ₹${sale.grand_total.toFixed(2)}\nPayment: ${sale.payment_method.toUpperCase()}\nItems: ${sale.items.map((i: any) => `${i.medicine_name} x${i.quantity}`).join(', ')}`;
    const phone = (sale.customer_phone || '').replace(/\D/g, '');
    const waUrl = phone
      ? `https://wa.me/${phone.length === 10 ? `91${phone}` : phone}?text=${encodeURIComponent(text)}`
      : `https://wa.me/?text=${encodeURIComponent(text)}`;
    window.open(waUrl, '_blank', 'noopener,noreferrer');
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="GST Billing / POS"
        subtitle="Fast FEFO batch allocation, barcode lookup, configurable CGST/SGST/IGST, and atomic stock deduction."
      />

      <div className="grid xl:grid-cols-12 gap-6 items-start">
        {/* Left: Medicine Search & Quick Add */}
        <Card className="xl:col-span-5 p-5 space-y-4">
          <div className="relative">
            <Search className="h-4 w-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <Input
              className="pl-9"
              placeholder="Search brand, generic, or scan barcode..."
              value={query}
              onChange={(e) => {
                setQuery(e.target.value);
                searchMeds(e.target.value);
              }}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && results.length === 1) {
                  e.preventDefault();
                  addToCart(results[0]);
                }
              }}
            />
          </div>

          <div className="space-y-2 max-h-[540px] overflow-y-auto pr-1">
            {results.length === 0 ? (
              <p className="text-sm text-slate-400 text-center py-8">No matching medicines found.</p>
            ) : (
              results.map((med) => (
                <div
                  key={med.id}
                  className="p-3.5 rounded-xl border border-slate-200 hover:border-brand-300 bg-white flex items-center justify-between gap-3 transition-colors"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <p className="font-semibold text-sm text-brand-950 truncate">{med.brand_name}</p>
                      <span className="text-[10px] font-medium px-1.5 py-0.5 rounded bg-slate-100 text-slate-600">
                        GST {med.gst_rate}%
                      </span>
                    </div>
                    <p className="text-xs text-slate-500 truncate">
                      {med.generic_name || med.strength} • Stock: <strong className={med.available_qty > 0 ? 'text-emerald-700' : 'text-rose-600'}>{med.available_qty}</strong>
                    </p>
                    {med.batches?.[0] && (
                      <p className="text-[11px] text-slate-400">
                        Next exp: {formatDate(med.batches[0].expiry_date)} • ₹{med.batches[0].selling_price}
                      </p>
                    )}
                  </div>
                  <Button
                    size="sm"
                    variant={med.available_qty > 0 ? 'primary' : 'outline'}
                    disabled={med.available_qty <= 0}
                    onClick={() => addToCart(med)}
                  >
                    <Plus className="h-3.5 w-3.5" /> Add
                  </Button>
                </div>
              ))
            )}
          </div>
        </Card>

        {/* Right: Invoice Cart & Checkout */}
        <Card className="xl:col-span-7 p-5 space-y-5">
          <div className="grid sm:grid-cols-3 gap-3">
            <Input label="Customer Name" value={customerName} onChange={(e) => setCustomerName(e.target.value)} />
            <Input label="Phone (WhatsApp)" value={customerPhone} onChange={(e) => setCustomerPhone(e.target.value)} placeholder="10-digit mobile" />
            <Input label="Customer GSTIN" value={customerGstin} onChange={(e) => setCustomerGstin(e.target.value)} placeholder="Optional" />
          </div>

          <div className="grid sm:grid-cols-3 gap-3">
            <Select label="Tax Supply Type" value={taxMode} onChange={(e) => setTaxMode(e.target.value as any)}>
              <option value="intra_state">Intra-State (CGST + SGST)</option>
              <option value="inter_state">Inter-State (IGST)</option>
            </Select>
            <Select label="Pricing Mode" value={pricingMode} onChange={(e) => setPricingMode(e.target.value as any)}>
              <option value="inclusive">GST Inclusive</option>
              <option value="exclusive">GST Exclusive</option>
            </Select>
            <Select label="Payment Method" value={paymentMethod} onChange={(e) => setPaymentMethod(e.target.value)}>
              <option value="cash">Cash</option>
              <option value="upi">UPI</option>
              <option value="card">Card</option>
              <option value="credit">Credit</option>
            </Select>
          </div>

          {/* Cart Table */}
          <div className="overflow-x-auto border border-slate-200 rounded-xl">
            <table className="w-full text-xs">
              <thead className="bg-slate-50 uppercase text-slate-500">
                <tr>
                  <th className="text-left p-2.5">Item</th>
                  <th className="text-left p-2.5">Batch</th>
                  <th className="text-right p-2.5 w-16">Qty</th>
                  <th className="text-right p-2.5 w-20">Rate</th>
                  <th className="text-right p-2.5 w-16">Disc%</th>
                  <th className="text-right p-2.5">Total</th>
                  <th className="p-2.5 w-8"></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {cart.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="p-8 text-center text-slate-400">
                      Select medicines from the left panel to build the invoice.
                    </td>
                  </tr>
                ) : (
                  cart.map((line, idx) => {
                    const c = calcLine(line, pricingMode, taxMode);
                    return (
                      <tr key={line.medicine_id}>
                        <td className="p-2.5">
                          <div className="font-semibold text-brand-950">{line.brand_name}</div>
                          <div className="text-[10px] text-slate-400">HSN {line.hsn_code} • GST {line.gst_rate}%</div>
                        </td>
                        <td className="p-2.5">
                          <select
                            className="rounded-lg border border-slate-300 px-2 py-1 text-[11px] max-w-[140px]"
                            value={line.batch_id}
                            onChange={(e) => {
                              const next = [...cart];
                              const bid = e.target.value;
                              next[idx].batch_id = bid;
                              const chosen = line.batches.find((b) => b.id === bid);
                              if (chosen) next[idx].unit_price = Number(chosen.selling_price);
                              setCart(next);
                            }}
                          >
                            <option value="">FEFO Auto</option>
                            {line.batches.map((b) => (
                              <option key={b.id} value={b.id}>
                                {b.batch_number} ({b.available_qty})
                              </option>
                            ))}
                          </select>
                        </td>
                        <td className="p-2.5">
                          <input
                            type="number"
                            min={1}
                            className="w-14 text-right rounded-lg border border-slate-300 px-1.5 py-1"
                            value={line.quantity}
                            onChange={(e) => {
                              const next = [...cart];
                              next[idx].quantity = Math.max(1, Number(e.target.value));
                              setCart(next);
                            }}
                          />
                        </td>
                        <td className="p-2.5">
                          <input
                            type="number"
                            step="0.01"
                            min={0}
                            className="w-20 text-right rounded-lg border border-slate-300 px-1.5 py-1"
                            value={line.unit_price}
                            onChange={(e) => {
                              const next = [...cart];
                              next[idx].unit_price = Math.max(0, Number(e.target.value));
                              setCart(next);
                            }}
                          />
                        </td>
                        <td className="p-2.5">
                          <input
                            type="number"
                            min={0}
                            max={100}
                            className="w-14 text-right rounded-lg border border-slate-300 px-1.5 py-1"
                            value={line.discount_percent}
                            onChange={(e) => {
                              const next = [...cart];
                              next[idx].discount_percent = Math.min(100, Math.max(0, Number(e.target.value)));
                              setCart(next);
                            }}
                          />
                        </td>
                        <td className="p-2.5 text-right font-semibold tabular-nums">{formatINR(c.total)}</td>
                        <td className="p-2.5 text-right">
                          <button onClick={() => setCart(cart.filter((_, i) => i !== idx))} className="text-rose-500 hover:text-rose-700">
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </td>
                      </tr>
                    );
                  })
                )}
              </tbody>
            </table>
          </div>

          {/* Totals Summary */}
          <div className="bg-brand-50/60 border border-brand-100 rounded-2xl p-4 space-y-2 text-sm">
            <div className="flex justify-between text-slate-600"><span>Subtotal</span><span className="tabular-nums">{formatINR(totals.subtotal)}</span></div>
            <div className="flex justify-between text-slate-600"><span>Discount</span><span className="tabular-nums">- {formatINR(totals.discount)}</span></div>
            <div className="flex justify-between text-slate-600"><span>Taxable Value</span><span className="tabular-nums">{formatINR(totals.taxable)}</span></div>
            {taxMode === 'intra_state' ? (
              <>
                <div className="flex justify-between text-slate-600"><span>CGST</span><span className="tabular-nums">{formatINR(totals.cgst)}</span></div>
                <div className="flex justify-between text-slate-600"><span>SGST</span><span className="tabular-nums">{formatINR(totals.sgst)}</span></div>
              </>
            ) : (
              <div className="flex justify-between text-slate-600"><span>IGST</span><span className="tabular-nums">{formatINR(totals.igst)}</span></div>
            )}
            <div className="flex justify-between text-slate-500 text-xs"><span>Round Off</span><span className="tabular-nums">{formatINR(totals.roundOff)}</span></div>
            <div className="flex justify-between text-lg font-extrabold text-brand-950 pt-2 border-t border-brand-200">
              <span>Grand Total</span>
              <span className="tabular-nums">{formatINR(totals.grand)}</span>
            </div>
          </div>

          <div className="flex flex-col sm:flex-row gap-3 items-center justify-between">
            <p className="text-[11px] text-slate-500">
              Verify GST rates and invoice formats with a qualified Indian GST professional.
            </p>
            <Button size="lg" loading={submitting} disabled={!cart.length} onClick={submitSale} className="w-full sm:w-auto">
              Generate GST Invoice ({formatINR(totals.grand)})
            </Button>
          </div>
        </Card>
      </div>

      {/* Completed Invoice Modal (Thermal Receipt + PDF + WhatsApp) */}
      <Modal open={!!completedSale} onClose={() => setCompletedSale(null)} title="Invoice Generated Successfully" size="md">
        {completedSale && (
          <div className="space-y-5">
            <div className="flex items-center gap-3 p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-sm">
              <CheckCircle2 className="h-5 w-5 shrink-0" />
              <div>
                <strong>{completedSale.invoice_number}</strong> saved &amp; batch inventory deducted atomically.
              </div>
            </div>

            <div className="thermal-sheet border border-dashed border-slate-300 rounded-xl p-4 bg-white text-xs space-y-2">
              <div className="text-center border-b border-slate-200 pb-2">
                <p className="font-bold text-sm text-brand-950">TAX INVOICE</p>
                <p>{completedSale.invoice_number}</p>
                <p className="text-slate-500">{completedSale.customer_name} {completedSale.customer_phone && `• ${completedSale.customer_phone}`}</p>
              </div>
              {completedSale.items.map((it: any) => (
                <div key={it.id} className="flex justify-between">
                  <span>{it.medicine_name} ({it.batch_number}) × {it.quantity}</span>
                  <span className="tabular-nums font-medium">{formatINR(it.line_total)}</span>
                </div>
              ))}
              <div className="border-t border-slate-200 pt-2 flex justify-between font-bold text-sm">
                <span>TOTAL</span>
                <span className="tabular-nums">{formatINR(completedSale.grand_total)}</span>
              </div>
              <div className="flex justify-between text-[11px] text-slate-500">
                <span>Payment: {completedSale.payment_method.toUpperCase()}</span>
                <Badge status={completedSale.status}>{completedSale.status}</Badge>
              </div>
            </div>

            <div className="flex flex-wrap gap-2 justify-end no-print">
              <Button variant="outline" size="sm" onClick={() => window.print()}>
                <Printer className="h-4 w-4" /> Thermal Print
              </Button>
              <Button variant="outline" size="sm" onClick={() => downloadFile(`/billing/sales/${completedSale.id}/pdf`, `${completedSale.invoice_number}.pdf`)}>
                <Download className="h-4 w-4" /> Download PDF
              </Button>
              <Button size="sm" onClick={() => shareWhatsApp(completedSale)}>
                <Share2 className="h-4 w-4" /> Share on WhatsApp
              </Button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
