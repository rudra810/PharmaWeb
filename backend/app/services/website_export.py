import html
import io
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from app.models import Company, DrugLicence, PharmacyBranch, PharmacyWebsite, RegisteredPharmacist
from app.services.qr_service import generate_qr_png_bytes, generate_qr_svg

THEME_STYLES = {
    "emerald_clinical": {
        "primary": "#059669",
        "secondary": "#064E3B",
        "bg": "#F8FAFC",
        "hero_bg": "linear-gradient(135deg, #064E3B 0%, #059669 100%)",
        "card_bg": "#FFFFFF",
        "accent_soft": "#ECFDF5",
        "accent_border": "#A7F3D0",
        "ink": "#0F172A",
    },
    "modern_forest": {
        "primary": "#047857",
        "secondary": "#022C22",
        "bg": "#F3F7F5",
        "hero_bg": "linear-gradient(135deg, #022C22 0%, #065F46 65%, #0D9488 100%)",
        "card_bg": "#FFFFFF",
        "accent_soft": "#E6F4F1",
        "accent_border": "#99F6E4",
        "ink": "#0F172A",
    },
    "clean_minimal": {
        "primary": "#0F766E",
        "secondary": "#0F172A",
        "bg": "#FFFFFF",
        "hero_bg": "linear-gradient(135deg, #0F172A 0%, #1E293B 100%)",
        "card_bg": "#F8FAFC",
        "accent_soft": "#F0FDF4",
        "accent_border": "#BBF7D0",
        "ink": "#0F172A",
    },
}

PHARMAWEB_BADGE_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="32" height="32" fill="none">
  <rect x="2" y="2" width="60" height="60" rx="16" fill="#064E3B"/>
  <rect x="26" y="14" width="12" height="36" rx="4.5" fill="#FFFFFF"/>
  <rect x="14" y="26" width="36" height="12" rx="4.5" fill="#FFFFFF"/>
  <path d="M18 32C22 25 28 24 32 32C36 40 42 39 46 32" stroke="#059669" stroke-width="3" stroke-linecap="round" fill="none"/>
  <circle cx="32" cy="32" r="3.2" fill="#064E3B"/>
  <circle cx="52" cy="29.5" r="2.8" fill="#6EE7B7"/>
