import { useEffect, useState } from 'react';
import { toast } from 'sonner';
import {
  AlertTriangle,
  CheckCircle2,
  Edit2,
  FileText,
  Plus,
  ShieldAlert,
  Trash2,
  Upload,
  UserCheck,
} from 'lucide-react';
import { apiRequest, downloadFile } from '../../lib/api';
import { formatDate, formatDateTime } from '../../lib/format';
import { Badge, Button, Card, Input, LoadingState, Modal, PageHeader, Select } from '../../components/ui';

export default function MyPharmacyPage() {
  const [profile, setProfile] = useState<any>(null);
  const [licences, setLicences] = useState<any[]>([]);
  const [pharmacists, setPharmacists] = useState<any[]>([]);
  const [compliance, setCompliance] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const [licModal, setLicModal] = useState(false);
  const [editingLicId, setEditingLicId] = useState<string | null>(null);
  const [licForm, setLicForm] = useState({
    licence_type: 'Retail Drug Licence (Form 20/21)',
    licence_number: '',
    holder_name: '',
    issuing_authority: '',
    issued_date: '',
    valid_until: '',
    display_on_public_site: true,
  });

  const [pharmModal, setPharmModal] = useState(false);
  const [editingPharmId, setEditingPharmId] = useState<string | null>(null);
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
      toast.success('Pharmacy details saved.');
      loadAll();
    } catch (err: any) {
      toast.error(err.message);
    } finally {
      setSaving(false);
    }
  };

  const openAddLicence = () => {
    setEditingLicId(null);
    const defaultType =
      profile?.licence_classification === 'wholesale'
        ? 'Wholesale Drug Licence (Form 20B/21B)'
        : profile?.licence_classification === 'retail_and_wholesale'
        ? 'Retail & Wholesale Drug Licence (Form 20/21/20B/21B)'
        : 'Retail Drug Licence (Form 20/21)';
    setLicForm({
      licence_type: defaultType,
      licence_number: '',
      holder_name: '',
      issuing_authority: '',
      issued_date: '',
      valid_until: '',
      display_on_public_site: true,
    });
    setLicModal(true);
  };

  const openEditLicence = (lic: any) => {
    setEditingLicId(lic.id);
    setLicForm({
      licence_type: lic.licence_type,
      licence_number: lic.licence_number,
      holder_name: lic.holder_name,
      issuing_authority: lic.issuing_authority || '',
      issued_date: lic.issued_date || '',
      valid_until: lic.valid_until || '',
      display_on_public_site: lic.display_on_public_site,
    });
    setLicModal(true);
  };

  const saveLicence = async (e: React.FormEvent) => {
    e.preventDefault();
    const body = JSON.stringify({
      ...licForm,
      issued_date: licForm.issued_date || null,
      valid_until: licForm.valid_until || null,
    });
    try {
      if (editingLicId) {
        await apiRequest(`/pharmacy/licences/${editingLicId}`, { method: 'PUT', body });
        toast.success('Drug licence updated and queued for verification.');
      } else {
        await apiRequest('/pharmacy/licences', { method: 'POST', body });
        toast.success('Drug licence added for verification.');
      }
      setLicModal(false);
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
      toast.success('Document uploaded securely.');
      loadAll();
    } catch (err: any) {
      toast.error(err.message);
    }
  };

  const openAddPharmacist = () => {
    setEditingPharmId(null);
    setPharmForm({
      full_name: '',
      registration_number: '',
      council_name: 'State Pharmacy Council',
      qualification: 'B.Pharm',
      valid_until: '',
      is_primary: true,
      display_on_public_site: true,
    });
    setPharmModal(true);
  };

  const openEditPharmacist = (p: any) => {
    setEditingPharmId(p.id);
    setPharmForm({
      full_name: p.full_name,
      registration_number: p.registration_number,
      council_name: p.council_name || 'State Pharmacy Council',
      qualification: p.qualification || 'B.Pharm',
      valid_until: p.valid_until || '',
      is_primary: p.is_primary,
      display_on_public_site: p.display_on_public_site,
    });
    setPharmModal(true);
  };

  const savePharmacist = async (e: React.FormEvent) => {
    e.preventDefault();
    const body = JSON.stringify({
      ...pharmForm,
      valid_until: pharmForm.valid_until || null,
    });
    try {
      if (editingPharmId) {
        await apiRequest(`/pharmacy/pharmacists/${editingPharmId}`, { method: 'PUT', body });
        toast.success('Pharmacist details updated.');
      } else {
        await apiRequest('/pharmacy/pharmacists', { method: 'POST', body });
        toast.success('Registered pharmacist added.');
      }
      setPharmModal(false);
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

  const daysUntil = (iso: string | null) => {
    if (!iso) return null;
    const diff = Math.ceil((new Date(iso).getTime() - Date.now()) / (1000 * 60 * 60 * 24));
    return diff;
  };

  if (loading || !profile) return <LoadingState message="Loading pharmacy details..." />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Pharmacy Details"
        subtitle="Structured registration form for business details, registered address, drug licences, pharmacist records, and documents."
      />

      {/* Licence Expiry Warnings */}
      {compliance && (compliance.expired_licences?.length > 0 || compliance.expiring_licences?.length > 0) && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 space-y-1.5 text-sm">
          <div className="flex items-center gap-2 font-semibold text-amber-900">
            <AlertTriangle className="h-4 w-4" /> Licence Expiry Notification
          </div>
          {compliance.expired_licences.map((l: any) => (
            <p key={l.id} className="text-xs text-rose-700 pl-6">
              <strong>{l.licence_number}</strong> ({l.licence_type}) expired on {formatDate(l.valid_until)}.
            </p>
          ))}
          {compliance.expiring_licences.map((l: any) => (
            <p key={l.id} className="text-xs text-amber-900 pl-6">
              <strong>{l.licence_number}</strong> ({l.licence_type}) expires in {l.days_left} days ({formatDate(l.valid_until)}).
            </p>
          ))}
        </div>
      )}

      {/* Configurable Disclosure Readiness */}
      {compliance && (
        <Card className="p-5 space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div className="flex items-center gap-2.5">
              {compliance.information_complete ? (
                <CheckCircle2 className="h-5 w-5 text-brand-600" />
              ) : (
                <ShieldAlert className="h-5 w-5 text-amber-600" />
              )}
              <div>
                <h2 className="text-sm font-semibold text-slate-900">Compliance Readiness Checklist</h2>
                <p className="text-[11px] text-slate-500">
                  Configured for: <strong className="capitalize">{(compliance.licence_classification || 'retail').replace(/_/g, ' ')}</strong> • Last verification: {formatDateTime(compliance.last_verification_date)}
                </p>
              </div>
            </div>
            <Badge status={compliance.overall_status}>
              {compliance.score_percent}% — {compliance.overall_status.replace(/_/g, ' ')}
            </Badge>
          </div>

          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
            {compliance.checklist.map((item: any) => (
              <div key={item.key} className="p-3 rounded-lg border border-slate-200 bg-slate-50/50">
                <div className="flex items-start justify-between gap-2">
                  <span className="text-xs font-medium text-slate-800">{item.label}</span>
                  <Badge status={item.status} className="shrink-0 text-[10px]">{item.status.replace(/_/g, ' ')}</Badge>
                </div>
              </div>
            ))}
          </div>

          <p className="text-[11px] text-slate-500 pt-2 border-t border-slate-100 leading-relaxed">
            <strong>Disclaimer:</strong> {compliance.regulatory_note} Submitting this form does not constitute legal certification or guarantee statutory compliance.
          </p>
        </Card>
      )}

      {/* Business, Tax & Registered Address Form */}
      <Card className="p-6">
        <form onSubmit={saveProfile} className="space-y-6">
          <div>
            <h2 className="text-sm font-semibold text-slate-900 pb-2 border-b border-slate-100 mb-4">
              1. Business &amp; Licence Classification
            </h2>
            <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <Input
                label="Pharmacy / Firm Name *"
                value={profile.name || ''}
                onChange={(e) => setProfile({ ...profile, name: e.target.value })}
                required
              />
              <Select
                label="Business Type"
                value={profile.business_type || 'proprietorship'}
                onChange={(e) => setProfile({ ...profile, business_type: e.target.value })}
              >
                <option value="proprietorship">Proprietorship</option>
                <option value="partnership">Partnership</option>
                <option value="pvt_ltd">Private Limited</option>
                <option value="llp">LLP</option>
                <option value="trust">Trust / Society</option>
              </Select>
              <Select
                label="Licence Classification"
                value={profile.licence_classification || 'retail'}
                onChange={(e) => setProfile({ ...profile, licence_classification: e.target.value })}
              >
                <option value="retail">Retail Pharmacy</option>
                <option value="wholesale">Wholesale Distributor</option>
                <option value="retail_and_wholesale">Retail &amp; Wholesale</option>
              </Select>
              <Input
                label="GSTIN (where applicable)"
                value={profile.gstin || ''}
                onChange={(e) => setProfile({ ...profile, gstin: e.target.value })}
                placeholder="e.g. 09ABCDE1234F1Z5"
              />
              <Input
                label="PAN (where applicable)"
                value={profile.pan_number || ''}
                onChange={(e) => setProfile({ ...profile, pan_number: e.target.value.toUpperCase() })}
                placeholder="e.g. ABCDE1234F"
              />
              <Input
                label="Operating Hours"
                value={profile.opening_hours || ''}
                onChange={(e) => setProfile({ ...profile, opening_hours: e.target.value })}
                placeholder="9:00 AM - 9:30 PM (Daily)"
              />
              <Input
                label="Contact Phone *"
                value={profile.phone || ''}
                onChange={(e) => setProfile({ ...profile, phone: e.target.value })}
                required
              />
              <Input
                label="Contact Email *"
                type="email"
                value={profile.email || ''}
                onChange={(e) => setProfile({ ...profile, email: e.target.value })}
                required
              />
            </div>
          </div>

          <div>
            <h2 className="text-sm font-semibold text-slate-900 pb-2 border-b border-slate-100 mb-4">
              2. Complete Registered Premises Address
            </h2>
            <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
              <Input label="Address Line 1 *" value={profile.address_line1 || ''} onChange={(e) => setProfile({ ...profile, address_line1: e.target.value })} />
              <Input label="Address Line 2 / Landmark" value={profile.address_line2 || ''} onChange={(e) => setProfile({ ...profile, address_line2: e.target.value })} />
              <Input label="City / Town *" value={profile.city || ''} onChange={(e) => setProfile({ ...profile, city: e.target.value })} />
              <Input label="District" value={profile.district || ''} onChange={(e) => setProfile({ ...profile, district: e.target.value })} />
              <Input label="State *" value={profile.state || ''} onChange={(e) => setProfile({ ...profile, state: e.target.value })} />
              <Input label="Pincode *" value={profile.pincode || ''} onChange={(e) => setProfile({ ...profile, pincode: e.target.value })} />
              <Input label="WhatsApp Number" value={profile.whatsapp_number || ''} onChange={(e) => setProfile({ ...profile, whatsapp_number: e.target.value })} />
              <Input label="Google Maps URL" value={profile.map_url || ''} onChange={(e) => setProfile({ ...profile, map_url: e.target.value })} className="lg:col-span-2" />
            </div>
          </div>

          <div className="flex justify-end pt-2 border-t border-slate-100">
            <Button type="submit" loading={saving}>Save Pharmacy Details</Button>
          </div>
        </form>
      </Card>

      {/* Drug Licences */}
      <Card className="p-6 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
              <FileText className="h-4 w-4 text-brand-600" /> 3. Drug Licences &amp; Document Uploads
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              Uploaded licence proofs are stored privately for verification and never exposed publicly.
            </p>
          </div>
          <Button size="sm" onClick={openAddLicence}><Plus className="h-4 w-4" /> Add Licence</Button>
        </div>

        <div className="space-y-3">
          {licences.length === 0 ? (
            <p className="text-xs text-slate-500 py-6 text-center border border-dashed border-slate-200 rounded-xl">
              No drug licences added yet. Click &quot;Add Licence&quot; to record Form 20/21 or wholesale licence details.
            </p>
          ) : (
            licences.map((lic) => {
              const dLeft = daysUntil(lic.valid_until);
              return (
                <div key={lic.id} className="p-4 rounded-xl border border-slate-200 bg-slate-50/40 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="font-semibold text-slate-900 text-sm">{lic.licence_number}</span>
                      <Badge status={lic.verification_status}>{lic.verification_status}</Badge>
                      {dLeft !== null && dLeft < 0 && <Badge status="expired">Expired</Badge>}
                      {dLeft !== null && dLeft >= 0 && dLeft <= 60 && <Badge status="near_expiry">Expires in {dLeft}d</Badge>}
                    </div>
                    <p className="text-xs text-slate-600">
                      {lic.licence_type} • Holder: {lic.holder_name}
                      {lic.issuing_authority && ` • ${lic.issuing_authority}`}
                    </p>
                    <p className="text-xs text-slate-500">
                      Issued: {formatDate(lic.issued_date)} • Valid until: {formatDate(lic.valid_until)}
                      {lic.has_document && ` • File: ${lic.document_filename || 'Uploaded'}`}
                    </p>
                    {lic.verification_notes && (
                      <p className="text-xs text-amber-700">Verification note: {lic.verification_notes}</p>
                    )}
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <label className="cursor-pointer inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 bg-white text-xs font-medium text-slate-700 hover:bg-slate-50">
                      <Upload className="h-3.5 w-3.5" /> {lic.has_document ? 'Replace' : 'Upload Doc'}
                      <input type="file" className="hidden" accept=".pdf,.png,.jpg,.jpeg,.webp" onChange={(e) => e.target.files?.[0] && uploadLicenceDoc(lic.id, e.target.files[0])} />
                    </label>
                    {lic.has_document && (
                      <Button variant="outline" size="sm" onClick={() => downloadFile(`/pharmacy/licences/${lic.id}/document`, lic.document_filename || 'licence-doc')}>
                        View
                      </Button>
                    )}
                    <Button variant="ghost" size="sm" onClick={() => openEditLicence(lic)}>
                      <Edit2 className="h-3.5 w-3.5" />
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={async () => {
                        await apiRequest(`/pharmacy/licences/${lic.id}`, { method: 'DELETE' });
                        toast.success('Licence deleted');
                        loadAll();
                      }}
                    >
                      <Trash2 className="h-3.5 w-3.5 text-rose-500" />
                    </Button>
                  </div>
                </div>
              );
            })
          )}
        </div>
      </Card>

      {/* Registered Pharmacists */}
      <Card className="p-6 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-semibold text-slate-900 flex items-center gap-2">
              <UserCheck className="h-4 w-4 text-brand-600" /> 4. Registered Pharmacist Information
            </h2>
            <p className="text-xs text-slate-500 mt-0.5">
              State Pharmacy Council registration details, validity, and optional photograph.
            </p>
          </div>
          <Button size="sm" onClick={openAddPharmacist}><Plus className="h-4 w-4" /> Add Pharmacist</Button>
        </div>

        <div className="grid md:grid-cols-2 gap-4">
          {pharmacists.length === 0 ? (
            <p className="text-xs text-slate-500 py-6 md:col-span-2 text-center border border-dashed border-slate-200 rounded-xl">
              No registered pharmacists added yet.
            </p>
          ) : (
            pharmacists.map((p) => (
              <div key={p.id} className="p-4 rounded-xl border border-slate-200 bg-white flex items-start gap-3.5">
                <div className="h-12 w-12 rounded-xl bg-brand-50 text-brand-700 border border-brand-200 flex items-center justify-center font-bold overflow-hidden shrink-0">
                  {p.photo_url ? <img src={p.photo_url} alt={p.full_name} className="h-full w-full object-cover" /> : p.full_name.charAt(0)}
                </div>
                <div className="flex-1 min-w-0 space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <p className="font-semibold text-slate-900 text-sm truncate">{p.full_name}</p>
                    <Badge status={p.verification_status}>{p.verification_status}</Badge>
                  </div>
                  <p className="text-xs text-slate-600">Reg. No: <strong>{p.registration_number}</strong></p>
                  <p className="text-xs text-slate-500">{p.council_name} • {p.qualification}</p>
                  {p.valid_until && <p className="text-[11px] text-slate-500">Valid until: {formatDate(p.valid_until)}</p>}
                  <div className="flex items-center gap-2 pt-2">
                    <label className="cursor-pointer inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-slate-300 bg-slate-50 text-xs font-medium text-slate-700 hover:bg-slate-100">
                      <Upload className="h-3 w-3" /> Photo
                      <input type="file" className="hidden" accept="image/*" onChange={(e) => e.target.files?.[0] && uploadPharmPhoto(p.id, e.target.files[0])} />
                    </label>
                    <Button variant="ghost" size="sm" onClick={() => openEditPharmacist(p)}>
                      <Edit2 className="h-3.5 w-3.5" />
                    </Button>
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
      <Modal open={licModal} onClose={() => setLicModal(false)} title={editingLicId ? 'Edit Drug Licence' : 'Add Drug Licence'}>
        <form onSubmit={saveLicence} className="space-y-4">
          <Select label="Licence Type" value={licForm.licence_type} onChange={(e) => setLicForm({ ...licForm, licence_type: e.target.value })}>
            <option>Retail Drug Licence (Form 20/21)</option>
            <option>Wholesale Drug Licence (Form 20B/21B)</option>
            <option>Retail &amp; Wholesale Drug Licence (Form 20/21/20B/21B)</option>
            <option>Restricted Licence (Form 20A/21A)</option>
            <option>Other Applicable Licence</option>
          </Select>
          <Input label="Licence Number *" value={licForm.licence_number} onChange={(e) => setLicForm({ ...licForm, licence_number: e.target.value })} required />
          <Input label="Licence Holder Name *" value={licForm.holder_name} onChange={(e) => setLicForm({ ...licForm, holder_name: e.target.value })} required />
          <Input label="Issuing Authority" value={licForm.issuing_authority} onChange={(e) => setLicForm({ ...licForm, issuing_authority: e.target.value })} />
          <div className="grid grid-cols-2 gap-3">
            <Input label="Issued Date" type="date" value={licForm.issued_date} onChange={(e) => setLicForm({ ...licForm, issued_date: e.target.value })} />
            <Input label="Valid Until" type="date" value={licForm.valid_until} onChange={(e) => setLicForm({ ...licForm, valid_until: e.target.value })} />
          </div>
          <label className="flex items-center gap-2 text-sm text-slate-700">
            <input type="checkbox" checked={licForm.display_on_public_site} onChange={(e) => setLicForm({ ...licForm, display_on_public_site: e.target.checked })} />
            Display licence details on public pharmacy page
          </label>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setLicModal(false)}>Cancel</Button>
            <Button type="submit">{editingLicId ? 'Update Licence' : 'Save Licence'}</Button>
          </div>
        </form>
      </Modal>

      <Modal open={pharmModal} onClose={() => setPharmModal(false)} title={editingPharmId ? 'Edit Registered Pharmacist' : 'Add Registered Pharmacist'}>
        <form onSubmit={savePharmacist} className="space-y-4">
          <Input label="Full Name *" value={pharmForm.full_name} onChange={(e) => setPharmForm({ ...pharmForm, full_name: e.target.value })} required />
          <Input label="Registration Number *" value={pharmForm.registration_number} onChange={(e) => setPharmForm({ ...pharmForm, registration_number: e.target.value })} required />
          <Input label="Pharmacy Council Name" value={pharmForm.council_name} onChange={(e) => setPharmForm({ ...pharmForm, council_name: e.target.value })} />
          <div className="grid grid-cols-2 gap-3">
            <Input label="Qualification" value={pharmForm.qualification} onChange={(e) => setPharmForm({ ...pharmForm, qualification: e.target.value })} />
            <Input label="Registration Valid Until" type="date" value={pharmForm.valid_until} onChange={(e) => setPharmForm({ ...pharmForm, valid_until: e.target.value })} />
          </div>
          <label className="flex items-center gap-2 text-sm text-slate-700">
            <input type="checkbox" checked={pharmForm.display_on_public_site} onChange={(e) => setPharmForm({ ...pharmForm, display_on_public_site: e.target.checked })} />
            Display on public pharmacy page
          </label>
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setPharmModal(false)}>Cancel</Button>
            <Button type="submit">{editingPharmId ? 'Update Pharmacist' : 'Save Pharmacist'}</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
