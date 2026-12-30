# PharmaWeb SEO Audit & Implementation Report

**Date:** December 2026  
**Scope:** Technical SEO, Core Web Vitals, Dedicated Solution Pages, Blog Architecture, Conversion Optimization, and Vercel Services Compatibility.

---

## 1. Existing Issues Identified

1. **Empty CSR shell (`<div id="root"></div>`) on all routes:** Crawlers and non-JS bots received the same generic title/meta description and zero body HTML across routes.
2. **No `sitemap.xml` or `robots.txt`:** Search engines had no machine-readable URL map or disallow rules for private dashboards/admin/auth routes.
3. **Missing canonical URLs, Twitter Cards, and structured data (`JSON-LD`):** No `Organization`, `WebSite`, `SoftwareApplication`, `BreadcrumbList`, `FAQPage`, or `BlogPosting` markup existed.
4. **No `noindex` protection on private routes:** `/dashboard/*`, `/admin/*`, `/login`, and `/register` lacked both `<meta name="robots" content="noindex, nofollow">` and HTTP `X-Robots-Tag` headers.
5. **Single large JS bundle (`~955 kB`):** Heavy dashboard/Recharts code loaded upfront even on the public marketing homepage, hurting LCP and INP.
6. **Missing explicit image dimensions on `BrandLogo`:** Risk of minor layout shift (CLS).
7. **Missing dedicated search-intent pages & content hub:** All product messaging lived on a single landing page with no solution pages, comparison matrix, blog guides, or WhatsApp contact CTA.
8. **No `301` redirects** for common alias/obsolete URLs (`/pricing`, `/features`, `/signup`, `/pos`, `/inventory`, etc.).

---

## 2. Technical Fixes Implemented

| Area | Implementation |
|---|---|
| **Dynamic Metadata Engine** | [SeoHead.tsx](file:///C:/Users/ratho/OneDrive/Desktop/PharmaWeb/frontend/src/components/SeoHead.tsx) sets unique `<title>`, `description`, `robots`, `canonical`, Open Graph (`en_IN`), Twitter Cards, and JSON-LD schemas per route. |
| **Build-Time Static Prerendering** | [prerender.mjs](file:///C:/Users/ratho/OneDrive/Desktop/PharmaWeb/frontend/scripts/prerender.mjs) runs automatically during `npm run build`, outputting complete `dist/<route>/index.html` with unique head metadata, JSON-LD, and crawlable semantic HTML inside `<div id="root">`. |
| **Dynamic `sitemap.xml` & `robots.txt`** | FastAPI [seo.py](file:///C:/Users/ratho/OneDrive/Desktop/PharmaWeb/backend/app/api/v1/seo.py) serves `/sitemap.xml` (including every active, published `/p/{slug}` page from DB) and `/robots.txt` disallowing `/dashboard`, `/admin`, `/login`, `/register`, and `/api/`. Routed via root [vercel.json](file:///C:/Users/ratho/OneDrive/Desktop/PharmaWeb/vercel.json), with static fallback in `dist/sitemap.xml` & `public/robots.txt`. |
| **Private Route Protection** | Both `<SeoHead noindex />` and Vercel HTTP `X-Robots-Tag: noindex, nofollow` headers protect `/dashboard`, `/admin`, `/login`, and `/register`. |
| **Structured Data (Authentic Only)** | `Organization`, `WebSite`, `SoftwareApplication` (real ₹3,000 & ₹499/mo INR offers — zero fake ratings/reviews), `BreadcrumbList`, `FAQPage`, and `BlogPosting` schemas. |
| **Core Web Vitals (LCP / CLS / INP)** | Route-level `React.lazy()` code splitting in [App.tsx](file:///C:/Users/ratho/OneDrive/Desktop/PharmaWeb/frontend/src/App.tsx), Rollup `manualChunks` (`react-vendor`, `charts`) in [vite.config.ts](file:///C:/Users/ratho/OneDrive/Desktop/PharmaWeb/frontend/vite.config.ts), explicit `width`/`height` on `BrandLogo`, lightweight vector product UI previews ([ProductPreview.tsx](file:///C:/Users/ratho/OneDrive/Desktop/PharmaWeb/frontend/src/components/ProductPreview.tsx)), immutable cache headers for `/branding/*`, and `display=swap` webfont loading. |
| **Permanent Redirects** | 301 redirects in [vercel.json](file:///C:/Users/ratho/OneDrive/Desktop/PharmaWeb/vercel.json) (`/pricing`, `/features`, `/home`, `/signup`, `/signin`, `/pos`, `/inventory`, `/licence`, `/guides`). |
| **Conversion Optimization** | Shared [MarketingChrome.tsx](file:///C:/Users/ratho/OneDrive/Desktop/PharmaWeb/frontend/src/components/MarketingChrome.tsx) header/footer with internal links, clear **Start Free Demo / Get Started** CTAs, full ₹3,000 vs ₹499/mo feature comparison table, configurable WhatsApp contact CTA (`VITE_WHATSAPP_NUMBER`), and mobile `inputMode`/`autoComplete` form hints. |

---

## 3. Pages Created

### Dedicated Solution Landing Pages (7)
1. `/pharmacy-management-software`
2. `/medical-store-management-software`
3. `/medical-shop-software`
4. `/pharmacy-billing-software`
5. `/pharmacy-inventory-management-software`
6. `/pharmacy-software-pricing-india`
7. `/drug-licence-management-software`

### Blog / Guides Hub (7 routes)
1. `/blog` — Index page
2. `/blog/how-to-manage-a-medical-store`
3. `/blog/pharmacy-stock-management-guide`
4. `/blog/drug-licence-documentation-india`
5. `/blog/medical-store-inventory-management`
6. `/blog/pharmacy-software-pricing-india-guide`
7. `/blog/pharmacy-billing-and-record-management`

All content is original, stored cleanly in [seo-data.json](file:///C:/Users/ratho/OneDrive/Desktop/PharmaWeb/frontend/src/data/seo-data.json) (single source of truth for React + prerenderer), avoids keyword stuffing, makes zero unsupported compliance claims, and includes no fake reviews or doorway pages.

---

## 4. Outstanding Tasks (Requires Production Inputs / Ongoing Action)

- [ ] Set `VITE_SITE_URL` to your real custom domain (e.g., `https://pharmaweb.in`) in Vercel environment variables before rebuilding.
- [ ] Set `VITE_WHATSAPP_NUMBER` (international digits only, e.g. `919876543210`) so WhatsApp CTAs open directly to your official business chat.
- [ ] Verify the domain and submit `https://<your-domain>/sitemap.xml` in **Google Search Console** and **Bing Webmaster Tools**.
- [ ] Optionally replace the illustrative `ProductPreview` vector UI cards with compressed WebP screenshots captured from the live production app (`width`/`height` specified).
- [ ] Generate a raster PNG Open Graph image (`1200×630`) alongside `social-share.svg` for social networks (e.g., WhatsApp/LinkedIn/X) that prefer PNG over SVG previews.
- [ ] Run **Lighthouse / PageSpeed Insights** on the live Vercel deployment to confirm real-world LCP, CLS, and INP scores.
- [ ] Have a qualified Indian pharmacy/GST regulatory reviewer approve blog articles whenever Drugs & Cosmetics Rules or GST notifications change.
