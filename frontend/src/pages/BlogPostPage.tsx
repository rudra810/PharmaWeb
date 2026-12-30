import { Link, useParams } from 'react-router-dom';
import { ArrowRight, ChevronRight } from 'lucide-react';
import seoData from '../data/seo-data.json';
import { MarketingFooter, MarketingHeader } from '../components/MarketingChrome';
import { SeoHead, buildArticleSchema, buildBreadcrumbSchema } from '../components/SeoHead';
import { Button } from '../components/ui';

export default function BlogPostPage() {
  const { slug } = useParams<{ slug: string }>();
  const post = seoData.blogs.find((b) => b.slug === slug);

  if (!post) {
    return (
      <div className="min-h-screen bg-slate-50 flex flex-col">
        <MarketingHeader />
        <main className="flex-1 flex items-center justify-center p-6">
          <div className="text-center space-y-3">
            <h1 className="text-2xl font-bold text-slate-900">Guide Not Found</h1>
            <Link to="/blog" className="text-sm font-semibold text-brand-700 hover:underline">
              Browse all pharmacy guides →
            </Link>
          </div>
        </main>
        <MarketingFooter />
      </div>
    );
  }

  const relatedSolutions = seoData.solutions.filter((s) => post.relatedSolutions.includes(s.slug));

  return (
    <div className="min-h-screen bg-white text-slate-900 flex flex-col">
      <SeoHead
        title={`${post.title} | PharmaWeb`}
        description={post.description}
        path={`/blog/${post.slug}`}
        type="article"
        publishedTime={post.publishedAt}
        modifiedTime={post.updatedAt}
        schemas={[
          buildArticleSchema(post),
          buildBreadcrumbSchema([
            { name: 'Home', path: '/' },
            { name: 'Guides', path: '/blog' },
            { name: post.title, path: `/blog/${post.slug}` },
          ]),
        ]}
      />
      <MarketingHeader />

      <main className="flex-1">
        <article className="max-w-3xl mx-auto px-4 sm:px-6 py-12">
          <nav aria-label="Breadcrumb" className="flex items-center gap-1.5 text-xs text-slate-500 mb-6 flex-wrap">
            <Link to="/" className="hover:text-brand-700">Home</Link>
            <ChevronRight className="h-3.5 w-3.5" />
            <Link to="/blog" className="hover:text-brand-700">Guides</Link>
            <ChevronRight className="h-3.5 w-3.5" />
            <span className="text-slate-800 font-medium">{post.category}</span>
          </nav>

          <header className="space-y-4 pb-8 border-b border-slate-200">
            <div className="flex items-center gap-3 text-xs text-slate-500">
              <span className="font-semibold text-brand-700 bg-brand-50 border border-brand-200 px-2.5 py-0.5 rounded-full">
                {post.category}
              </span>
              <span>{post.readingTime}</span>
              <span>•</span>
              <time dateTime={post.updatedAt}>Updated {post.updatedAt}</time>
            </div>
            <h1 className="text-3xl sm:text-4xl font-extrabold text-brand-950 tracking-tight leading-tight">
              {post.title}
            </h1>
            <p className="text-lg text-slate-600 leading-relaxed">{post.description}</p>
          </header>

          <div className="py-8 space-y-8 text-base text-slate-700 leading-relaxed">
            {post.sections.map((sec: any) => (
              <section key={sec.heading} className="space-y-3">
                <h2 className="text-xl sm:text-2xl font-bold text-brand-950">{sec.heading}</h2>
                {sec.paragraphs?.map((p: string, i: number) => (
                  <p key={i}>{p}</p>
                ))}
                {sec.bullets && (
                  <ul className="list-disc pl-6 space-y-2">
                    {sec.bullets.map((b: string) => (
                      <li key={b}>{b}</li>
                    ))}
                  </ul>
                )}
              </section>
            ))}

            <aside className="rounded-xl bg-slate-50 border border-slate-200 p-5 text-xs text-slate-600 leading-relaxed">
              <strong>Editorial Note:</strong> This guide is provided for general operational awareness and does not constitute legal, regulatory, or GST tax advice. Always verify current requirements against applicable Drugs and Cosmetics Rules, signed state drug control orders, and a qualified GST professional.
            </aside>
          </div>

          <section className="pt-8 border-t border-slate-200 space-y-5">
            <h2 className="text-base font-bold text-slate-900">Explore Related PharmaWeb Modules</h2>
            <div className="flex flex-wrap gap-2.5">
              {relatedSolutions.map((rel) => (
                <Link
                  key={rel.slug}
                  to={`/${rel.slug}`}
                  className="px-4 py-2 rounded-xl bg-brand-50 border border-brand-200 text-xs font-semibold text-brand-800 hover:bg-brand-100"
                >
                  {rel.navLabel} →
                </Link>
              ))}
            </div>

            <div className="rounded-2xl bg-brand-950 text-white p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4 mt-6">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wider text-brand-300">Try PharmaWeb</p>
                <p className="text-base font-bold mt-1">₹3,000 One-Time Package or ₹499/mo Full SaaS</p>
              </div>
              <Link to="/register" className="shrink-0">
                <Button className="bg-brand-500 hover:bg-brand-400 border-brand-500">
                  Start Free Demo <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
            </div>
          </section>
        </article>
      </main>

      <MarketingFooter />
    </div>
  );
}
