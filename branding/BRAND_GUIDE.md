# PharmaWeb Brand Identity Guide

The canonical official PharmaWeb logo master file is **`logo.png`** (`1254 × 1254`, RGBA transparent PNG) at the repository root.

All web, dashboard, favicon, PWA, and social-sharing assets in `/branding` and `/frontend/public/branding` are derived directly from the original `logo.png` without redrawing or approximating any mark.

## Generated Assets

| File | Dimensions | Usage |
|---|---|---|
| `pharmaweb-logo.png` | `560 × 442` | Stacked full official logo (mobile auth screens, hero/centered marks) |
| `pharmaweb-logo-horizontal.png` | `636 × 160` | Horizontal lockup composed strictly from the original emblem + wordmark (navbar, expanded sidebar, payment cards, footers) |
| `pharmaweb-icon.png` | `512 × 512` | Square emblem mark (loading states, compact cards, structured data logo, exported static website ZIPs) |
| `favicon.ico` | `16 / 32 / 48` | Browser tab icon (`/favicon.ico`) |
| `favicon-16.png` / `favicon-32.png` | `16 × 16`, `32 × 32` | PNG browser favicons |
| `apple-touch-icon.png` | `180 × 180` | iOS home screen icon (white background) |
| `pwa-192.png` / `pwa-512.png` | `192 × 192`, `512 × 512` | PWA manifest icons (`maskable`, white background with safe padding) |
| `social-share.png` | `1200 × 630` | Open Graph / Twitter social preview image |

## Display Rules

- Always use the centralized `BrandLogo` component (`frontend/src/components/BrandLogo.tsx`) and `BRAND_ASSETS` constants.
- Never stretch or distort the logo — keep `object-contain` and intrinsic aspect ratios (`width` / `height` attributes set).
- Always provide meaningful alt text: `alt="PharmaWeb"`.
- On dark green surfaces (`bg-brand-950`), pass `dark` to `BrandLogo` so the untouched original logo renders on a clean white surface with crisp contrast.
