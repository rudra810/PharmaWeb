import { useEffect, useState } from 'react';
import { toast } from 'sonner';
import {
  CheckCircle2,
  Download,
  ExternalLink,
  FileArchive,
  QrCode,
  RefreshCw,
} from 'lucide-react';
import { apiRequest, downloadFile } from '../../lib/api';
import { formatDateTime } from '../../lib/format';
import { Badge, Button, Card, Input, LoadingState, PageHeader, Textarea } from '../../components/ui';

const THEMES = [
  { id: 'emerald_clinical', name: 'Emerald Clinical', desc: 'Crisp emerald header & high-contrast cards', swatch: 'from-brand-900 to-brand-600' },
  { id: 'modern_forest', name: 'Modern Forest', desc: 'Rich botanical green gradient & mint panels', swatch: 'from-brand-950 via-brand-800 to-teal-600' },
  { id: 'clean_minimal', name: 'Clean Minimal', desc: 'Slate minimal header with subtle emerald badges', swatch: 'from-slate-900 to-slate-700' },
];

export default function WebsiteManagementPage() {
  const [site, setSite] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [publishing, setPublishing] = useState(false);
  const [exporting, setExporting] = useState(false);

  const load = async () => {
    try {
      const data = await apiRequest('/website');
      setSite(data);
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const saveConfig = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const updated = await apiRequest('/website', {
        method: 'PUT',
        body: JSON.stringify({
          slug: site.slug,
          theme: site.theme,
          tagline: site.tagline,
          about_text: site.about_text,
          show_medicines: site.show_medicines,
          show_prices_public: site.show_prices_public,
          custom_disclaimer: site.custom_disclaimer,
          seo_title: site.seo_title,
          seo_description: site.seo_description,
          is_published: site.is_published,
        }),
      });
      setSite(updated);
      toast.success('Website settings saved and updated.');
    } catch (err: any) {
      toast.error(err.message);
    } finally {
      setSaving(false);
    }
  };

  const publishStock = async () => {
    setPublishing(true);
    try {
      const res = await apiRequest('/website/publish-stock', { method: 'POST' });
      toast.success(`Published ${res.in_stock_count}/${res.medicine_count} medicines in stock.`);
      load();
    } catch (err: any) {
      toast.error(err.message);
    } finally {
      setPublishing(false);
    }
  };

  const exportStaticZip = async () => {
    setExporting(true);
    try {
      await downloadFile('/website/export-zip', `${site.slug}-static-website.zip`);
      toast.success('Static website ZIP exported (includes QR & hosting guide).');
      load();
    } catch (err: any) {
      toast.error(err.message);
    } finally {
      setExporting(false);
    }
  };

  if (loading || !site) return <LoadingState message="Loading website generator..." />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Website Management & QR"
        subtitle="Customize your public pharmacy page, publish stock updates, generate counter QR codes, or export a standalone static ZIP."
        actions={
          <>
            <a href={`/p/${site.slug}`} target="_blank" rel="noreferrer">
              <Button variant="outline" size="sm">Open Live Site <ExternalLink className="h-3.5 w-3.5" /></Button>
            </a>
            <Button size="sm" loading={publishing} onClick={publishStock}>
              <RefreshCw className="h-3.5 w-3.5" /> Publish Stock Update
            </Button>
          </>
        }
      />

      <div className="grid lg:grid-cols-3 gap-6">
        {/* Settings Form */}
        <form onSubmit={saveConfig} className="lg:col-span-2 space-y-6">
          <Card className="p-6 space-y-5">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-bold text-brand-950">Website Appearance &amp; Theme</h2>
              <Badge status={site.is_published ? 'active' : 'pending'}>{site.is_published ? 'Published' : 'Unpublished'}</Badge>
            </div>

            <div className="grid sm:grid-cols-3 gap-3">
              {THEMES.map((t) => {
                const active = site.theme === t.id;
                return (
                  <button
                    type="button"
                    key={t.id}
                    onClick={() => setSite({ ...site, theme: t.id })}
                    className={`text-left rounded-xl overflow-hidden border-2 transition-all ${active ? 'border-brand-600 ring-2 ring-brand-500/20' : 'border-slate-200 hover:border-slate-300'}`}
                  >
                    <div className={`h-14 bg-gradient-to-br ${t.swatch} p-2 flex items-end justify-between`}>
                      <span className="text-[11px] font-bold text-white">{t.name}</span>
                      {active && <CheckCircle2 className="h-4 w-4 text-brand-200" />}
                    </div>
                    <p className="p-2.5 text-[11px] text-slate-600">{t.desc}</p>
                  </button>
                );
              })}
            </div>

            <div className="grid sm:grid-cols-2 gap-4">
              <Input
                label="Public URL Slug (/p/slug)"
                value={site.slug}
                onChange={(e) => setSite({ ...site, slug: e.target.value })}
              />
              <Input
                label="Tagline"
                value={site.tagline}
                onChange={(e) => setSite({ ...site, tagline: e.target.value })}
              />
            </div>

            <Textarea
              label="About Your Pharmacy"
              rows={3}
              value={site.about_text}
              onChange={(e) => setSite({ ...site, about_text: e.target.value })}
            />

            <div className="grid sm:grid-cols-2 gap-4">
              <Input
                label="SEO Title"
                value={site.seo_title}
                onChange={(e) => setSite({ ...site, seo_title: e.target.value })}
              />
              <Input
                label="SEO Meta Description"
                value={site.seo_description}
                onChange={(e) => setSite({ ...site, seo_description: e.target.value })}
              />
            </div>

            <Textarea
              label="Public Disclaimer Text"
              rows={2}
              value={site.custom_disclaimer}
              onChange={(e) => setSite({ ...site, custom_disclaimer: e.target.value })}
              placeholder="Optional custom note shown in footer"
            />

            <div className="flex flex-wrap gap-6 text-sm text-slate-700 pt-1">
              <label className="flex items-center gap-2">
                <input type="checkbox" checked={site.is_published} onChange={(e) => setSite({ ...site, is_published: e.target.checked })} />
                Website Live / Published
              </label>
              <label className="flex items-center gap-2">
                <input type="checkbox" checked={site.show_medicines} onChange={(e) => setSite({ ...site, show_medicines: e.target.checked })} />
                Show Medicine Availability
              </label>
              <label className="flex items-center gap-2">
                <input type="checkbox" checked={site.show_prices_public} onChange={(e) => setSite({ ...site, show_prices_public: e.target.checked })} />
                Show Indicative MRP
              </label>
            </div>

            <div className="flex justify-end">
              <Button type="submit" loading={saving}>Save Website Settings</Button>
            </div>
          </Card>

          {/* Product A One-Time Static Website Export */}
          <Card className="p-6 bg-slate-50 border-slate-200">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div className="space-y-1">
                <div className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-brand-700">
                  <FileArchive className="h-4 w-4" /> One-Time Static Website Package (₹3,000)
                </div>
                <h3 className="text-base font-bold text-brand-950">Export Standalone Static Website ZIP</h3>
                <p className="text-xs text-slate-600 max-w-xl">
                  Downloads complete HTML/CSS/JS source code, your QR code (SVG &amp; PNG), structured JSON data, and an owner hosting &amp; maintenance guide. Note: static sites are self-managed and do not include ongoing hosting or automatic regulatory compliance updates.
                </p>
                <p className="text-[11px] text-slate-500">Exports completed: {site.static_export_count}</p>
              </div>
              <Button variant="secondary" loading={exporting} onClick={exportStaticZip}>
                <Download className="h-4 w-4" /> Export ZIP
              </Button>
            </div>
          </Card>
        </form>

        {/* Right Column: QR & Publication History */}
        <div className="space-y-6">
          <Card className="p-6 text-center space-y-4">
            <div className="flex items-center justify-center gap-2 text-brand-950 font-bold text-sm">
              <QrCode className="h-4 w-4 text-brand-600" /> Printable Counter QR Code
            </div>
            <div
              className="w-48 h-48 mx-auto p-3 rounded-2xl border border-slate-200 bg-white flex items-center justify-center [&>svg]:w-full [&>svg]:h-full"
              dangerouslySetInnerHTML={{ __html: site.qr_svg }}
            />
            <p className="text-xs text-slate-500 break-all">{site.public_url}</p>
            <Button
              variant="outline"
              size="sm"
              className="w-full"
              onClick={() => downloadFile('/website/qr.png', `${site.slug}-qr.png`)}
            >
              <Download className="h-3.5 w-3.5" /> Download PNG QR
            </Button>
          </Card>

          <Card className="p-5">
            <h3 className="text-sm font-bold text-brand-950 mb-3">Stock Publication History</h3>
            <p className="text-xs text-slate-500 mb-3">
              Last published: {formatDateTime(site.last_stock_published_at)}
            </p>
            <div className="space-y-2 max-h-64 overflow-y-auto">
              {site.recent_publications.length === 0 ? (
                <p className="text-xs text-slate-400">No stock publications yet.</p>
              ) : (
                site.recent_publications.map((pub: any) => (
                  <div key={pub.id} className="p-2.5 rounded-lg bg-slate-50 border border-slate-100 text-xs">
                    <div className="flex justify-between font-medium text-slate-800">
                      <span>{pub.in_stock_count}/{pub.medicine_count} in stock</span>
                      <span className="text-slate-500">{formatDateTime(pub.published_at)}</span>
                    </div>
                  </div>
                ))
              )}
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
