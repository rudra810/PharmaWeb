# PharmaWeb — Complete Pharmacy SaaS Platform

**PharmaWeb** is a production-oriented, multi-tenant pharmacy SaaS platform built for independent Indian medical stores and pharmacy chains.

It delivers **two distinct products** in a single cohesive codebase:
1. **Product A — One-Time Pharmacy Website (₹3,000 one-time):** Complete editable static website source code ZIP export with printable QR codes (`SVG` & `PNG`), SEO metadata, licence/pharmacist disclosures, searchable medicine availability, and owner self-hosting documentation. No ongoing hosting, dashboard, billing, or technical support included.
2. **Product B — PharmaWeb Subscription (₹499/month):** Managed public pharmacy website (`/p/your-pharmacy`), full owner dashboard (15 modules), batch-wise FEFO inventory, GST billing & POS, PDF invoices, thermal receipt printing, returns, purchases, suppliers, customers, reports, staff management (up to 3 staff on base plan), compliance checklist, manual UPI payment verification, and platform super-admin portal.

> **Important Regulatory & Tax Notice:** PharmaWeb is **not** government-approved and does **not** automatically guarantee ongoing regulatory, licensing, or GST compliance. Regulatory disclosure fields are configurable so they can be updated after reviewing signed government orders and applicable Drugs & Cosmetics Rules. Invoice formats and GST calculations should be reviewed by a qualified Indian GST professional. Initial public websites are informational only (no online medicine ordering, prescription fulfilment, or delivery).

---

## Repository Structure

```text
PharmaWeb/
├── frontend/          # React + TypeScript + Vite + Tailwind + Recharts
├── backend/           # Python FastAPI + SQLAlchemy 2 + Alembic + Pydantic 2
├── branding/          # Original PharmaWeb SVG logo kit, favicon, PWA icon & OG card
├── docs/              # Deployment, User Manual, Onboarding & API documentation
├── scripts/           # Development-only seed script (synthetic demo data)
├── docker-compose.yml # PostgreSQL 16 + FastAPI backend + Nginx frontend
├── .env.example       # Safe environment variable template (no real secrets)
├── .gitignore
└── README.md
```

## Quick Start (Windows PowerShell)

### Prerequisites
- Python 3.12+ (tested on Python 3.13.1)
- Node.js 20+ and npm (tested on Node v25.6.0)
- Git
- *(Optional for PostgreSQL/Docker)* Docker Desktop or Supabase PostgreSQL URL

### 1. Backend Setup (zero-config SQLite default for local dev)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

- Health check: `http://localhost:8000/health`
- Interactive OpenAPI docs: `http://localhost:8000/docs`

### 2. Optional Development-Only Demo Data

```powershell
# From repo root (NEVER run with real pharmacy data or in production)
.\backend\.venv\Scripts\python.exe scripts\seed_demo.py --dev-only
```

Synthetic demo credentials created by the seed script:
- Email: `owner@demo-pharmaweb.example`
- Password: `DemoPass@2026` (override with `DEMO_OWNER_PASSWORD`)
- Public website: `http://localhost:5173/p/arogya-demo-medical`
- To also create a local super-admin, set `SEED_SUPER_ADMIN_EMAIL` and `SEED_SUPER_ADMIN_PASSWORD` in your environment before running the seed script. No default production admin password exists in code.

### 3. Frontend Setup

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api` and `/uploads` straight to `http://localhost:8000`.

### 4. Running Automated Tests & Production Build

```powershell
# Backend tests (auth, tenant isolation, FEFO, expiry block, GST, returns, PDF, QR, static ZIP, RBAC, staff limit)
cd backend
.\.venv\Scripts\pytest.exe -v

# Frontend tests & production build
cd ..\frontend
npm test
npm run build
```

### 5. Local Docker Compose (with PostgreSQL 16)

```powershell
Copy-Item .env.example .env
# Edit SECRET_KEY in .env first
docker compose up --build
```

## Key Features Implemented

- **Brand Identity (`/branding`):** Original emerald/forest pharmacy-cross + connected web node SVG kit (`main`, `horizontal`, `icon`, `light`, `dark`, `favicon`, `pwa-icon`, `social-share`, and `BRAND_GUIDE.md`).
- **Multi-Tenant Architecture:** 22 database entities with strict `company_id` + `branch_id` isolation enforced at the API & DB query layers.
- **15 Dashboard Modules:** Overview, My Pharmacy & Compliance, Website Management, Inventory, Medicine Catalogue, Batch Management, Billing/POS, Sales, Purchases, Suppliers, Customers, Reports, Staff Management, Subscription, Settings & Audit Logs.
- **Public Pharmacy Website Generator:** 3 switchable themes (`emerald_clinical`, `modern_forest`, `clean_minimal`), `/p/:slug`, live QR SVG/PNG, stock publication timestamps, and standalone static ZIP export.
- **GST Billing / POS:** Fast search & barcode support, FEFO batch auto-allocation, hard block against expired/insufficient stock, CGST/SGST & IGST, inclusive/exclusive modes, idempotency protection against duplicate bills, PDF invoice generation (`ReportLab`), thermal-receipt printing, WhatsApp share workflow, cancellations, and partial/full sales returns.
- **Super-Admin Portal (`/admin`):** Tenant management, licence verification with private document downloads, manual UPI payment verification, subscription activation/expiry, support ticket replies, and global audit trail.
- **Payments Architecture:** Manual UPI instructions & UTR verification active out-of-the-box, plus a clean `PaymentProvider` abstraction (`RazorpayProvider`) ready for live credentials without faking live charges.

## Publishing to GitHub

If `gh` CLI is not authenticated locally, publish using:

```powershell
git remote add origin https://github.com/<your-username>/PharmaWeb.git
git branch -M main
git push -u origin main
```

## Documentation

- [Deployment Guide (Vercel, Render, Supabase & Backup)](docs/DEPLOYMENT.md)
- [Pharmacy Owner & Onboarding Manual](docs/USER_MANUAL.md)
- [API Reference Guide](docs/API_GUIDE.md)
- [Brand Identity Guide](branding/BRAND_GUIDE.md)
