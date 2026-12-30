# PharmaWeb API Reference Guide

Base URL (local): `http://localhost:8000/api/v1`  
Interactive Swagger UI: `http://localhost:8000/docs`  
Health Check: `GET /health`

## Authentication & Multi-Tenancy

All protected routes require `Authorization: Bearer <access_token>`.

Every tenant-scoped query derives `company_id` and `branch_id` strictly from the authenticated user's verified database record — never from client-supplied IDs. Cross-tenant access attempts return `404` or `403`.

### Auth Endpoints
- `POST /auth/register` — Register a new pharmacy tenant (`monthly_subscription` or `one_time_website`).
- `POST /auth/login` — Authenticate and receive JWT access + refresh tokens.
- `POST /auth/refresh` — Rotate access token using refresh token.
- `GET /auth/me` — Fetch current user, company, branch, and subscription summary.
- `POST /auth/change-password` — Update account password.

### Pharmacy & Compliance
- `GET /pharmacy/overview` — Dashboard KPIs, 7-day sales trend, recent invoices/purchases, website & compliance status.
- `GET / PUT /pharmacy/profile` — Branch profile & invoice prefix settings.
- `GET / POST /pharmacy/licences`, `PUT / DELETE /pharmacy/licences/{id}`
- `POST / GET /pharmacy/licences/{id}/document` — Private encrypted-path document upload & authenticated download.
- `GET / POST /pharmacy/pharmacists`, `PUT / DELETE /pharmacy/pharmacists/{id}`, `POST /pharmacy/pharmacists/{id}/photo`
- `GET /pharmacy/compliance` — Evaluates configurable disclosure checklist.
- `GET / POST /pharmacy/staff`, `PUT /pharmacy/staff/{id}` — Enforces plan `staff_limit`.
- `GET /pharmacy/audit-logs`

### Inventory & Batches
- `GET / POST /inventory/medicines`, `PUT / DELETE /inventory/medicines/{id}`
- `GET / POST /inventory/batches`, `POST /inventory/batches/{id}/adjust`
- `GET /inventory/transactions` — Immutable batch ledger.
- `GET /inventory/alerts` — Expired, near-expiry (90d), and low-stock batches.
- `GET /inventory/export` — CSV inventory export.
- `POST /inventory/import` — Bulk CSV / XLSX import.

### GST Billing & POS
- `GET /billing/pos/search?q=` — Medicines with non-expired batches sorted FEFO.
- `POST /billing/sales` — Atomic GST sale creation with FEFO allocation & `idempotency_key` duplicate prevention.
- `GET /billing/sales`, `GET /billing/sales/{id}`, `GET /billing/sales/{id}/pdf`
- `POST /billing/sales/{id}/cancel` — Restores unreturned batch quantities & audits.
- `POST /billing/sales/{id}/returns` — Partial or full return restoring stock atomically.

### Operations & Reports
- `GET / POST /suppliers`, `PUT / DELETE /suppliers/{id}`
- `GET / POST /customers`, `PUT / DELETE /customers/{id}`
- `GET / POST /purchases` — Creates/replenishes batches & writes stock ledger entries.
- `GET /reports/summary?days=30` — Sales, GST collected, purchases, payment breakdown, stock valuation.

### Website Generator & Public Pages
- `GET / PUT /website` — Configure theme, slug, SEO, visibility & disclaimers.
- `POST /website/publish-stock` — Logs stock publication & refreshes public timestamp.
- `GET /website/qr.png` — Downloads PNG QR code.
- `GET /website/export-zip` — Exports complete static website package ZIP (₹3,000 product).
- `GET /public/p/{slug}` — Unauthenticated safe public view (NO private customer/cost/licence-doc data).
- `GET /public/pricing` — Public product pricing and payment instructions.

### Subscriptions & Support
- `GET /subscriptions/current` — Plan status, pricing, UPI instructions & payment history.
- `POST /subscriptions/payment-intent` — Provider abstraction (`manual_upi` active, `razorpay` ready for keys).
- `POST /subscriptions/payments` — Submit manual UPI UTR reference.
- `GET / POST /subscriptions/tickets`

### Super-Admin Portal (`super_admin` role only)
- `GET /admin/overview` — Tenant counts, MRR, pending queues.
- `GET /admin/tenants`, `PATCH /admin/tenants/{id}/status`
- `PATCH /admin/subscriptions/{id}`
- `GET /admin/licences`, `GET /admin/licences/{id}/document`, `PATCH /admin/licences/{id}`
- `GET /admin/payments`, `PATCH /admin/payments/{id}` — Verifying activates/extends subscriptions.
- `GET /admin/tickets`, `PATCH /admin/tickets/{id}`
- `GET /admin/settings`, `PUT /admin/settings/{key}`
- `GET /admin/audit-logs`
