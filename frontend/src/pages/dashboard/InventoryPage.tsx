import { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { AlertTriangle, Download, Search, Upload } from 'lucide-react';
import { apiRequest, downloadFile } from '../../lib/api';
import { formatDate } from '../../lib/format';
import { Badge, Button, Card, Input, LoadingState, PageHeader } from '../../components/ui';

export default function InventoryPage() {
  const [meds, setMeds] = useState<any[]>([]);
  const [alerts, setAlerts] = useState<any>({ expired: [], near_expiry: [], low_stock: [] });
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [importing, setImporting] = useState(false);

  const load = async (q = search) => {
    try {
      const [m, a] = await Promise.all([
        apiRequest(`/inventory/medicines?search=${encodeURIComponent(q)}`),
        apiRequest('/inventory/alerts'),
      ]);
      setMeds(m);
      setAlerts(a);
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load('');
  }, []);

  const handleImport = async (file: File) => {
    setImporting(true);
    const fd = new FormData();
    fd.append('file', file);
    try {
      const res = await apiRequest('/inventory/import', { method: 'POST', body: fd });
      toast.success(`Imported ${res.imported_medicines} medicines & ${res.imported_batches} batches.`);
      if (res.errors?.length) toast.warning(`${res.errors.length} row(s) skipped.`);
      load();
    } catch (err: any) {
      toast.error(err.message);
    } finally {
      setImporting(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Inventory Overview"
        subtitle="Real-time stock balances, low-stock alerts, expiry tracking, and CSV/Excel import-export."
        actions={
          <>
            <label className="cursor-pointer inline-flex items-center gap-2 px-4 py-2 text-sm font-medium rounded-xl border border-slate-300 bg-white text-slate-700 hover:bg-slate-50">
              <Upload className="h-4 w-4" /> {importing ? 'Importing...' : 'Import CSV / XLSX'}
              <input type="file" className="hidden" accept=".csv,.xlsx" onChange={(e) => e.target.files?.[0] && handleImport(e.target.files[0])} />
            </label>
            <Button variant="outline" size="md" onClick={() => downloadFile('/inventory/export', 'pharmaweb-inventory.csv')}>
              <Download className="h-4 w-4" /> Export CSV
            </Button>
          </>
        }
      />

      {/* Alert Cards */}
      <div className="grid md:grid-cols-3 gap-4">
        <Card className="p-4 border-rose-200 bg-rose-50/40">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase text-rose-700 flex items-center gap-1.5">
              <AlertTriangle className="h-3.5 w-3.5" /> Expired Batches
            </span>
            <span className="text-xl font-extrabold text-rose-800 tabular-nums">{alerts.expired.length}</span>
          </div>
          <p className="text-xs text-rose-700/80 mt-1">Automatically blocked from POS billing.</p>
        </Card>
        <Card className="p-4 border-amber-200 bg-amber-50/40">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase text-amber-800">Near Expiry (90 days)</span>
            <span className="text-xl font-extrabold text-amber-900 tabular-nums">{alerts.near_expiry.length}</span>
          </div>
          <p className="text-xs text-amber-800/80 mt-1">FEFO allocates these earliest non-expired batches first.</p>
        </Card>
        <Card className="p-4 border-brand-200 bg-brand-50/40">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase text-brand-800">Low Stock Batches</span>
            <span className="text-xl font-extrabold text-brand-900 tabular-nums">{alerts.low_stock.length}</span>
          </div>
          <p className="text-xs text-brand-800/80 mt-1">At or below minimum stock threshold.</p>
        </Card>
      </div>

      {/* Search & Table */}
      <Card className="overflow-hidden">
        <div className="p-4 border-b border-slate-100 flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1 max-w-md">
            <Search className="h-4 w-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <Input
              className="pl-9"
              placeholder="Search brand, generic, composition or barcode..."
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
                  <th className="text-left px-5 py-3">Medicine</th>
                  <th className="text-left px-5 py-3">Category</th>
                  <th className="text-left px-5 py-3">HSN / GST</th>
                  <th className="text-right px-5 py-3">Usable Qty</th>
                  <th className="text-right px-5 py-3">Expired Qty</th>
                  <th className="text-left px-5 py-3">Next Expiry</th>
                  <th className="text-left px-5 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {meds.length === 0 ? (
                  <tr><td colSpan={7} className="px-5 py-10 text-center text-slate-400">No medicines found. Add them in Medicine Catalogue or import a CSV.</td></tr>
                ) : (
                  meds.map((m) => (
                    <tr key={m.id} className="hover:bg-slate-50/70">
                      <td className="px-5 py-3">
                        <div className="font-semibold text-brand-950">{m.brand_name}</div>
                        <div className="text-xs text-slate-500">{m.generic_name} {m.strength && `• ${m.strength}`}</div>
                      </td>
                      <td className="px-5 py-3 text-slate-600">{m.category}</td>
                      <td className="px-5 py-3 text-xs text-slate-600 tabular-nums">{m.hsn_code} • {m.gst_rate}%</td>
                      <td className="px-5 py-3 text-right font-bold text-slate-900 tabular-nums">{m.usable_qty}</td>
                      <td className="px-5 py-3 text-right font-medium text-rose-600 tabular-nums">{m.expired_qty}</td>
                      <td className="px-5 py-3 text-slate-600">{formatDate(m.next_expiry)}</td>
                      <td className="px-5 py-3">
                        <Badge status={m.usable_qty === 0 ? 'expired' : m.low_stock ? 'near_expiry' : 'good'}>
                          {m.usable_qty === 0 ? 'Out of Stock' : m.low_stock ? 'Low Stock' : 'In Stock'}
                        </Badge>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
