import { Link } from 'react-router-dom';
import { ArrowRight, ChevronRight } from 'lucide-react';
import seoData from '../data/seo-data.json';
import { MarketingFooter, MarketingHeader } from '../components/MarketingChrome';
import { SeoHead, buildBreadcrumbSchema } from '../components/SeoHead';
import { Card } from '../components/ui';

export default function BlogIndexPage() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 flex flex-col">
      <SeoHead
        title="Pharmacy Management Guides & Blog | PharmaWeb India"
        description="Practical guides for Indian medical store owners on stock management, FEFO expiry control, drug licence documentation, GST billing, and software pricing."
        path="/blog"
        schemas={[
          buildBreadcrumbSchema([
            { name: 'Home', path: '/' },
            { name: 'Guides', path: '/blog' },
          ]),
        ]}
      />
      <MarketingHeader />

      <main className="flex-1 max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-12 w-full">
        <nav aria-label="Breadcrumb" className="flex items-center gap-1.5 text-xs text-slate-500 mb-6">
          <Link to="/" className="hover:text-brand-700">Home</Link>
          <ChevronRight className="h-3.5 w-3.5" />
          <span className="text-slate-800 font-medium">Guides</span>
        </nav>

        <header className="max-w-2xl mb-10">
          <h1 className="text-3xl sm:text-4xl font-extrabold text-brand-950 tracking-tight">
            Pharmacy Management Guides
          </h1>
          <p className="text-base text-slate-600 mt-3 leading-relaxed">
            Practical, plain-English guides for independent Indian chemists covering daily operations, stock expiry control, drug licence records, GST billing, and choosing the right software.
          </p>
        </header>

        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
          {seoData.blogs.map((post) => (
            <Card key={post.slug} className="p-6 flex flex-col hover:shadow-md transition-shadow">
              <div className="flex items-center justify-between text-[11px] font-semibold mb-3">
                <span className="text-brand-700 bg-brand-50 border border-brand-200 px-2.5 py-0.5 rounded-full">
                  {post.category}
                </span>
                <span className="text-slate-400">{post.readingTime}</span>
              </div>
              <h2 className="text-base font-bold text-slate-900 leading-snug mb-2">
                <Link to={`/blog/${post.slug}`} className="hover:text-brand-700">
                  {post.title}
                </Link>
              </h2>
              <p className="text-sm text-slate-600 leading-relaxed flex-1">{post.excerpt}</p>
              <Link
                to={`/blog/${post.slug}`}
                className="inline-flex items-center gap-1 text-xs font-semibold text-brand-700 hover:underline mt-4 pt-3 border-t border-slate-100"
              >
                Read Guide <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </Card>
          ))}
        </div>
      </main>

      <MarketingFooter />
    </div>
  );
}
