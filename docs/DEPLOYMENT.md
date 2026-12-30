# PharmaWeb Deployment & Production Guide

This guide covers deploying **PharmaWeb** on free-tier-friendly infrastructure: **Vercel** (frontend), **Render** (FastAPI backend), and **Supabase** (PostgreSQL + Storage).

---

## 1. Environment Variables

Copy `.env.example` to `.env` for local runs. Never commit `.env` or real secrets.

| Variable | Description | Production Requirement |
|---|---|---|
| `APP_ENV` | `development` or `production` | Set to `production` |
| `SECRET_KEY` | JWT signing secret (64+ random chars) | **Required — unique secret** |
| `DATABASE_URL` | PostgreSQL connection URL (`postgresql+psycopg://...`) | Supabase Postgres URL |
| `FRONTEND_URL` | Deployed Vercel URL (e.g. `https://pharmaweb.vercel.app`) | **Required** |
| `CORS_ORIGINS` | Comma-separated allowed origins | Include Vercel domain |
| `STORAGE_BACKEND` | `local` or `supabase` | Set `supabase` in prod |
| `SUPABASE_URL` | Supabase project URL | Required for cloud uploads |
| `SUPABASE_SERVICE_ROLE_KEY` | Server-only Supabase key | Never expose to frontend |
| `SUPABASE_BUCKET_PUBLIC` | Public bucket (pharmacist photos) | Create as **Public** bucket |
| `SUPABASE_BUCKET_PRIVATE` | Private bucket (drug licences) | Create as **Private** bucket |
| `PAYMENT_PROVIDER` | `manual_upi` or `razorpay` | Keep `manual_upi` until keys ready |
| `MANUAL_UPI_ID` | Your business UPI ID | Required for manual UPI billing |
| `VITE_API_BASE_URL` | Backend URL + `/api/v1` | Set in Vercel env vars |

## 2. Supabase Configuration (PostgreSQL + Storage)

1. Create a free Supabase project.
2. Copy the **Connection String (URI)** from *Project Settings → Database*.
   - Convert `postgres://` or `postgresql://` to `postgresql+psycopg://` (the backend also auto-normalizes this).
3. Create two Storage buckets:
   - `pharmacy-public` → **Public** (for pharmacist display photos).
   - `pharmacy-private-docs` → **Private** (for drug licence proof PDFs/images).
4. Run Alembic migrations from your local machine or Render pre-deploy:
   ```bash
   cd backend
   DATABASE_URL="postgresql+psycopg://..." alembic upgrade head
   ```

## 3. Render Backend Deployment (FastAPI)

1. Push the `PharmaWeb` repository to GitHub.
2. In Render, create a **New Web Service** connected to your GitHub repo.
3. Configure:
   - **Root Directory:** `backend`
   - **Runtime:** Python 3 (or Docker using `backend/Dockerfile`)
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path:** `/health`
4. Add all backend environment variables from the table above.
5. Verify `https://<your-render-app>.onrender.com/health` returns `{"status": "ok"}`.
6. Confirm OpenAPI docs load at `/docs`.

## 4. Vercel Frontend Deployment (React + Vite)

1. In Vercel, import the `PharmaWeb` GitHub repository.
2. Configure:
   - **Root Directory:** `frontend`
   - **Framework Preset:** Vite
   - **Build Command:** `npm run build`
   - **Output Directory:** `dist`
3. Add environment variable:
   - `VITE_API_BASE_URL=https://<your-render-app>.onrender.com/api/v1`
4. `frontend/vercel.json` is preconfigured with SPA rewrites so routes like `/dashboard`, `/admin`, and `/p/pharmacy-name` refresh cleanly.

## 5. Creating the First Production Super Admin

PharmaWeb intentionally ships **no default production admin password**. After migrating the production database, run a one-time shell command with strong credentials:

```bash
SEED_SUPER_ADMIN_EMAIL="admin@yourdomain.com" \
SEED_SUPER_ADMIN_PASSWORD="<strong-unique-password>" \
ALLOW_DEMO_SEED=false \
python -c "
import os, sys; sys.path.insert(0, 'backend')
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import Role, RoleName, User
from app.services.bootstrap import ensure_system_defaults
db = SessionLocal(); ensure_system_defaults(db)
r = db.query(Role).filter_by(name=RoleName.SUPER_ADMIN.value).first()
db.add(User(role_id=r.id, role_name=r.name, full_name='Platform Admin', email=os.environ['SEED_SUPER_ADMIN_EMAIL'].lower(), password_hash=hash_password(os.environ['SEED_SUPER_ADMIN_PASSWORD'])))
db.commit(); print('Super admin created securely.')
"
```

## 6. Backup & Recovery

- **PostgreSQL:** Enable Supabase daily backups or schedule `pg_dump "$DATABASE_URL" > pharmaweb_$(date +%F).sql`.
- **Storage:** Regularly mirror the `pharmacy-private-docs` and `pharmacy-public` buckets.
- **Recovery Drill:** Restore the SQL dump into a fresh staging database, verify row counts across `companies`, `sales`, `medicine_batches`, and `drug_licences`, then switch `DATABASE_URL`.

## 7. Production Security Checklist

- [ ] `APP_ENV=production` and `DEBUG=false`
- [ ] Unique 64-character `SECRET_KEY`
- [ ] `ALLOW_DEMO_SEED=false`
- [ ] PostgreSQL via SSL (`sslmode=require` on Supabase)
- [ ] `pharmacy-private-docs` bucket is **Private**
- [ ] HTTPS enforced on both Vercel and Render
- [ ] CORS restricted strictly to your production frontend domain
- [ ] GST invoice formats reviewed by a qualified Indian GST professional
- [ ] Regulatory disclosure checklist reviewed against applicable signed orders
