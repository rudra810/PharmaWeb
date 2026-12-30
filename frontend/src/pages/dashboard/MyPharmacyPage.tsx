import { useEffect, useState } from 'react';
import { toast } from 'sonner';
import {
  CheckCircle2,
  FileText,
  Plus,
  ShieldAlert,
  Trash2,
  Upload,
  UserCheck,
} from 'lucide-react';
import { apiRequest, downloadFile } from '../../lib/api';
import { formatDate, formatDateTime } from '../../lib/format';
import { Badge, Button, Card, Input, LoadingState, Modal, PageHeader } from '../../components/ui';

export default function MyPharmacyPage() {
  const [profile, setProfile] = useState<any>(null);
  const [licences, setLicences] = useState<any[]>([]);
  const [pharmacists, setPharmacists] = useState<any[]>([]);
  const [compliance, setCompliance] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const [licModal, setLicModal] = useState(false);
  const [licForm, setLicForm] = useState({
    licence_type: 'Retail Drug Licence (Form 20/21)',
    licence_number: '',
    holder_name: '',
    issuing_authority: '',
    valid_until: '',
    display_on_public_site: true,
  });

  const [pharmModal, setPharmModal] = useState(false);
  const [pharmForm, setPharmForm] = useState({
    full_name: '',
    registration_number: '',
    council_name: 'State Pharmacy Council',
    qualification: 'B.Pharm',
    valid_until: '',
    is_primary: true,
    display_on_public_site: true,
  });

  const loadAll = async () => {
    try {
      const [p, l, ph, c] = await Promise.all([
        apiRequest('/pharmacy/profile'),
        apiRequest('/pharmacy/licences'),
        apiRequest('/pharmacy/pharmacists'),
        apiRequest('/pharmacy/compliance'),
      ]);
      setProfile(p.branch);
      setLicences(l);
      setPharmacists(ph);
      setCompliance(c);
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await apiRequest('/pharmacy/profile', {
        method: 'PUT',
        body: JSON.stringify(profile),
      });
      toast.success('Pharmacy profile updated.');
      loadAll();
    } catch (err: any) {
      toast.error(err.message);
    } finally {
      setSaving(false);
    }
  };

  const addLicence = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest('/pharmacy/licences', {
        method: 'POST',
        body: JSON.stringify({
          ...licForm,
          valid_until: licForm.valid_until || null,
        }),
      });
      toast.success('Drug licence added for review.');
      setLicModal(false);
      setLicForm({ licence_type: 'Retail Drug Licence (Form 20/21)', licence_number: '', holder_name: '', issuing_authority: '', valid_until: '', display_on_public_site: true });
      loadAll();
    } catch (err: any) {
      toast.error(err.message);
    }
  };

  const uploadLicenceDoc = async (licId: string, file: File) => {
    const fd = new FormData();
    fd.append('file', file);
    try {
      await apiRequest(`/pharmacy/licences/${licId}/document`, { method: 'POST', body: fd });
      toast.success('Private licence document uploaded.');
      loadAll();
    } catch (err: any) {
      toast.error(err.message);
    }
  };

  const addPharmacist = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest('/pharmacy/pharmacists', {
        method: 'POST',
        body: JSON.stringify({
          ...pharmForm,
          valid_until: pharmForm.valid_until || null,
        }),
      });
      toast.success('Registered pharmacist added.');
      setPharmModal(false);
      setPharmForm({ full_name: '', registration_number: '', council_name: 'State Pharmacy Council', qualification: 'B.Pharm', valid_until: '', is_primary: true, display_on_public_site: true });
      loadAll();
    } catch (err: any) {
      toast.error(err.message);
    }
  };

  const uploadPharmPhoto = async (pharmId: string, file: File) => {
    const fd = new FormData();
    fd.append('file', file);
    try {
      await apiRequest(`/pharmacy/pharmacists/${pharmId}/photo`, { method: 'POST', body: fd });
      toast.success('Pharmacist photo uploaded.');
      loadAll();
    } catch (err: any) {
      toast.error(err.message);
    }
  };

  if (loading || !profile) return <LoadingState message="Loading pharmacy profile..." />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="My Pharmacy & Compliance"
        subtitle="Manage licensed premises details, drug licences, registered pharmacists, and configurable disclosure status."
      />

      {/* Configurable Compliance Checklist Panel */}
      {compliance && (
        <Card className="p-6 bg-gradient-to-br from-brand-50/60 to-white border-brand-200/80">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-4">
            <div className="flex items-center gap-3">
              <div className="h-10 w-10 rounded-xl bg-brand-600 text-white flex items-center justify-center">
                {compliance.information_complete ? <CheckCircle2 className="h-5 w-5" /> : <ShieldAlert className="h-5 w-5" />}
              </div>
              <div>
                <h2 className="text-base font-bold text-brand-950">Disclosure Readiness Checklist</h2>
                <p className="text-xs text-slate-500">
                  Last verification: {formatDateTime(compliance.last_verification_date)} • Last stock publish: {formatDateTime(compliance.last_stock_published_at)}
                </p>
              </div>
            </div>
            <Badge status={compliance.overall_status} className="text-xs px-3 py-1">
              {compliance.score_percent}% Complete — {compliance.overall_status.replace(/_/g, ' ')}
            </Badge>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {compliance.checklist.map((item: any) => (
              <div key={item.key} className="p-3.5 rounded-xl bg-white border border-slate-200">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-slate-900">{item.label}</span>
                  <Badge status={item.status}>{item.status.replace(/_/g, ' ')}</Badge>
                </div>
                <p className="text-[11px] text-slate-500 mt-1">{item.description}</p>
              </div>
            ))}
          </div>
          <p className="text-[11px] text-slate-600 mt-4 border-t border-brand-100 pt-3">
            <strong>Note:</strong> {compliance.regulatory_note}
          </p>
        </Card>
      )}

      {/* Premises Profile Form */}
      <Card className="p-6">
        <h2 className="text-base font-bold text-brand-950 mb-4">Licensed Premises Details</h2>
        <form onSubmit={saveProfile} className="space-y-4">
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
            <Input label="Pharmacy Trade Name" value={profile.name || ''} onChange={(e) => setProfile({ ...profile, name: e.target.value })} />
            <Input label="GSTIN" value={profile.gstin || ''} onChange={(e) => setProfile({ ...profile, gstin: e.target.value })} placeholder="e.g. 09ABCDE1234F1Z5" />
            <Input label="Invoice Prefix" value={profile.invoice_prefix || 'INV'} onChange={(e) => setProfile({ ...profile, invoice_prefix: e.target.value })} />
            <Input label="Address Line 1" value={profile.address_line1 || ''} onChange={(e) => setProfile({ ...profile, address_line1: e.target.value })} />
            <Input label="Address Line 2" value={profile.address_line2 || ''} onChange={(e) => setProfile({ ...profile, address_line2: e.target.value })} />
            <Input label="City" value={profile.city || ''} onChange={(e) => setProfile({ ...profile, city: e.target.value })} />
            <Input label="District" value={profile.district || ''} onChange={(e) => setProfile({ ...profile, district: e.target.value })} />
            <Input label="State" value={profile.state || ''} onChange={(e) => setProfile({ ...profile, state: e.target.value })} />
            <Input label="Pincode" value={profile.pincode || ''} onChange={(e) => setProfile({ ...profile, pincode: e.target.value })} />
            <Input label="Public Phone" value={profile.phone || ''} onChange={(e) => setProfile({ ...profile, phone: e.target.value })} />
            <Input label="Public Email" value={profile.email || ''} onChange={(e) => setProfile({ ...profile, email: e.target.value })} />
            <Input label="WhatsApp Number" value={profile.whatsapp_number || ''} onChange={(e) => setProfile({ ...profile, whatsapp_number: e.target.value })} />
            <Input label="Opening Hours" value={profile.opening_hours || ''} onChange={(e) => setProfile({ ...profile, opening_hours: e.target.value })} />
            <Input label="Google Maps URL" value={profile.map_url || ''} onChange={(e) => setProfile({ ...profile, map_url: e.target.value })} />
            <Input
              label="Stock Update Reminder (Days)"
              type="number"
              min={1}
              max={90}
              value={profile.stock_update_reminder_days || 7}
              onChange={(e) => setProfile({ ...profile, stock_update_reminder_days: Number(e.target.value) })}
            />
          </div>
          <div className="flex justify-end">
            <Button type="submit" loading={saving}>Save Pharmacy Profile</Button>
          </div>
        </form>
      </Card>

      {/* Drug Licences */}
      <Card className="p-6">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-base font-bold text-brand-950 flex items-center gap-2"><FileText className="h-4 w-4 text-brand-600" /> Drug Licences</h2>
            <p className="text-xs text-slate-500">Uploaded documents are stored privately and never exposed on the public website.</p>
          </div>
          <Button size="sm" onClick={() => setLicModal(true)}><Plus className="h-4 w-4" /> Add Licence</Button>
        </div>
        <div className="space-y-3">
          {licences.length === 0 ? (
            <p className="text-sm text-slate-500 py-4 text-center">No drug licences added yet.</p>
          ) : (
            licences.map((lic) => (
              <div key={lic.id} className="p-4 rounded-xl border border-slate-200 bg-slate-50/50 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-bold text-brand-950 text-sm">{lic.licence_number}</span>
                    <Badge status={lic.verification_status}>{lic.verification_status}</Badge>
                  </div>
                  <p className="text-xs text-slate-600 mt-1">{lic.licence_type} • Holder: {lic.holder_name} • Valid until: {formatDate(lic.valid_until)}</p>
                  {lic.verification_notes && <p className="text-xs text-amber-700 mt-1">Admin note: {lic.verification_notes}</p>}
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <label className="cursor-pointer inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 bg-white text-xs font-medium text-slate-700 hover:bg-slate-50">
                    <Upload className="h-3.5 w-3.5" /> {lic.has_document ? 'Replace Doc' : 'Upload Doc'}
                    <input type="file" className="hidden" accept=".pdf,.png,.jpg,.jpeg,.webp" onChange={(e) => e.target.files?.[0] && uploadLicenceDoc(lic.id, e.target.files[0])} />
                  </label>
                  {lic.has_document && (
                    <Button variant="outline" size="sm" onClick={() => downloadFile(`/pharmacy/licences/${lic.id}/document`, lic.document_filename || 'licence-doc')}>
                      View Doc
                    </Button>
                  )}
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={async () => {
                      await apiRequest(`/pharmacy/licences/${lic.id}`, { method: 'DELETE' });
                      toast.success('Licence deleted');
                      loadAll();
                    }}
                  >
                    <Trash2 className="h-4 w-4 text-rose-500" />
                  </Button>
                </div>
              </div>
            ))
          )}
        </div>
      </Card>

      {/* Registered Pharmacists */}
      <Card className="p-6">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-base font-bold text-brand-950 flex items-center gap-2"><UserCheck className="h-4 w-4 text-brand-600" /> Registered Pharmacists</h2>
            <p className="text-xs text-slate-500">Shown on your public disclosure page when enabled.</p>
          </div>
          <Button size="sm" onClick={() => setPharmModal(true)}><Plus className="h-4 w-4" /> Add Pharmacist</Button>
        </div>
        <div className="grid md:grid-cols-2 gap-4">
          {pharmacists.length === 0 ? (
            <p className="text-sm text-slate-500 py-4 md:col-span-2 text-center">No registered pharmacists added yet.</p>
          ) : (
            pharmacists.map((p) => (
              <div key={p.id} className="p-4 rounded-xl border border-slate-200 bg-white flex items-start gap-4">
                <div className="h-14 w-14 rounded-xl bg-brand-100 text-brand-700 flex items-center justify-center font-bold overflow-hidden shrink-0">
                  {p.photo_url ? <img src={p.photo_url} alt={p.full_name} className="h-full w-full object-cover" /> : p.full_name.charAt(0)}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between gap-2">
                    <p className="font-bold text-brand-950 text-sm truncate">{p.full_name}</p>
                    <Badge status={p.verification_status}>{p.verification_status}</Badge>
                  </div>
                  <p className="text-xs text-slate-600 mt-0.5">Reg. No: {p.registration_number}</p>
                  <p className="text-xs text-slate-500">{p.council_name} • {p.qualification}</p>
                  <div className="flex items-center gap-2 mt-3">
                    <label className="cursor-pointer inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-slate-300 bg-slate-50 text-xs font-medium text-slate-700 hover:bg-slate-100">
                      <Upload className="h-3 w-3" /> Photo
                      <input type="file" className="hidden" accept="image/*" onChange={(e) => e.target.files?.[0] && uploadPharmPhoto(p.id, e.target.files[0])} />
                    </label>
                    <button
                      onClick={async () => {
                        await apiRequest(`/pharmacy/pharmacists/${p.id}`, { method: 'DELETE' });
                        toast.success('Pharmacist removed');
                        loadAll();
                      }}
                      className="text-xs text-rose-600 hover:underline ml-auto"
                    >
                      Remove
                    </button>
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      </Card>

      {/* Modals */}
      <Modal open={licModal} onClose={() => setLicModal(false)} title="Add Drug Licence">
        <form onSubmit={addLicence} className="space-y-4">
          <Input label="Licence Type" value={licForm.licence_type} onChange={(e) => setLicForm({ ...licForm, licence_type: e.target.value })} required />
          <Input label="Licence Number" value={licForm.licence_number} onChange={(e) => setLicForm({ ...licForm, licence_number: e.target.value })} required />
          <Input label="Licence Holder Name" value={licForm.holder_name} onChange={(e) => setLicForm({ ...licForm, holder_name: e.target.value })} required />
          <Input label="Issuing Authority" value={licForm.issuing_authority} onChange={(e) => setLicForm({ ...licForm, issuing_authority: e.target.value })} />
          <Input label="Valid Until" type="date" value={licForm.valid_until} onChange={(e) => setLicForm({ ...licForm, valid_until: e.target.value })} />
          <label className="flex items-center gap-2 text-sm text-slate-700">
            <input type="checkbox" checked={licForm.display_on_public_site} onChange={(e) => setLicForm({ ...licForm, display_on_public_site: e.target.checked })} />
            Display licence number on public pharmacy website
          </label>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setLicModal(false)}>Cancel</Button>
            <Button type="submit">Save Licence</Button>
          </div>
        </form>
      </Modal>

      <Modal open={pharmModal} onClose={() => setPharmModal(false)} title="Add Registered Pharmacist">
        <form onSubmit={addPharmacist} className="space-y-4">
          <Input label="Full Name" value={pharmForm.full_name} onChange={(e) => setPharmForm({ ...pharmForm, full_name: e.target.value })} required />
          <Input label="Registration Number" value={pharmForm.registration_number} onChange={(e) => setPharmForm({ ...pharmForm, registration_number: e.target.value })} required />
          <Input label="Pharmacy Council Name" value={pharmForm.council_name} onChange={(e) => setPharmForm({ ...pharmForm, council_name: e.target.value })} />
          <Input label="Qualification" value={pharmForm.qualification} onChange={(e) => setPharmForm({ ...pharmForm, qualification: e.target.value })} />
          <Input label="Registration Valid Until" type="date" value={pharmForm.valid_until} onChange={(e) => setPharmForm({ ...pharmForm, valid_until: e.target.value })} />
          <label className="flex items-center gap-2 text-sm text-slate-700">
            <input type="checkbox" checked={pharmForm.display_on_public_site} onChange={(e) => setPharmForm({ ...pharmForm, display_on_public_site: e.target.checked })} />
            Display on public pharmacy website
          </label>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setPharmModal(false)}>Cancel</Button>
            <Button type="submit">Save Pharmacist</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
