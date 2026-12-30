from xml.sax.saxutils import escape

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.models import Company, PharmacyWebsite

router = APIRouter(tags=["SEO"])

STATIC_PATHS = [
    ("/", "1.0", "weekly"),
    ("/pharmacy-management-software", "0.9", "weekly"),
    ("/medical-store-management-software", "0.9", "weekly"),
    ("/medical-shop-software", "0.9", "weekly"),
    ("/pharmacy-billing-software", "0.9", "weekly"),
    ("/pharmacy-inventory-management-software", "0.9", "weekly"),
    ("/pharmacy-software-pricing-india", "0.9", "weekly"),
    ("/drug-licence-management-software", "0.9", "weekly"),
    ("/blog", "0.8", "weekly"),
    ("/blog/how-to-manage-a-medical-store", "0.7", "monthly"),
    ("/blog/pharmacy-stock-management-guide", "0.7", "monthly"),
    ("/blog/drug-licence-documentation-india", "0.7", "monthly"),
    ("/blog/medical-store-inventory-management", "0.7", "monthly"),
    ("/blog/pharmacy-software-pricing-india-guide", "0.7", "monthly"),
    ("/blog/pharmacy-billing-and-record-management", "0.7", "monthly"),
    ("/privacy", "0.3", "yearly"),
    ("/terms", "0.3", "yearly"),
]


@router.get("/sitemap.xml", include_in_schema=False)
def dynamic_sitemap(db: Session = Depends(get_db)):
    settings = get_settings()
    base = settings.FRONTEND_URL.rstrip("/")
    urls: list[str] = []

    for path, priority, freq in STATIC_PATHS:
        loc = escape(f"{base}{path}")
        urls.append(
            f"  <url><loc>{loc}</loc><changefreq>{freq}</changefreq><priority>{priority}</priority></url>"
        )

    # Include only active, published public pharmacy disclosure pages (never private tenant routes)
    published_sites = (
        db.query(PharmacyWebsite)
        .join(Company, PharmacyWebsite.company_id == Company.id)
        .filter(
            PharmacyWebsite.is_published.is_(True),
            Company.status == "active",
        )
        .all()
    )
    for site in published_sites:
        loc = escape(f"{base}/p/{site.slug}")
        lastmod = (site.last_published_at or site.updated_at).strftime("%Y-%m-%d")
        urls.append(
            f"  <url><loc>{loc}</loc><lastmod>{lastmod}</lastmod><changefreq>weekly</changefreq><priority>0.6</priority></url>"
        )

    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(urls)
        + "\n</urlset>\n"
    )
    return Response(content=xml, media_type="application/xml")


@router.get("/robots.txt", include_in_schema=False)
def robots_txt():
    settings = get_settings()
    base = settings.FRONTEND_URL.rstrip("/")
    body = f"""User-agent: *
Allow: /
Allow: /p/
Allow: /blog/
Disallow: /dashboard
Disallow: /dashboard/
Disallow: /admin
Disallow: /admin/
Disallow: /login
Disallow: /register
Disallow: /api/

Sitemap: {base}/sitemap.xml
"""
    return Response(content=body, media_type="text/plain")
