import { useEffect } from 'react';

export const SITE_URL = (import.meta.env.VITE_SITE_URL || 'https://pharmaweb.in').replace(/\/$/, '');
export const SITE_NAME = 'PharmaWeb';
export const DEFAULT_OG_IMAGE = `${SITE_URL}/branding/social-share.svg`;
export const WHATSAPP_NUMBER = (import.meta.env.VITE_WHATSAPP_NUMBER || '').replace(/\D/g, '');

export interface SeoProps {
  title: string;
  description: string;
  path: string;
  noindex?: boolean;
  type?: 'website' | 'article';
  image?: string;
  publishedTime?: string;
  modifiedTime?: string;
  schemas?: Record<string, any>[];
}

function setMetaTag(attr: 'name' | 'property', key: string, content: string) {
  let el = document.head.querySelector(`meta[${attr}="${key}"]`) as HTMLMetaElement | null;
  if (!el) {
    el = document.createElement('meta');
    el.setAttribute(attr, key);
    document.head.appendChild(el);
  }
  el.setAttribute('content', content);
}

function setCanonical(href: string) {
  let el = document.head.querySelector('link[rel="canonical"]') as HTMLLinkElement | null;
  if (!el) {
    el = document.createElement('link');
    el.setAttribute('rel', 'canonical');
    document.head.appendChild(el);
  }
  el.setAttribute('href', href);
}

export function SeoHead({
  title,
  description,
  path,
  noindex = false,
  type = 'website',
  image = DEFAULT_OG_IMAGE,
  publishedTime,
  modifiedTime,
  schemas = [],
}: SeoProps) {
  useEffect(() => {
    const cleanPath = path.startsWith('/') ? path : `/${path}`;
    const canonical = `${SITE_URL}${cleanPath === '/' ? '/' : cleanPath}`;

    document.title = title;
    setMetaTag('name', 'description', description);
    setMetaTag('name', 'robots', noindex ? 'noindex, nofollow' : 'index, follow, max-image-preview:large');
    setCanonical(canonical);

    // Open Graph
    setMetaTag('property', 'og:site_name', SITE_NAME);
    setMetaTag('property', 'og:type', type);
    setMetaTag('property', 'og:title', title);
    setMetaTag('property', 'og:description', description);
    setMetaTag('property', 'og:url', canonical);
    setMetaTag('property', 'og:image', image.startsWith('http') ? image : `${SITE_URL}${image}`);
    setMetaTag('property', 'og:locale', 'en_IN');

    // Twitter Cards
    setMetaTag('name', 'twitter:card', 'summary_large_image');
    setMetaTag('name', 'twitter:title', title);
    setMetaTag('name', 'twitter:description', description);
    setMetaTag('name', 'twitter:image', image.startsWith('http') ? image : `${SITE_URL}${image}`);

    if (type === 'article' && publishedTime) {
      setMetaTag('property', 'article:published_time', publishedTime);
    }
    if (type === 'article' && modifiedTime) {
      setMetaTag('property', 'article:modified_time', modifiedTime);
    }

    // Clear previous dynamic JSON-LD blocks managed by SeoHead
    document.head.querySelectorAll('script[data-pw-seo="true"]').forEach((node) => node.remove());

    if (!noindex && schemas.length > 0) {
      schemas.forEach((schema) => {
        const script = document.createElement('script');
        script.type = 'application/ld+json';
        script.setAttribute('data-pw-seo', 'true');
        script.textContent = JSON.stringify(schema);
        document.head.appendChild(script);
      });
    }
  }, [title, description, path, noindex, type, image, publishedTime, modifiedTime, JSON.stringify(schemas)]);

  return null;
}

export function buildOrganizationSchema() {
  return {
    '@context': 'https://schema.org',
    '@type': 'Organization',
    name: 'PharmaWeb',
    url: SITE_URL,
    logo: `${SITE_URL}/branding/pharmaweb-logo-icon.svg`,
    description:
      'Pharmacy management software and public pharmacy disclosure website platform built for independent Indian medical stores.',
    areaServed: 'IN',
  };
}

