/**
 * Lightweight, zero-CLS product UI preview cards reflecting actual PharmaWeb modules
 * (avoiding heavy external images and fake screenshots).
 */
export function ProductPreview({ variant }: { variant: 'dashboard' | 'compliance' | 'stock' | 'pos' | 'pricing' }) {
  if (variant === 'compliance') {
    return (
      <figure className="rounded-2xl border border-slate-200 bg-white p-5 shadow-card" aria-label="PharmaWeb Pharmacy Details and Drug Licence compliance screen">
        <div className="flex items-center justify-between border-b border-slate-100 pb-3 mb-4">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-wider text-brand-700">Pharmacy Details</p>
            <p className="text-sm font-bold text-slate-900">Registration &amp; Licence Checklist</p>
          </div>
          <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
            Expiry Alerts Active
          </span>
        </div>
        <div className="grid grid-cols-2 gap-3 text-xs mb-4">
          <div className="rounded-xl bg-slate-50 border border-slate-200 p-3">
            <span className="text-slate-500 block">Classification</span>
            <strong className="text-slate-900">Retail / Wholesale</strong>
          </div>
          <div className="rounded-xl bg-slate-50 border border-slate-200 p-3">
            <span className="text-slate-500 block">Tax IDs</span>
            <strong className="text-slate-900">GSTIN &amp; PAN Fields</strong>
          </div>
          <div className="rounded-xl bg-emerald-50/60 border border-emerald-200 p-3">
            <span className="text-emerald-700 block">Document Vault</span>
            <strong className="text-emerald-950">Private Verification</strong>
          </div>
          <div className="rounded-xl bg-amber-50/60 border border-amber-200 p-3">
            <span className="text-amber-700 block">Validity Check</span>
            <strong className="text-amber-950">60-Day Renewal Notice</strong>
          </div>
        </div>
        <figcaption className="text-[11px] text-slate-500">
          Illustrative preview of the PharmaWeb Pharmacy Details compliance module (no real store licence data shown).
        </figcaption>
      </figure>
    );
  }

  if (variant === 'stock') {
    return (
      <figure className="rounded-2xl border border-slate-200 bg-white p-5 shadow-card" aria-label="PharmaWeb Stock Management batch and expiry table preview">
        <div className="flex items-center justify-between border-b border-slate-100 pb-3 mb-3">
          <p className="text-sm font-bold text-slate-900">Stock Management — Single-Page View</p>
          <span className="text-[11px] font-semibold text-brand-700 bg-brand-50 px-2 py-0.5 rounded-lg border border-brand-200">
            Batch &amp; Expiry
          </span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead className="bg-slate-50 text-slate-500 uppercase text-[10px]">
              <tr>
                <th className="text-left p-2">Medicine</th>
                <th className="text-left p-2">Batch</th>
                <th className="text-right p-2">Qty</th>
                <th className="text-left p-2">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              <tr>
                <td className="p-2 font-medium text-slate-900">Paracetamol 650mg</td>
                <td className="p-2 font-mono text-slate-600">Batch A</td>
                <td className="p-2 text-right tabular-nums">80</td>
                <td className="p-2"><span className="px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 text-[10px] font-semibold">OK</span></td>
              </tr>
              <tr>
                <td className="p-2 font-medium text-slate-900">Pantoprazole 40mg</td>
                <td className="p-2 font-mono text-slate-600">Batch B</td>
                <td className="p-2 text-right tabular-nums">24</td>
                <td className="p-2"><span className="px-2 py-0.5 rounded-full bg-amber-50 text-amber-700 text-[10px] font-semibold">Near Expiry</span></td>
              </tr>
              <tr>
                <td className="p-2 font-medium text-slate-900">Azithromycin 500mg</td>
                <td className="p-2 font-mono text-slate-600">Batch C</td>
                <td className="p-2 text-right tabular-nums">8</td>
                <td className="p-2"><span className="px-2 py-0.5 rounded-full bg-rose-50 text-rose-700 text-[10px] font-semibold">Low Stock</span></td>
              </tr>
            </tbody>
          </table>
        </div>
        <figcaption className="text-[11px] text-slate-500 mt-3">
          Illustrative preview showing generic medicine examples, low-stock flags, and expiry alerts.
        </figcaption>
      </figure>
    );
  }

  if (variant === 'pos') {
    return (
      <figure className="rounded-2xl border border-slate-200 bg-white p-5 shadow-card" aria-label="PharmaWeb GST Billing and POS invoice preview">
        <div className="flex items-center justify-between border-b border-slate-100 pb-3 mb-3">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-wider text-brand-700">GST Billing / POS</p>
            <p className="text-sm font-bold text-slate-900">FEFO Allocation &amp; Tax Breakdown</p>
          </div>
          <span className="text-[11px] font-semibold text-slate-600">CGST + SGST / IGST</span>
        </div>
        <div className="space-y-2 text-xs">
          <div className="flex justify-between p-2.5 rounded-lg bg-slate-50 border border-slate-200">
            <span className="font-medium text-slate-800">Auto-Select Earliest Valid Batch</span>
            <span className="text-emerald-700 font-semibold">FEFO Active</span>
          </div>
          <div className="flex justify-between p-2.5 rounded-lg bg-slate-50 border border-slate-200">
            <span className="font-medium text-slate-800">Expired Batch Billing Guard</span>
            <span className="text-rose-700 font-semibold">Hard Blocked</span>
          </div>
          <div className="flex justify-between p-2.5 rounded-lg bg-brand-50/60 border border-brand-200">
            <span className="font-medium text-brand-900">Outputs</span>
            <span className="text-brand-800 font-semibold">PDF • 80mm Print • WhatsApp</span>
          </div>
        </div>
        <figcaption className="text-[11px] text-slate-500 mt-3">
          Illustrative preview of the PharmaWeb GST Billing &amp; POS module (Subscription plan).
        </figcaption>
      </figure>
    );
  }

  return (
    <figure className="rounded-2xl border border-slate-200 bg-white p-5 shadow-card" aria-label="PharmaWeb One-Time and Monthly Subscription overview">
      <div className="flex items-center justify-between border-b border-slate-100 pb-3 mb-4">
        <p className="text-sm font-bold text-slate-900">PharmaWeb Workspace</p>
        <span className="text-[11px] font-semibold text-brand-700">2 Clear Packages</span>
      </div>
      <div className="grid grid-cols-2 gap-3 text-xs">
        <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5 space-y-1">
          <span className="text-[10px] font-bold uppercase text-slate-500">One-Time Basic</span>
          <p className="text-lg font-extrabold text-slate-900 tabular-nums">₹3,000</p>
          <p className="text-slate-600">Compliance form, stock updates &amp; static site ZIP</p>
        </div>
        <div className="rounded-xl border border-brand-300 bg-brand-50/50 p-3.5 space-y-1">
          <span className="text-[10px] font-bold uppercase text-brand-700">Monthly SaaS</span>
          <p className="text-lg font-extrabold text-brand-900 tabular-nums">₹499/mo</p>
          <p className="text-slate-700">Full GST billing, POS, ERP &amp; managed hosting</p>
        </div>
      </div>
      <figcaption className="text-[11px] text-slate-500 mt-3">
        Transparent INR pricing shown directly from PharmaWeb package configuration.
      </figcaption>
    </figure>
  );
}
