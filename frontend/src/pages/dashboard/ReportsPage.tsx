import { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { apiRequest } from '../../lib/api';
import { formatINR } from '../../lib/format';
import { Card, LoadingState, PageHeader, Select } from '../../components/ui';

const COLORS = ['#059669', '#064E3B', '#10B981', '#0D9488'];

export default function ReportsPage() {
  const [days, setDays] = useState(30);
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    apiRequest(`/reports/summary?days=${days}`)
      .then(setData)
      .catch((e) => toast.error(e.message))
      .finally(() => setLoading(false));
  }, [days]);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Sales, Purchase & GST Reports"
        subtitle="Review period revenue, GST collected, purchases, and current stock valuation."
        actions={
          <Select value={String(days)} onChange={(e) => setDays(Number(e.target.value))}>
            <option value="7">Last 7 Days</option>
            <option value="30">Last 30 Days</option>
            <option value="90">Last 90 Days</option>
            <option value="365">Last 365 Days</option>
          </Select>
        }
      />

      {loading || !data ? (
        <LoadingState />
      ) : (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <Card className="p-5">
              <p className="text-xs text-slate-500 font-medium">Gross Sales ({data.sales_count} bills)</p>
              <p className="text-2xl font-extrabold text-brand-950 tabular-nums mt-1">{formatINR(data.gross_sales)}</p>
            </Card>
            <Card className="p-5">
              <p className="text-xs text-slate-500 font-medium">GST Collected (C+S+I)</p>
              <p className="text-2xl font-extrabold text-brand-700 tabular-nums mt-1">
                {formatINR(data.cgst_collected + data.sgst_collected + data.igst_collected)}
              </p>
              <p className="text-[11px] text-slate-400 mt-1">
                C: {formatINR(data.cgst_collected)} • S: {formatINR(data.sgst_collected)} • I: {formatINR(data.igst_collected)}
              </p>
            </Card>
            <Card className="p-5">
              <p className="text-xs text-slate-500 font-medium">Purchases ({data.purchase_count})</p>
              <p className="text-2xl font-extrabold text-slate-900 tabular-nums mt-1">{formatINR(data.purchase_total)}</p>
            </Card>
            <Card className="p-5">
              <p className="text-xs text-slate-500 font-medium">Stock Value (Cost / Retail)</p>
              <p className="text-xl font-extrabold text-emerald-700 tabular-nums mt-1">{formatINR(data.stock_value_retail)}</p>
              <p className="text-[11px] text-slate-400 mt-1">Cost: {formatINR(data.stock_value_cost)}</p>
            </Card>
          </div>

          <div className="grid lg:grid-cols-3 gap-6">
            <Card className="lg:col-span-2 p-6">
              <h2 className="text-base font-bold text-brand-950 mb-4">Daily Sales Breakdown</h2>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.daily_sales}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#64748B' }} />
                    <YAxis tick={{ fontSize: 11, fill: '#64748B' }} />
                    <Tooltip formatter={(v: any) => formatINR(v)} />
                    <Bar dataKey="sales" fill="#059669" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card className="p-6">
              <h2 className="text-base font-bold text-brand-950 mb-4">Payment Methods</h2>
              {data.payment_breakdown.length === 0 ? (
                <p className="text-sm text-slate-400 py-16 text-center">No sales data yet.</p>
              ) : (
                <div className="h-72">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie data={data.payment_breakdown} dataKey="amount" nameKey="method" innerRadius={50} outerRadius={85} paddingAngle={4}>
                        {data.payment_breakdown.map((_: any, i: number) => (
                          <Cell key={i} fill={COLORS[i % COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip formatter={(v: any) => formatINR(v)} />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              )}
            </Card>
          </div>

          <p className="text-xs text-slate-500">
            Note: Tax summaries are generated for operational convenience and should be reviewed by a qualified Indian GST professional before statutory filing.
          </p>
        </>
      )}
    </div>
  );
}