export function buildWebSiteSchema() {
  return {
    '@context': 'https://schema.org',
    '@type': 'WebSite',
    name: 'PharmaWeb',
    url: SITE_URL,
    inLanguage: 'en-IN',
  };
}

export function buildSoftwareAppSchema(priceInr = 499, description?: string) {
  return {
    '@context': 'https://schema.org',
    '@type': 'SoftwareApplication',
    name: 'PharmaWeb',
    applicationCategory: 'BusinessApplication',
    operatingSystem: 'Web Browser',
    url: SITE_URL,
    description:
      description ||
      'Web-based pharmacy management software featuring compliance record keeping, batch-wise stock management, GST billing, and public pharmacy disclosure websites.',
    offers: [
      {
        '@type': 'Offer',
        name: 'One-Time Package (Basic)',
        price: '3000',
        priceCurrency: 'INR',
        description:
          'One-time payment for Pharmacy Details compliance form, simple Stock Management, QR code, and exportable static website ZIP.',
      },
      {
        '@type': 'Offer',
        name: 'PharmaWeb Monthly Subscription',
        price: String(priceInr),
        priceCurrency: 'INR',
        priceSpecification: {
          '@type': 'UnitPriceSpecification',
          price: String(priceInr),
          priceCurrency: 'INR',
          unitText: 'MONTH',
        },
        description:
          'Monthly SaaS subscription with managed public website, GST billing/POS, FEFO inventory, purchases, reports, and up to 3 staff accounts.',
      },
    ],
  };
}

export function buildBreadcrumbSchema(items: { name: string; path: string }[]) {
  return {
    '@context': 'https://schema.org',
    '@type': 'BreadcrumbList',
    itemListElement: items.map((it, idx) => ({
      '@type': 'ListItem',
      position: idx + 1,
      name: it.name,
      item: `${SITE_URL}${it.path === '/' ? '/' : it.path}`,
    })),
  };
}

export function buildFaqSchema(faqs: { q: string; a: string }[]) {
  return {
    '@context': 'https://schema.org',
    '@type': 'FAQPage',
    mainEntity: faqs.map((f) => ({
      '@type': 'Question',
      name: f.q,
      acceptedAnswer: {
        '@type': 'Answer',
        text: f.a,
      },
    })),
  };
}

export function buildArticleSchema(post: {
  title: string;
  description: string;
  slug: string;
  publishedAt: string;
  updatedAt: string;
}) {
  return {
    '@context': 'https://schema.org',
    '@type': 'BlogPosting',
    headline: post.title,
    description: post.description,
    url: `${SITE_URL}/blog/${post.slug}`,
    image: DEFAULT_OG_IMAGE,
    datePublished: post.publishedAt,
    dateModified: post.updatedAt,
    author: {
      '@type': 'Organization',
      name: 'PharmaWeb Editorial Team',
      url: SITE_URL,
    },
    publisher: {
      '@type': 'Organization',
      name: 'PharmaWeb',
      logo: {
        '@type': 'ImageObject',
        url: `${SITE_URL}/branding/pharmaweb-logo-icon.svg`,
      },
    },
    mainEntityOfPage: {
      '@type': 'WebPage',
      '@id': `${SITE_URL}/blog/${post.slug}`,
    },
  };
}

export function getWhatsAppUrl(message: string): string {
  const encoded = encodeURIComponent(message);
  if (WHATSAPP_NUMBER) {
    return `https://wa.me/${WHATSAPP_NUMBER}?text=${encoded}`;
  }
  // Safe fallback until VITE_WHATSAPP_NUMBER is configured (opens WhatsApp composer without a fake number)
  return `https://wa.me/?text=${encoded}`;
}
