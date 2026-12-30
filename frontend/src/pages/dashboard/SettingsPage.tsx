import { useEffect, useState } from 'react';
import { toast } from 'sonner';
import { apiRequest } from '../../lib/api';
import { formatDateTime } from '../../lib/format';
import { Button, Card, Input, PageHeader } from '../../components/ui';

export default function SettingsPage() {
  const [pwForm, setPwForm] = useState({ current_password: '', new_password: '' });
  const [logs, setLogs] = useState<any[]>([]);

  useEffect(() => {
    apiRequest('/pharmacy/audit-logs?limit=40').then(setLogs).catch(() => {});
  }, []);

  const changePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest('/auth/change-password', { method: 'POST', body: JSON.stringify(pwForm) });
      toast.success('Password updated successfully.');
      setPwForm({ current_password: '', new_password: '' });
    } catch (err: any) { toast.error(err.message); }
  };

  return (
    <div className="space-y-6">
      <PageHeader title="Account Settings & Audit Trail" subtitle="Manage password security and review who changed pharmacy records and when." />

      <Card className="p-6 max-w-xl">
        <h2 className="text-base font-bold text-brand-950 mb-4">Change Password</h2>
        <form onSubmit={changePassword} className="space-y-4">
          <Input label="Current Password" type="password" value={pwForm.current_password} onChange={(e) => setPwForm({ ...pwForm, current_password: e.target.value })} required />
          <Input label="New Password (min 8 chars)" type="password" minLength={8} value={pwForm.new_password} onChange={(e) => setPwForm({ ...pwForm, new_password: e.target.value })} required />
          <Button type="submit">Update Password</Button>
        </form>
      </Card>

      <Card className="overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-100">
          <h2 className="text-base font-bold text-brand-950">Pharmacy Audit Log</h2>
          <p className="text-xs text-slate-500">Immutable record of edits to profiles, licences, stock, sales, and website settings.</p>
        </div>
        <div className="overflow-x-auto max-h-96">
          <table className="w-full text-xs">
            <thead className="bg-slate-50 uppercase text-slate-500">
              <tr><th className="text-left px-5 py-2.5">Timestamp</th><th className="text-left px-5 py-2.5">Actor</th><th className="text-left px-5 py-2.5">Action</th><th className="text-left px-5 py-2.5">Entity</th></tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {logs.map((l) => (
                <tr key={l.id}>
                  <td className="px-5 py-2.5 text-slate-500">{formatDateTime(l.created_at)}</td>
                  <td className="px-5 py-2.5 font-medium">{l.actor_email}</td>
                  <td className="px-5 py-2.5 font-mono text-brand-800">{l.action}</td>
                  <td className="px-5 py-2.5 text-slate-500">{l.entity_type}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