</svg>"""


def build_static_website_zip(
    company: Company,
    branch: PharmacyBranch,
    website: PharmacyWebsite,
    licences: list[DrugLicence],
    pharmacists: list[RegisteredPharmacist],
    public_medicines: list[dict],
    target_url: str,
) -> bytes:
    theme = THEME_STYLES.get(website.theme, THEME_STYLES["emerald_clinical"])
    name = branch.name or company.name
    safe_name = html.escape(name)
    safe_tagline = html.escape(website.tagline or "Trusted neighborhood pharmacy")
    safe_about = html.escape(
        website.about_text
        or "Serving our community with authentic medicines, transparent regulatory disclosures, and helpful pharmacist guidance."
    )
    address = ", ".join(
        [p for p in [branch.address_line1, branch.address_line2, branch.city, branch.district, branch.state, branch.pincode] if p]
    ) or "Address to be updated by pharmacy owner"
    last_updated = (
        website.last_stock_published_at or website.last_published_at or datetime.now(timezone.utc)
    ).strftime("%d %B %Y, %I:%M %p UTC")

    seo_title = html.escape(website.seo_title or f"{name} | Pharmacy Details & Medicine Availability")
    seo_desc = html.escape(
        website.seo_description
        or f"Official public information page for {name} in {branch.city or branch.state or 'India'}."
    )

    licence_cards = ""
    for lic in licences:
        if not lic.display_on_public_site:
            continue
        valid_str = lic.valid_until.strftime("%d %b %Y") if lic.valid_until else "Update validity date"
        licence_cards += f"""
        <div class="info-card">
          <div class="meta-label">{html.escape(lic.licence_type)}</div>
          <div class="meta-value">{html.escape(lic.licence_number)}</div>
          <div class="meta-sub">Holder: {html.escape(lic.holder_name)}</div>
          <div class="meta-sub">Authority: {html.escape(lic.issuing_authority or 'State Licensing Authority')}</div>
          <div class="meta-sub">Valid Until: {html.escape(valid_str)}</div>
        </div>"""
    if not licence_cards:
        licence_cards = '<div class="info-card"><div class="meta-sub">Drug licence details have not been added yet. Update <code>data/pharmacy-data.json</code> before publishing.</div></div>'

    pharm_cards = ""
    for p in pharmacists:
        if not p.display_on_public_site:
            continue
        pharm_cards += f"""
        <div class="info-card">
          <div class="meta-label">Registered Pharmacist</div>
          <div class="meta-value">{html.escape(p.full_name)}</div>
          <div class="meta-sub">Reg. No: {html.escape(p.registration_number)}</div>
          <div class="meta-sub">Council: {html.escape(p.council_name)}</div>
          <div class="meta-sub">Qualification: {html.escape(p.qualification)}</div>
        </div>"""
    if not pharm_cards:
        pharm_cards = '<div class="info-card"><div class="meta-sub">Registered pharmacist details have not been added yet. Update <code>data/pharmacy-data.json</code> before publishing.</div></div>'

    med_json_rows = json.dumps(public_medicines, indent=2)
    qr_svg = generate_qr_svg(target_url)
    qr_png = generate_qr_png_bytes(target_url)

    data_payload = {
        "pharmacy_name": name,
        "tagline": website.tagline,
        "about": website.about_text,
        "address": address,
        "phone": branch.phone or company.phone,
        "email": branch.email or company.email,
        "whatsapp": branch.whatsapp_number,
        "opening_hours": branch.opening_hours,
        "map_url": branch.map_url,
        "last_updated": last_updated,
        "disclaimer": website.custom_disclaimer
        or "This static website displays information provided by the pharmacy owner. Medicine availability is informational only and subject to change. Online ordering, prescription fulfilment, and home delivery are not enabled on this website.",
        "licences": [
            {
                "type": l.licence_type,
                "number": l.licence_number,
                "holder": l.holder_name,
                "authority": l.issuing_authority,
                "valid_until": l.valid_until.isoformat() if l.valid_until else None,
            }
            for l in licences
            if l.display_on_public_site
        ],
        "pharmacists": [
            {
                "name": p.full_name,
                "registration_number": p.registration_number,
                "council": p.council_name,
                "qualification": p.qualification,
            }
            for p in pharmacists
            if p.display_on_public_site
        ],
        "medicines": public_medicines,
    }

    index_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{seo_title}</title>
  <meta name="description" content="{seo_desc}" />
  <meta property="og:title" content="{seo_title}" />
  <meta property="og:description" content="{seo_desc}" />
  <meta property="og:type" content="website" />
  <link rel="icon" type="image/svg+xml" href="assets/pharmaweb-mark.svg" />
  <link rel="stylesheet" href="assets/styles.css" />
</head>
<body>
  <header class="hero">
    <div class="container hero-inner">
      <div class="brand-row">
        <img src="assets/pharmaweb-mark.svg" alt="PharmaWeb mark" class="brand-mark" />
        <span class="badge">Public Pharmacy Disclosure Page</span>
      </div>
      <h1>{safe_name}</h1>
      <p class="tagline">{safe_tagline}</p>
      <div class="hero-meta">
        <span>Last Updated: {html.escape(last_updated)}</span>
        <span>•</span>
        <span>{html.escape(branch.opening_hours or 'Contact store for hours')}</span>
      </div>
      <div class="cta-row">
        {f'<a class="btn btn-light" href="tel:{html.escape(branch.phone or company.phone)}">Call Pharmacy</a>' if (branch.phone or company.phone) else ''}
        {f'<a class="btn btn-outline" href="{html.escape(branch.map_url)}" target="_blank" rel="noopener">Open Location Map</a>' if branch.map_url else ''}
      </div>
    </div>
  </header>

  <main class="container main-content">
    <section class="card">
      <h2>About &amp; Contact Information</h2>
      <p class="body-text">{safe_about}</p>
      <div class="grid grid-3">
        <div class="info-card">
          <div class="meta-label">Licensed Premises Address</div>
          <div class="meta-sub">{html.escape(address)}</div>
        </div>
        <div class="info-card">
          <div class="meta-label">Phone &amp; Email</div>
          <div class="meta-sub">Phone: {html.escape(branch.phone or company.phone or 'Not provided')}</div>
          <div class="meta-sub">Email: {html.escape(branch.email or company.email or 'Not provided')}</div>
          <div class="meta-sub">WhatsApp: {html.escape(branch.whatsapp_number or 'Not provided')}</div>
        </div>
        <div class="info-card">
          <div class="meta-label">Hours &amp; Location</div>
          <div class="meta-sub">{html.escape(branch.opening_hours or 'Not specified')}</div>
          {f'<div class="meta-sub"><a href="{html.escape(branch.map_url)}" target="_blank" rel="noopener">View on Google Maps →</a></div>' if branch.map_url else ''}
        </div>
      </div>
    </section>

    <section class="card">
      <h2>Drug Licence Disclosures</h2>
      <div class="grid grid-2">{licence_cards}</div>
    </section>

    <section class="card">
      <h2>Registered Pharmacist Details</h2>
      <div class="grid grid-2">{pharm_cards}</div>
    </section>

    <section class="card">
      <div class="section-head">
        <div>
          <h2>Medicine Availability</h2>
          <p class="muted">Informational listing only. Please confirm availability directly at the pharmacy counter.</p>
        </div>
        <input id="med-search" type="search" placeholder="Search medicine or generic name..." />
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Brand Name</th>
              <th>Generic / Composition</th>
              <th>Strength &amp; Form</th>
              <th>Category</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody id="med-body"></tbody>
        </table>
      </div>
    </section>

    <section class="card qr-section">
      <div>
        <h2>Scan QR Code</h2>
        <p class="muted">Display this QR code at your pharmacy counter so visitors can open this page directly on their phones.</p>
        <p class="muted small">Target URL: {html.escape(target_url)}</p>
      </div>
      <div class="qr-box">
        <img src="assets/qr-code.svg" alt="Pharmacy QR Code" />
      </div>
    </section>
  </main>

  <footer class="footer">
    <div class="container">
      <p class="disclaimer">{html.escape(data_payload["disclaimer"])}</p>
      <p class="responsibility">
        <strong>Owner Responsibility Notice:</strong> This is a static website package. The pharmacy owner is solely responsible for hosting, domain renewal, security updates, and keeping legally required disclosures and medicine availability current. A static website does not automatically guarantee ongoing regulatory compliance.
      </p>
      <p class="powered">Website generated with <strong>PharmaWeb</strong> • Static Package (₹3,000 One-Time Edition)</p>
    </div>
  </footer>

  <script src="assets/app.js"></script>
</body>
</html>
"""

    css = f"""* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{
  font-family: Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  background: {theme['bg']};
  color: {theme['ink']};
  line-height: 1.6;
}}
.container {{ max-width: 1080px; margin: 0 auto; padding: 0 20px; }}
.hero {{ background: {theme['hero_bg']}; color: #fff; padding: 48px 0 40px; }}
.brand-row {{ display: flex; align-items: center; gap: 12px; margin-bottom: 18px; }}
.brand-mark {{ width: 34px; height: 34px; border-radius: 9px; background: rgba(255,255,255,0.12); padding: 2px; }}
.badge {{
  font-size: 12px; font-weight: 600; letter-spacing: 0.04em; text-transform: uppercase;
  background: rgba(255,255,255,0.16); padding: 6px 12px; border-radius: 999px;
}}
.hero h1 {{ font-size: clamp(28px, 4vw, 42px); font-weight: 800; letter-spacing: -0.02em; }}
.tagline {{ font-size: 17px; color: rgba(255,255,255,0.88); margin-top: 8px; max-width: 680px; }}
.hero-meta {{ display: flex; flex-wrap: wrap; gap: 10px; margin-top: 16px; font-size: 13px; color: rgba(255,255,255,0.82); }}
.cta-row {{ display: flex; flex-wrap: wrap; gap: 12px; margin-top: 22px; }}
.btn {{ display: inline-block; padding: 10px 20px; border-radius: 10px; font-weight: 600; text-decoration: none; font-size: 14px; }}
.btn-light {{ background: #fff; color: {theme['secondary']}; }}
.btn-outline {{ border: 1px solid rgba(255,255,255,0.5); color: #fff; }}
.main-content {{ padding: 28px 20px 48px; display: grid; gap: 20px; }}
.card {{
  background: {theme['card_bg']}; border: 1px solid #e2e8f0; border-radius: 16px;
  padding: 24px; box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
}}
.card h2 {{ font-size: 20px; color: {theme['secondary']}; margin-bottom: 12px; }}
.body-text {{ color: #334155; margin-bottom: 18px; }}
.grid {{ display: grid; gap: 14px; }}
.grid-2 {{ grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); }}
.grid-3 {{ grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); }}
.info-card {{
  background: {theme['accent_soft']}; border: 1px solid {theme['accent_border']};
  border-radius: 12px; padding: 16px;
}}
.meta-label {{ font-size: 12px; text-transform: uppercase; letter-spacing: 0.05em; font-weight: 700; color: {theme['primary']}; margin-bottom: 6px; }}
.meta-value {{ font-size: 16px; font-weight: 700; color: {theme['secondary']}; margin-bottom: 4px; }}
.meta-sub {{ font-size: 13.5px; color: #334155; }}
.meta-sub a {{ color: {theme['primary']}; font-weight: 600; }}
.section-head {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 12px; margin-bottom: 16px; }}
.muted {{ color: #64748b; font-size: 13.5px; }}
.small {{ font-size: 12px; margin-top: 6px; word-break: break-all; }}
#med-search {{
  padding: 10px 14px; border-radius: 10px; border: 1px solid #cbd5e1; min-width: 240px; font-size: 14px;
}}
.table-wrap {{ overflow-x: auto; }}
table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
th, td {{ text-align: left; padding: 12px 10px; border-bottom: 1px solid #e2e8f0; }}
th {{ font-size: 12px; text-transform: uppercase; color: #475569; background: #f8fafc; }}
.pill {{ display: inline-block; padding: 3px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; }}
.pill-in {{ background: #d1fae5; color: #065f46; }}
.pill-out {{ background: #fee2e2; color: #991b1b; }}
.qr-section {{ display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 20px; }}
.qr-box {{ background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 12px; }}
.qr-box img {{ width: 140px; height: 140px; display: block; }}
.footer {{ background: #0f172a; color: #cbd5e1; padding: 28px 0; font-size: 13px; }}
.disclaimer, .responsibility {{ margin-bottom: 10px; }}
.powered {{ color: #6ee7b7; margin-top: 8px; }}
"""

    app_js = f"""const MEDICINES = {med_json_rows};

function renderMedicines(list) {{
  const tbody = document.getElementById('med-body');
  if (!tbody) return;
  if (!list.length) {{
    tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;color:#64748b;padding:24px;">No medicines matched your search.</td></tr>';
    return;
  }}
  tbody.innerHTML = list.map(m => {{
    const pillClass = m.in_stock ? 'pill-in' : 'pill-out';
    const label = m.in_stock ? 'Available' : 'Out of Stock';
    const esc = (v) => String(v || '').replace(/[&<>"']/g, s => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[s]));
    return `<tr>
      <td><strong>${{esc(m.brand_name)}}</strong></td>
      <td>${{esc(m.generic_name || m.composition || '-')}}</td>
      <td>${{esc([m.strength, m.dosage_form].filter(Boolean).join(' • ') || '-')}}</td>
      <td>${{esc(m.category || 'General')}}</td>
      <td><span class="pill ${{pillClass}}">${{label}}</span></td>
    </tr>`;
  }}).join('');
}}

document.addEventListener('DOMContentLoaded', () => {{
  renderMedicines(MEDICINES);
  const input = document.getElementById('med-search');
  if (input) {{
    input.addEventListener('input', (e) => {{
      const q = e.target.value.trim().toLowerCase();
      if (!q) return renderMedicines(MEDICINES);
      renderMedicines(MEDICINES.filter(m =>
        (m.brand_name || '').toLowerCase().includes(q) ||
        (m.generic_name || '').toLowerCase().includes(q) ||
        (m.composition || '').toLowerCase().includes(q) ||
        (m.category || '').toLowerCase().includes(q)
      ));
    }});
  }}
}});
"""

    readme = f"""# {name} — Static Pharmacy Website Package

Generated by **PharmaWeb** (One-Time Website Package — ₹3,000).

## Package Contents
- `index.html` — Responsive public pharmacy website with SEO metadata.
- `assets/styles.css` — Theme styles (`{website.theme}`).
- `assets/app.js` — Client-side medicine catalogue search.
- `assets/qr-code.svg` & `assets/qr-code.png` — Printable counter QR codes.
- `assets/pharmaweb-mark.svg` — PharmaWeb brand emblem.
- `data/pharmacy-data.json` — Editable structured backup of your website content.
- `HOSTING_AND_MAINTENANCE.md` — Step-by-step guide to deploy and update independently.

## Quick Local Preview
Open `index.html` in any modern web browser. No server required.
"""

    hosting_md = f"""# Hosting, Updating & Maintenance Guide

Thank you for purchasing the **PharmaWeb One-Time Static Website Package**.

## What Is Included vs. Not Included
- **Included:** Complete static website source files, responsive theme, QR code files (`SVG` & `PNG`), SEO metadata, and this guide.
- **Not Included:** Ongoing web hosting, custom domain fees, managed inventory dashboard, GST billing software, automated updates, or ongoing technical support.

## Free Static Hosting Options
1. **Netlify Drop:** Visit `https://app.netlify.com/drop` and drag this entire unzipped folder into the page.
2. **GitHub Pages:** Upload these files to a public GitHub repository, open **Settings → Pages**, choose `main` branch and `/root`, then save.
3. **Cloudflare Pages / Vercel:** Connect your Git repository containing these files and deploy with no build step (static output directory `.`).

## Updating Content Independently
1. Open `index.html` in a text editor (VS Code or Notepad) to update pharmacy name, address, phone number, drug licence details, registered pharmacist details, or the **Last Updated** date.
2. To update the medicine availability list, edit the `MEDICINES` array at the top of `assets/app.js` (and keep `data/pharmacy-data.json` aligned for your records).
3. Re-upload the updated folder to your hosting provider.

## Important Regulatory Responsibility Notice
- Static websites do **not** automatically stay compliant with changing laws or notifications.
- You (the pharmacy owner) are solely responsible for verifying applicable rules (Drugs and Cosmetics Rules, state drug control orders, etc.) and keeping all displayed licence numbers, pharmacist registration details, premises address, and stock availability timestamps accurate and current.
- If you want an automatically managed website with inventory sync, GST billing, expiry tracking, and support, consider upgrading to the **PharmaWeb Monthly Subscription (₹499/month)**.
"""

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("index.html", index_html)
        zf.writestr("assets/styles.css", css)
        zf.writestr("assets/app.js", app_js)
        zf.writestr("assets/qr-code.svg", qr_svg)
        zf.writestr("assets/qr-code.png", qr_png)
        zf.writestr("assets/pharmaweb-mark.svg", PHARMAWEB_BADGE_SVG)
        zf.writestr("data/pharmacy-data.json", json.dumps(data_payload, indent=2))
        zf.writestr("README.md", readme)
        zf.writestr("HOSTING_AND_MAINTENANCE.md", hosting_md)
    return buf.getvalue()
