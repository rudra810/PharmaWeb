import { useEffect, useMemo, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { Clock, MapPin, Phone, Mail, Search, ShieldCheck, UserCheck, QrCode } from 'lucide-react';
import { formatDate, formatDateTime } from '../lib/format';
import { LoadingState } from '../components/ui';
import { BrandLogo } from '../components/BrandLogo';
import { SeoHead, buildBreadcrumbSchema } from '../components/SeoHead';

const THEME_CLASSES: Record<string, { bg: string; hero: string; accentText: string; softBox: string; card: string }> = {
  emerald_clinical: {
    bg: 'bg-slate-50',
    hero: 'bg-gradient-to-br from-brand-900 via-brand-800 to-brand-600 text-white',
    accentText: 'text-brand-700',
    softBox: 'bg-brand-50/80 border-brand-200',
    card: 'bg-white border-slate-200',
  },
  modern_forest: {
    bg: 'bg-[#F3F7F5]',
    hero: 'bg-gradient-to-br from-brand-950 via-brand-800 to-teal-700 text-white',
    accentText: 'text-teal-800',
    softBox: 'bg-teal-50/80 border-teal-200',
    card: 'bg-white border-slate-200',
  },
  clean_minimal: {
    bg: 'bg-white',
    hero: 'bg-gradient-to-br from-slate-900 to-slate-800 text-white',
    accentText: 'text-slate-800',
    softBox: 'bg-slate-50 border-slate-200',
    card: 'bg-slate-50/50 border-slate-200',
  },
};

export default function PublicPharmacyPage() {
  const { slug } = useParams<{ slug: string }>();
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [search, setSearch] = useState('');

  useEffect(() => {
    const base = import.meta.env.VITE_API_BASE_URL || '/api/v1';
    fetch(`${base}/public/p/${slug}`)
      .then(async (r) => {
        if (!r.ok) {
          const e = await r.json().catch(() => ({ detail: 'Pharmacy website not found.' }));
          throw new Error(e.detail || 'Not found');
        }
        return r.json();
      })
      .then((res) => {
        setData(res);
        document.title = res.seo_title || `${res.pharmacy_name} | Pharmacy Details`;
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [slug]);

  const filteredMeds = useMemo(() => {
    if (!data?.medicines) return [];
    const q = search.trim().toLowerCase();
    if (!q) return data.medicines;
    return data.medicines.filter(
      (m: any) =>
        (m.brand_name || '').toLowerCase().includes(q) ||
        (m.generic_name || '').toLowerCase().includes(q) ||
        (m.composition || '').toLowerCase().includes(q) ||
        (m.category || '').toLowerCase().includes(q)
    );
  }, [data, search]);

  if (loading) return <div className="min-h-screen flex items-center justify-center"><LoadingState message="Loading pharmacy page..." /></div>;
  if (error || !data) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center p-6">
        <div className="max-w-md w-full bg-white rounded-2xl border border-slate-200 p-8 text-center space-y-4">
          <BrandLogo variant="icon" className="h-14 w-14 mx-auto" />
          <h1 className="text-xl font-bold text-slate-900">Pharmacy Page Unavailable</h1>
          <p className="text-sm text-slate-500">{error || 'This pharmacy website could not be found.'}</p>
          <Link to="/" className="inline-block text-sm font-semibold text-brand-700 hover:underline">Go to PharmaWeb Home →</Link>
        </div>
      </div>
    );
  }

  const theme = THEME_CLASSES[data.theme] || THEME_CLASSES.emerald_clinical;
  const fullAddr = [
    data.address?.line1,
    data.address?.line2,
    data.address?.city,
    data.address?.district,
    data.address?.state,
    data.address?.pincode,
  ]
    .filter(Boolean)
    .join(', ');

  return (
    <div className={`min-h-screen ${theme.bg} text-slate-900`}>
      <SeoHead
        title={data.seo_title || `${data.pharmacy_name} | Pharmacy Details`}
        description={
          data.seo_description ||
          `View licensed premises details, drug licence information, registered pharmacist details, and medicine availability for ${data.pharmacy_name}.`
        }
        path={`/p/${data.slug}`}
        schemas={[
          buildBreadcrumbSchema([
            { name: 'PharmaWeb', path: '/' },
            { name: data.pharmacy_name, path: `/p/${data.slug}` },
          ]),
        ]}
      />
      {/* Hero */}
      <header className={`${theme.hero} py-12 sm:py-16`}>
        <div className="max-w-6xl mx-auto px-4 sm:px-6 space-y-4">
          <div className="inline-flex items-center gap-2.5 bg-white/15 backdrop-blur-sm border border-white/20 px-3 py-1 rounded-full text-xs font-semibold">
            <span className="inline-flex items-center justify-center bg-white rounded-full p-0.5">
              <BrandLogo variant="icon" className="h-5 w-5" />
            </span>
            <span>Public Pharmacy Disclosure Page</span>
          </div>
          <h1 className="text-3xl sm:text-5xl font-extrabold tracking-tight">{data.pharmacy_name}</h1>
          {data.tagline && <p className="text-base sm:text-lg text-white/90 max-w-2xl">{data.tagline}</p>}
          <div className="flex flex-wrap items-center gap-4 text-xs sm:text-sm text-white/85 pt-2">
            {data.contact?.opening_hours && (
              <span className="inline-flex items-center gap-1.5"><Clock className="h-4 w-4" /> {data.contact.opening_hours}</span>
            )}
            <span className="inline-flex items-center gap-1.5">
              Stock Updated: {formatDateTime(data.last_stock_published_at || data.last_published_at)}
            </span>
          </div>
          <div className="flex flex-wrap gap-3 pt-2">
            {data.contact?.phone && (
              <a href={`tel:${data.contact.phone}`} className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-white text-brand-950 font-semibold text-sm shadow-sm hover:bg-brand-50 transition-colors">
                <Phone className="h-4 w-4" /> Call Pharmacy
              </a>
            )}
            {data.contact?.map_url && (
              <a href={data.contact.map_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl border border-white/50 text-white font-semibold text-sm hover:bg-white/10 transition-colors">
                <MapPin className="h-4 w-4" /> Directions
              </a>
            )}
          </div>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-4 sm:px-6 py-8 space-y-6">
        {/* About & Contact */}
        <section className={`rounded-2xl border p-6 shadow-soft ${theme.card}`}>
          <h2 className="text-lg font-bold text-brand-950 mb-2">About &amp; Licensed Premises</h2>
          {data.about_text && <p className="text-sm text-slate-600 mb-5 max-w-3xl leading-relaxed">{data.about_text}</p>}
          <div className="grid md:grid-cols-3 gap-4 text-sm">
            <div className={`rounded-xl border p-4 ${theme.softBox}`}>
              <p className={`text-xs font-bold uppercase tracking-wider mb-1 ${theme.accentText}`}>Address</p>
              <p className="text-slate-700">{fullAddr || 'Address not yet configured'}</p>
            </div>
            <div className={`rounded-xl border p-4 ${theme.softBox}`}>
              <p className={`text-xs font-bold uppercase tracking-wider mb-1 ${theme.accentText}`}>Contact</p>
              {data.contact?.phone && <p className="flex items-center gap-1.5 text-slate-700"><Phone className="h-3.5 w-3.5" /> {data.contact.phone}</p>}
              {data.contact?.email && <p className="flex items-center gap-1.5 text-slate-700 mt-1 break-all"><Mail className="h-3.5 w-3.5" /> {data.contact.email}</p>}
            </div>
            <div className={`rounded-xl border p-4 ${theme.softBox}`}>
              <p className={`text-xs font-bold uppercase tracking-wider mb-1 ${theme.accentText}`}>Hours</p>
              <p className="text-slate-700">{data.contact?.opening_hours || 'Contact pharmacy for hours'}</p>
            </div>
          </div>
        </section>

        {/* Licences & Pharmacists */}
        <div className="grid md:grid-cols-2 gap-6">
          <section className={`rounded-2xl border p-6 shadow-soft ${theme.card}`}>
            <h2 className="text-lg font-bold text-brand-950 flex items-center gap-2 mb-4">
              <ShieldCheck className="h-5 w-5 text-brand-600" /> Drug Licence Information
            </h2>
            {data.licences?.length ? (
              <div className="space-y-3">
                {data.licences.map((l: any, i: number) => (
                  <div key={i} className={`rounded-xl border p-4 text-sm ${theme.softBox}`}>
                    <p className={`text-[11px] font-bold uppercase ${theme.accentText}`}>{l.licence_type}</p>
                    <p className="text-base font-bold text-brand-950 mt-0.5">{l.licence_number}</p>
                    <p className="text-xs text-slate-600 mt-1">Holder: {l.holder_name}</p>
                    {l.valid_until && <p className="text-xs text-slate-500">Valid until: {formatDate(l.valid_until)}</p>}
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-slate-500">Drug licence disclosure pending update by pharmacy owner.</p>
            )}
          </section>

          <section className={`rounded-2xl border p-6 shadow-soft ${theme.card}`}>
            <h2 className="text-lg font-bold text-brand-950 flex items-center gap-2 mb-4">
              <UserCheck className="h-5 w-5 text-brand-600" /> Registered Pharmacist
            </h2>
            {data.pharmacists?.length ? (
              <div className="space-y-3">
                {data.pharmacists.map((p: any, i: number) => (
                  <div key={i} className={`rounded-xl border p-4 flex items-center gap-4 ${theme.softBox}`}>
                    <div className="h-14 w-14 rounded-xl bg-brand-600 text-white font-bold flex items-center justify-center overflow-hidden shrink-0">
                      {p.photo_url ? <img src={p.photo_url} alt={p.full_name} className="h-full w-full object-cover" /> : p.full_name.charAt(0)}
                    </div>
                    <div>
                      <p className="font-bold text-brand-950">{p.full_name}</p>
                      <p className="text-xs text-slate-700">Reg. No: {p.registration_number}</p>
                      <p className="text-xs text-slate-500">{p.council_name} • {p.qualification}</p>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-slate-500">Registered pharmacist details pending update by pharmacy owner.</p>
            )}
          </section>
        </div>

        {/* Medicine Availability */}
        {data.show_medicines && (
          <section className={`rounded-2xl border p-6 shadow-soft ${theme.card}`}>
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-4">
              <div>
                <h2 className="text-lg font-bold text-brand-950">Medicine Availability</h2>
                <p className="text-xs text-slate-500">Informational listing only. Confirm availability directly at the counter.</p>
              </div>
              <div className="relative w-full sm:w-72">
                <Search className="h-4 w-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="search"
                  placeholder="Search medicine or generic..."
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 bg-white pl-9 pr-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500/30"
                />
              </div>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                  <tr>
                    <th className="text-left px-4 py-3">Brand Name</th>
                    <th className="text-left px-4 py-3">Generic / Composition</th>
                    <th className="text-left px-4 py-3">Form &amp; Strength</th>
                    <th className="text-left px-4 py-3">Category</th>
                    <th className="text-left px-4 py-3">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {filteredMeds.length === 0 ? (
                    <tr><td colSpan={5} className="px-4 py-10 text-center text-slate-400">No medicines found.</td></tr>
                  ) : (
                    filteredMeds.map((m: any, idx: number) => (
                      <tr key={idx}>
                        <td className="px-4 py-3 font-semibold text-brand-950">{m.brand_name}</td>
                        <td className="px-4 py-3 text-slate-600">{m.generic_name || m.composition || '—'}</td>
                        <td className="px-4 py-3 text-slate-600">{[m.strength, m.dosage_form].filter(Boolean).join(' • ') || '—'}</td>
                        <td className="px-4 py-3 text-slate-500">{m.category}</td>
                        <td className="px-4 py-3">
                          <span className={`inline-flex px-2.5 py-0.5 rounded-full text-xs font-semibold border ${m.in_stock ? 'bg-emerald-50 text-emerald-700 border-emerald-200' : 'bg-rose-50 text-rose-700 border-rose-200'}`}>
                            {m.in_stock ? 'Available' : 'Out of Stock'}
                          </span>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </section>
        )}

        {/* QR Code */}
        <section className={`rounded-2xl border p-6 shadow-soft flex flex-col sm:flex-row items-center justify-between gap-6 ${theme.card}`}>
          <div>
            <h2 className="text-lg font-bold text-brand-950 flex items-center gap-2"><QrCode className="h-5 w-5 text-brand-600" /> Share via QR Code</h2>
            <p className="text-sm text-slate-600 mt-1">Scan this code to open {data.pharmacy_name}&apos;s public information page on any phone.</p>
          </div>
          <div
            className="w-36 h-36 bg-white p-2.5 rounded-xl border border-slate-200 shrink-0 [&>svg]:w-full [&>svg]:h-full"
            dangerouslySetInnerHTML={{ __html: data.qr_svg }}
          />
        </section>
      </main>

      <footer className="bg-brand-950 text-slate-300 py-8 mt-8">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 text-xs space-y-2">
          <p>{data.custom_disclaimer}</p>
          <p className="text-brand-300 font-medium pt-2">
            Powered by <Link to="/" className="underline hover:text-white">PharmaWeb</Link> — Informational disclosure page only (no online ordering or delivery).
          </p>
        </div>
      </footer>
    </div>
  );
}
