import { Link } from 'react-router-dom';
import { ArrowRight, CheckCircle2, ChevronRight, MessageCircle, XCircle } from 'lucide-react';
import seoData from '../data/seo-data.json';
import { MarketingFooter, MarketingHeader } from '../components/MarketingChrome';
import { ProductPreview } from '../components/ProductPreview';
import {
  SeoHead,
  buildBreadcrumbSchema,
  buildFaqSchema,
  buildSoftwareAppSchema,
  getWhatsAppUrl,
} from '../components/SeoHead';
import { Button, Card } from '../components/ui';

type SolutionEntry = (typeof seoData.solutions)[number];

export function SolutionComparisonTable() {
  const rows = [
    { feature: 'Pharmacy Details & compliance registration form', basic: true, pro: true },
    { feature: 'Drug licence & pharmacist records with expiry alerts', basic: true, pro: true },
    { feature: 'Single-page Stock Management with alerts & history', basic: true, pro: true },
    { feature: 'Exportable static website ZIP & QR code (SVG/PNG)', basic: true, pro: true },
    { feature: 'Ongoing web hosting & live stock-sync website', basic: false, pro: true },
    { feature: 'GST Billing / POS (FEFO, PDF, 80mm thermal print)', basic: false, pro: true },
    { feature: 'Sales history, cancellations & returns', basic: false, pro: true },
    { feature: 'Purchases, Suppliers, Customers & Reports', basic: false, pro: true },
    { feature: 'CSV / Excel bulk import & export', basic: false, pro: true },
    { feature: 'Up to 3 staff / pharmacist accounts', basic: false, pro: true },
  ];

  return (
    <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white">
      <table className="w-full text-sm">
        <thead className="bg-slate-50 border-b border-slate-200">
          <tr>
            <th className="text-left px-5 py-3.5 text-xs font-semibold uppercase text-slate-500">Feature</th>
            <th className="text-center px-5 py-3.5">
              <div className="text-xs font-bold text-slate-900">One-Time Package</div>
              <div className="text-sm font-extrabold text-brand-700 tabular-nums">₹3,000 once</div>
            </th>
            <th className="text-center px-5 py-3.5 bg-brand-50/50">
              <div className="text-xs font-bold text-brand-950">Monthly Subscription</div>
              <div className="text-sm font-extrabold text-brand-700 tabular-nums">₹499 / month</div>
            </th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {rows.map((r) => (
            <tr key={r.feature}>
              <td className="px-5 py-3 text-slate-700">{r.feature}</td>
              <td className="px-5 py-3 text-center">
                {r.basic ? (
                  <CheckCircle2 className="h-4 w-4 text-brand-600 mx-auto" aria-label="Included" />
                ) : (
                  <XCircle className="h-4 w-4 text-slate-300 mx-auto" aria-label="Not included" />
                )}
              </td>
              <td className="px-5 py-3 text-center bg-brand-50/20">
                <CheckCircle2 className="h-4 w-4 text-brand-600 mx-auto" aria-label="Included" />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function SolutionLandingPage({ slug }: { slug: string }) {
  const page: SolutionEntry | undefined = seoData.solutions.find((s) => s.slug === slug);
  if (!page) return null;

  const relatedSolutions = seoData.solutions.filter((s) => page.relatedSolutions.includes(s.slug));
  const relatedBlogs = seoData.blogs.filter((b) => page.relatedBlogs.includes(b.slug));

  const schemas = [
    buildSoftwareAppSchema(499, page.description),
    buildBreadcrumbSchema([
      { name: 'Home', path: '/' },
      { name: page.navLabel, path: `/${page.slug}` },
    ]),
    buildFaqSchema(page.faqs),
  ];

  return (
    <div className="min-h-screen bg-white text-slate-900 flex flex-col">
      <SeoHead
        title={page.title}
        description={page.description}
        path={`/${page.slug}`}
        schemas={schemas}
      />
      <MarketingHeader />

      <main className="flex-1">
        {/* Hero */}
        <section className="bg-gradient-to-b from-brand-50/60 via-white to-white pt-10 pb-16 border-b border-slate-100">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <nav aria-label="Breadcrumb" className="flex items-center gap-1.5 text-xs text-slate-500 mb-6">
              <Link to="/" className="hover:text-brand-700">Home</Link>
              <ChevronRight className="h-3.5 w-3.5" />
              <span className="text-slate-800 font-medium">{page.navLabel}</span>
            </nav>

            <div className="grid lg:grid-cols-12 gap-10 items-center">
              <div className="lg:col-span-7 space-y-5">
                <p className="inline-flex items-center px-3 py-1 rounded-full bg-brand-100/70 border border-brand-200 text-brand-800 text-xs font-semibold">
                  {page.eyebrow}
                </p>
                <h1 className="text-3xl sm:text-4xl lg:text-5xl font-extrabold text-brand-950 tracking-tight leading-[1.12]">
                  {page.h1}
                </h1>
                <p className="text-base sm:text-lg text-slate-600 leading-relaxed max-w-2xl">
                  {page.lead}
                </p>
                <div className="flex flex-wrap gap-3 pt-2">
                  <Link to="/register">
                    <Button size="lg">
                      Start Free Demo <ArrowRight className="h-4 w-4" />
                    </Button>
                  </Link>
                  <a
                    href={getWhatsAppUrl(`Hi PharmaWeb, I am interested in ${page.navLabel}. Please share a demo.`)}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    <Button size="lg" variant="outline">
                      <MessageCircle className="h-4 w-4 text-emerald-600" /> Ask on WhatsApp
                    </Button>
                  </a>
                </div>
                <p className="text-xs text-slate-500">
                  Transparent INR pricing: <strong>₹3,000 one-time package</strong> or <strong>₹499/month subscription</strong>.
                </p>
              </div>
              <div className="lg:col-span-5">
                <ProductPreview variant={page.preview as any} />
              </div>
            </div>
          </div>
        </section>

        {/* Key Features */}
        <section className="py-16 bg-slate-50/60 border-b border-slate-100">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <h2 className="text-2xl font-bold text-brand-950 mb-8">Key Capabilities</h2>
            <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
              {page.features.map((f) => (
                <Card key={f.title} className="p-5">
                  <h3 className="text-sm font-bold text-slate-900 mb-1.5">{f.title}</h3>
                  <p className="text-sm text-slate-600 leading-relaxed">{f.desc}</p>
                </Card>
              ))}
            </div>
          </div>
        </section>

        {/* Practical Context Sections */}
        <section className="py-16">
          <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 space-y-10">
            {page.sections.map((sec) => (
              <div key={sec.heading} className="space-y-3">
                <h2 className="text-2xl font-bold text-brand-950">{sec.heading}</h2>
                <p className="text-base text-slate-600 leading-relaxed">{sec.body}</p>
              </div>
            ))}
          </div>
        </section>

        {/* Transparent Plan Comparison */}
        {page.showPricingTable && (
          <section className="py-14 bg-slate-50/60 border-y border-slate-100">
            <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 space-y-6">
              <div className="text-center max-w-2xl mx-auto">
                <h2 className="text-2xl font-bold text-brand-950">One-Time Package vs. Monthly Subscription</h2>
                <p className="text-sm text-slate-600 mt-2">
                  Pick exactly what your medical store needs today. Upgrade anytime without migrating data.
                </p>
              </div>
              <SolutionComparisonTable />
              <div className="flex flex-wrap justify-center gap-3 pt-2">
                <Link to="/register?plan=one_time_website">
                  <Button variant="outline">Choose ₹3,000 One-Time</Button>
                </Link>
                <Link to="/register?plan=monthly_subscription">
                  <Button>Choose ₹499/mo Subscription</Button>
                </Link>
              </div>
            </div>
          </section>
        )}

        {/* FAQs */}
        <section className="py-16">
          <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
            <h2 className="text-2xl font-bold text-brand-950 mb-6">Frequently Asked Questions</h2>
            <div className="space-y-4">
              {page.faqs.map((faq) => (
                <div key={faq.q} className="rounded-xl border border-slate-200 bg-white p-5">
                  <h3 className="text-sm font-bold text-slate-900">{faq.q}</h3>
                  <p className="text-sm text-slate-600 mt-2 leading-relaxed">{faq.a}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Internal Links */}
        <section className="py-12 bg-slate-50 border-t border-slate-200/70">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid md:grid-cols-2 gap-8">
            <div>
              <h2 className="text-sm font-bold uppercase tracking-wider text-slate-500 mb-3">Related Solutions</h2>
              <div className="flex flex-wrap gap-2.5">
                {relatedSolutions.map((rel) => (
                  <Link
                    key={rel.slug}
                    to={`/${rel.slug}`}
                    className="px-3.5 py-2 rounded-xl bg-white border border-slate-200 text-xs font-semibold text-brand-800 hover:border-brand-300"
                  >
                    {rel.navLabel} →
                  </Link>
                ))}
              </div>
            </div>
            <div>
              <h2 className="text-sm font-bold uppercase tracking-wider text-slate-500 mb-3">Helpful Guides</h2>
              <div className="space-y-2">
                {relatedBlogs.map((b) => (
                  <Link
                    key={b.slug}
                    to={`/blog/${b.slug}`}
                    className="block text-sm font-medium text-brand-800 hover:underline"
                  >
                    {b.title} →
                  </Link>
                ))}
              </div>
            </div>
          </div>
        </section>

        {/* Final CTA */}
        <section className="py-14 bg-white">
          <div className="max-w-4xl mx-auto px-4 sm:px-6 text-center space-y-4">
            <h2 className="text-2xl font-bold text-brand-950">Ready to organize your pharmacy with PharmaWeb?</h2>
            <p className="text-sm text-slate-600">
              Create your account in minutes or message us on WhatsApp to walk through the ₹3,000 one-time and ₹499/month options.
            </p>
            <div className="flex flex-wrap justify-center gap-3 pt-2">
              <Link to="/register">
                <Button size="lg">Get Started <ArrowRight className="h-4 w-4" /></Button>
              </Link>
              <a
                href={getWhatsAppUrl('Hi PharmaWeb, please help me choose the right package for my medical store.')}
                target="_blank"
                rel="noopener noreferrer"
              >
                <Button size="lg" variant="outline">
                  <MessageCircle className="h-4 w-4 text-emerald-600" /> Chat on WhatsApp
                </Button>
              </a>
            </div>
          </div>
        </section>
      </main>

      <MarketingFooter />
    </div>
  );
}
