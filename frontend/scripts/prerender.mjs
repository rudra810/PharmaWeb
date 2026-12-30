/**
 * Zero-dependency static HTML prerender script for PharmaWeb public SEO routes.
 * Runs after `vite build` so crawlers, Googlebot, and social preview bots receive
 * complete unique <head> metadata, JSON-LD structured data, and readable HTML
 * directly inside dist/<route>/index.html — before React even executes.
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const rootDir = path.resolve(__dirname, '..');
const distDir = path.join(rootDir, 'dist');
const seoData = JSON.parse(fs.readFileSync(path.join(rootDir, 'src/data/seo-data.json'), 'utf8'));
const SITE_URL = (process.env.VITE_SITE_URL || 'https://pharmaweb.in').replace(/\/$/, '');
const OG_IMAGE = `${SITE_URL}/branding/social-share.svg`;

const template = fs.readFileSync(path.join(distDir, 'index.html'), 'utf8');

function esc(val) {
  return String(val || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function writePage({ routePath, title, description, type = 'website', noindex = false, schemas = [], bodyHtml = '' }) {
  const canonical = `${SITE_URL}${routePath === '/' ? '/' : routePath}`;
  const robots = noindex ? 'noindex, nofollow' : 'index, follow, max-image-preview:large';

  const headTags = [
    `<title>${esc(title)}</title>`,
    `<meta name="description" content="${esc(description)}" />`,
    `<meta name="robots" content="${robots}" />`,
    `<link rel="canonical" href="${esc(canonical)}" />`,
    `<meta property="og:site_name" content="PharmaWeb" />`,
    `<meta property="og:type" content="${type}" />`,
    `<meta property="og:title" content="${esc(title)}" />`,
    `<meta property="og:description" content="${esc(description)}" />`,
    `<meta property="og:url" content="${esc(canonical)}" />`,
    `<meta property="og:image" content="${esc(OG_IMAGE)}" />`,
    `<meta property="og:locale" content="en_IN" />`,
    `<meta name="twitter:card" content="summary_large_image" />`,
    `<meta name="twitter:title" content="${esc(title)}" />`,
    `<meta name="twitter:description" content="${esc(description)}" />`,
    `<meta name="twitter:image" content="${esc(OG_IMAGE)}" />`,
    ...schemas.map(
      (s) => `<script type="application/ld+json" data-pw-seo="true">${JSON.stringify(s)}</script>`
    ),
  ].join('\n    ');

  let html = template
    .replace(/<title>[\s\S]*?<\/title>/i, '')
    .replace(/<meta\s+name="description"[^>]*>/i, '')
    .replace(/<meta\s+name="robots"[^>]*>/i, '')
    .replace(/<link\s+rel="canonical"[^>]*>/i, '')
    .replace(/<meta\s+property="og:[^>]*>/gi, '')
    .replace(/<meta\s+name="twitter:[^>]*>/gi, '')
    .replace('</head>', `    ${headTags}\n  </head>`);

  if (bodyHtml) {
    html = html.replace('<div id="root"></div>', `<div id="root">${bodyHtml}</div>`);
  }

  const outFile =
    routePath === '/'
      ? path.join(distDir, 'index.html')
      : path.join(distDir, routePath.replace(/^\/+/, ''), 'index.html');
  fs.mkdirSync(path.dirname(outFile), { recursive: true });
  fs.writeFileSync(outFile, html, 'utf8');
}

const orgSchema = {
  '@context': 'https://schema.org',
  '@type': 'Organization',
  name: 'PharmaWeb',
  url: SITE_URL,
  logo: `${SITE_URL}/branding/pharmaweb-logo-icon.svg`,
  areaServed: 'IN',
};

const webSiteSchema = {
  '@context': 'https://schema.org',
  '@type': 'WebSite',
  name: 'PharmaWeb',
  url: SITE_URL,
  inLanguage: 'en-IN',
};

const softwareSchema = (description) => ({
  '@context': 'https://schema.org',
  '@type': 'SoftwareApplication',
  name: 'PharmaWeb',
  applicationCategory: 'BusinessApplication',
  operatingSystem: 'Web Browser',
  url: SITE_URL,
  description,
  offers: [
    { '@type': 'Offer', name: 'One-Time Package (Basic)', price: '3000', priceCurrency: 'INR' },
    {
      '@type': 'Offer',
      name: 'PharmaWeb Monthly Subscription',
      price: '499',
      priceCurrency: 'INR',
      priceSpecification: { '@type': 'UnitPriceSpecification', price: '499', priceCurrency: 'INR', unitText: 'MONTH' },
    },
  ],
});

// 1. Home page
writePage({
  routePath: '/',
  title: 'PharmaWeb — Pharmacy Management Software & Public Websites for India',
  description:
    'Simple compliance records, batch-wise stock management, GST billing, and public pharmacy disclosure websites built for independent Indian medical stores. ₹3,000 one-time or ₹499/month.',
  schemas: [orgSchema, webSiteSchema, softwareSchema('Web-based pharmacy management software for independent Indian medical stores.')],
  bodyHtml: `<main style="max-width:960px;margin:0 auto;padding:40px 20px;font-family:Inter,sans-serif"><h1>PharmaWeb — Pharmacy Management Software for Indian Medical Stores</h1><p>Choose the ₹3,000 One-Time Package (compliance details, simple stock management, QR code &amp; static website ZIP) or the ₹499/month subscription (full GST billing/POS, FEFO inventory, purchases, reports &amp; 3 staff accounts).</p><nav><ul>${seoData.solutions.map((s) => `<li><a href="/${s.slug}">${esc(s.navLabel)}</a></li>`).join('')}<li><a href="/blog">Pharmacy Management Guides</a></li></ul></nav></main>`,
});

// 2. Seven dedicated SEO solution pages
for (const page of seoData.solutions) {
  const bcSchema = {
    '@context': 'https://schema.org',
    '@type': 'BreadcrumbList',
    itemListElement: [
      { '@type': 'ListItem', position: 1, name: 'Home', item: `${SITE_URL}/` },
      { '@type': 'ListItem', position: 2, name: page.navLabel, item: `${SITE_URL}/${page.slug}` },
    ],
  };
  const faqSchema = {
    '@context': 'https://schema.org',
    '@type': 'FAQPage',
    mainEntity: page.faqs.map((f) => ({
      '@type': 'Question',
      name: f.q,
      acceptedAnswer: { '@type': 'Answer', text: f.a },
    })),
  };
  const bodyHtml = `<main style="max-width:960px;margin:0 auto;padding:40px 20px;font-family:Inter,sans-serif"><h1>${esc(page.h1)}</h1><p>${esc(page.lead)}</p>${page.sections.map((sec) => `<section><h2>${esc(sec.heading)}</h2><p>${esc(sec.body)}</p></section>`).join('')}<h2>Key Features</h2><ul>${page.features.map((f) => `<li><strong>${esc(f.title)}:</strong> ${esc(f.desc)}</li>`).join('')}</ul><h2>FAQs</h2>${page.faqs.map((f) => `<div><h3>${esc(f.q)}</h3><p>${esc(f.a)}</p></div>`).join('')}</main>`;
  writePage({
    routePath: `/${page.slug}`,
    title: page.title,
    description: page.description,
    schemas: [softwareSchema(page.description), bcSchema, faqSchema],
    bodyHtml,
  });
}

// 3. Blog index
writePage({
  routePath: '/blog',
  title: 'Pharmacy Management Guides & Blog | PharmaWeb India',
  description:
    'Practical guides for Indian medical store owners on stock management, FEFO expiry control, drug licence documentation, GST billing, and software pricing.',
  schemas: [
    {
      '@context': 'https://schema.org',
      '@type': 'BreadcrumbList',
      itemListElement: [
        { '@type': 'ListItem', position: 1, name: 'Home', item: `${SITE_URL}/` },
        { '@type': 'ListItem', position: 2, name: 'Guides', item: `${SITE_URL}/blog` },
      ],
    },
  ],
  bodyHtml: `<main style="max-width:960px;margin:0 auto;padding:40px 20px;font-family:Inter,sans-serif"><h1>Pharmacy Management Guides</h1><ul>${seoData.blogs.map((b) => `<li><a href="/blog/${b.slug}">${esc(b.title)}</a> — ${esc(b.excerpt)}</li>`).join('')}</ul></main>`,
});

// 4. Six blog guide pages
for (const post of seoData.blogs) {
  const articleSchema = {
    '@context': 'https://schema.org',
    '@type': 'BlogPosting',
    headline: post.title,
    description: post.description,
    url: `${SITE_URL}/blog/${post.slug}`,
    image: OG_IMAGE,
    datePublished: post.publishedAt,
    dateModified: post.updatedAt,
    author: { '@type': 'Organization', name: 'PharmaWeb Editorial Team', url: SITE_URL },
    publisher: {
      '@type': 'Organization',
      name: 'PharmaWeb',
      logo: { '@type': 'ImageObject', url: `${SITE_URL}/branding/pharmaweb-logo-icon.svg` },
    },
  };
  const bcSchema = {
    '@context': 'https://schema.org',
    '@type': 'BreadcrumbList',
    itemListElement: [
      { '@type': 'ListItem', position: 1, name: 'Home', item: `${SITE_URL}/` },
      { '@type': 'ListItem', position: 2, name: 'Guides', item: `${SITE_URL}/blog` },
      { '@type': 'ListItem', position: 3, name: post.title, item: `${SITE_URL}/blog/${post.slug}` },
    ],
  };
  const bodyHtml = `<article style="max-width:820px;margin:0 auto;padding:40px 20px;font-family:Inter,sans-serif"><h1>${esc(post.title)}</h1><p>${esc(post.description)}</p>${post.sections
    .map(
      (sec) =>
        `<section><h2>${esc(sec.heading)}</h2>${(sec.paragraphs || []).map((p) => `<p>${esc(p)}</p>`).join('')}${sec.bullets ? `<ul>${sec.bullets.map((b) => `<li>${esc(b)}</li>`).join('')}</ul>` : ''}</section>`
    )
    .join('')}</article>`;

  writePage({
    routePath: `/blog/${post.slug}`,
    title: `${post.title} | PharmaWeb`,
    description: post.description,
    type: 'article',
    schemas: [articleSchema, bcSchema],
    bodyHtml,
  });
}

// 5. Legal & Auth pages
writePage({
  routePath: '/privacy',
  title: 'Privacy Policy | PharmaWeb',
  description: 'How PharmaWeb protects private pharmacy records, drug licence documents, and customer data through tenant isolation.',
});
writePage({
  routePath: '/terms',
  title: 'Terms of Service | PharmaWeb',
  description: 'PharmaWeb terms covering the ₹3,000 One-Time Package, ₹499/month subscription, and regulatory responsibility.',
});
writePage({
  routePath: '/login',
  title: 'Sign In | PharmaWeb',
  description: 'Sign in to your PharmaWeb pharmacy account.',
  noindex: true,
});
writePage({
  routePath: '/register',
  title: 'Register Your Pharmacy | PharmaWeb',
  description: 'Create your PharmaWeb account for the ₹3,000 One-Time Package or ₹499/month subscription.',
  noindex: true,
});

// 6. Static fallback sitemap.xml (backend serves dynamic /sitemap.xml including /p/:slug in Vercel Services mode)
const sitemapUrls = [
  '/',
  ...seoData.solutions.map((s) => `/${s.slug}`),
  '/blog',
  ...seoData.blogs.map((b) => `/blog/${b.slug}`),
  '/privacy',
  '/terms',
];
const sitemapXml = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${sitemapUrls
  .map((u) => `  <url><loc>${esc(`${SITE_URL}${u}`)}</loc></url>`)
  .join('\n')}\n</urlset>\n`;
fs.writeFileSync(path.join(distDir, 'sitemap.xml'), sitemapXml, 'utf8');

console.log(`Prerendered ${2 + seoData.solutions.length + 1 + seoData.blogs.length + 4} HTML routes + fallback sitemap.xml`);
