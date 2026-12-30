import { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { LifeBuoy } from 'lucide-react';
import { apiRequest } from '../../lib/api';
import { formatDateTime } from '../../lib/format';
import { Badge, Button, Card, Input, LoadingState, PageHeader, Select, Textarea } from '../../components/ui';

export default function SupportPage() {
  const [tickets, setTickets] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [form, setForm] = useState({ subject: '', message: '', priority: 'normal' });

  const load = async () => {
    try {
      const data = await apiRequest('/subscriptions/tickets');
      setTickets(data);
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await apiRequest('/subscriptions/tickets', { method: 'POST', body: JSON.stringify(form) });
      toast.success('Support request submitted.');
      setForm({ subject: '', message: '', priority: 'normal' });
      load();
    } catch (err: any) {
      toast.error(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Support"
        subtitle="Reach the PharmaWeb team for payment verification, disclosure updates, or plan upgrades."
      />

      <div className="grid lg:grid-cols-2 gap-6 items-start">
        <Card className="p-6 space-y-4">
          <h2 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
            <LifeBuoy className="h-4 w-4 text-brand-600" /> Submit a Support Request
          </h2>
          <form onSubmit={handleSubmit} className="space-y-3.5">
            <Input
              label="Subject *"
              placeholder="e.g. Payment verification or licence update"
              value={form.subject}
              onChange={(e) => setForm({ ...form, subject: e.target.value })}
              required
            />
            <Select
              label="Priority"
              value={form.priority}
              onChange={(e) => setForm({ ...form, priority: e.target.value })}
            >
              <option value="normal">Normal</option>
              <option value="high">High</option>
            </Select>
            <Textarea
              label="Message *"
              rows={4}
              placeholder="Describe how we can help..."
              value={form.message}
              onChange={(e) => setForm({ ...form, message: e.target.value })}
              required
            />
            <Button type="submit" loading={submitting}>Submit Request</Button>
          </form>
        </Card>

        <Card className="p-6 space-y-3">
          <h2 className="text-sm font-semibold text-slate-900">Your Support Requests</h2>
          {loading ? (
            <LoadingState message="Loading requests..." />
          ) : tickets.length === 0 ? (
            <p className="text-xs text-slate-500 py-8 text-center border border-dashed border-slate-200 rounded-xl">
              No support requests submitted yet.
            </p>
          ) : (
            <div className="space-y-3">
              {tickets.map((t) => (
                <div key={t.id} className="p-4 rounded-xl border border-slate-200 bg-slate-50/40 space-y-1.5 text-sm">
                  <div className="flex items-start justify-between gap-2">
                    <p className="font-semibold text-slate-900">{t.subject}</p>
                    <Badge status={t.status}>{t.status}</Badge>
                  </div>
                  <p className="text-xs text-slate-600">{t.message}</p>
                  <p className="text-[11px] text-slate-400">{formatDateTime(t.created_at)}</p>
                  {t.admin_reply && (
                    <div className="mt-2 pt-2 border-t border-slate-200 text-xs text-brand-800">
                      <strong>Support Reply:</strong> {t.admin_reply}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
