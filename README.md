# IPOGrey — India's IPO Market Intelligence & Data API Infrastructure

A full-stack Django + DRF + Tailwind application providing IPO data, grey market
intelligence, subscription analytics, listing performance and developer APIs
for India's Mainboard and SME IPO markets.

## Tech Stack

| Layer | Technology |
|-------|------------|
| Backend | Django 5.1 |
| API | Django REST Framework 3.15 |
| Auth | Session + JWT + API Keys |
| Database | SQLite (sandbox) — Postgres-ready |
| Cache | LocMem (sandbox) — Redis-ready |
| Frontend | Server-rendered Django templates + Tailwind CSS (CDN) |
| Charts | Static tables with progress bars |
| Docs | Hand-rolled API reference + DRF Browsable API |
| Payments | Razorpay stub (not wired to gateway) |

## Apps

17 Django apps covering all 25 spec sections:

| App | Spec section |
|-----|--------------|
| accounts | §12, §19, §20 (users, roles, auth) |
| organizations | §12.3, §18 (B2B orgs) |
| companies | §2.3 (issuer database) |
| ipos | §2.1, §2.2, §7, §8 (IPO master + historical + SME) |
| grey_market | §1 (GMP, Kostak, Subject to Sauda) |
| subscriptions | §3 (IPO subscription) |
| allotments | §4 (allotment, registrar) |
| listings | §5 (listing performance) |
| ipo_calendar | §6 (calendar) |
| analytics | §9 (market analytics + indicators) |
| data_mgmt | §10 (sources, collection, validation) |
| api_platform | §11, §14 (API keys, webhooks, widgets) |
| watchlists | §13 (watchlist + notifications) |
| billing | §17 (plans, invoices, subscriptions) |
| crm | §18 (leads, deals, support tickets) |
| reports | §16 (CSV/Excel/PDF/JSON exports, market summaries) |
| core | §20 (audit log, context, middleware, signals, validation, dispatch) |

## Quick Start

```bash
cd /home/z/my-project/ipogrey

# Install dependencies
pip install -r requirements.txt

# Apply migrations
python manage.py migrate

# Seed realistic Indian IPO data
python scripts/seed_data.py

# Run dev server
python manage.py runserver
```

Visit http://localhost:8000/

## Login Credentials

| Role | Email | Password |
|------|-------|----------|
| Super Admin | admin@ipogrey.in | ipogrey123 |
| Investor | investor@demo.in | demo123 |
| Developer | developer@demo.in | demo123 |
| Sales Manager | sales@ipogrey.in | sales123 |
| Enterprise Admin | admin@zerodha.com | demo123 |

## REST API Endpoints

All under `/api/v1/`:

### IPOs (spec §11.1)
- `GET /api/v1/ipos/` — All IPO records
- `GET /api/v1/ipos/upcoming/` — Upcoming IPOs
- `GET /api/v1/ipos/open/` — Open IPOs
- `GET /api/v1/ipos/closed/` — Closed IPOs
- `GET /api/v1/ipos/listed/` — Listed IPOs
- `GET /api/v1/ipos/{id}/` — IPO details
- `GET /api/v1/sme/` — SME IPO database
- `GET /api/v1/calendar/` — IPO calendar

### Grey Market (spec §11.2)
- `GET /api/v1/gmp/` — Latest GMP
- `GET /api/v1/gmp/history/` — Historical GMP
- `GET /api/v1/kostak/` — Latest Kostak
- `GET /api/v1/kostak/history/` — Historical Kostak
- `GET /api/v1/subject-sauda/` — Subject to Sauda
- `GET /api/v1/subject-sauda/history/` — Historical Subject to Sauda

### Subscription & Listing (spec §11.3)
- `GET /api/v1/subscription/` — Subscription details
- `GET /api/v1/subscription/history/` — Historical subscription
- `GET /api/v1/allotments/` — Allotment information
- `GET /api/v1/listings/` — Listing information
- `GET /api/v1/listings/performance/` — Listing performance
- `GET /api/v1/companies/` — Company database
- `GET /api/v1/analytics/` — IPO analytics

### Account
- `GET /api/v1/account/keys/` — List your API keys
- `POST /api/v1/account/keys/` — Create new API key
- `DELETE /api/v1/account/keys/{id}/revoke/` — Revoke an API key
- `POST /api/v1/account/keys/{id}/regenerate/` — Regenerate an API key (returns new raw key)

### Search & Schema (new)
- `GET /api/v1/search/?q=...` — Global search across IPOs, companies
- `GET /api/schema/` — OpenAPI 3.0 schema (YAML/JSON)
- `GET /api/swagger/` — Interactive Swagger UI
- `GET /api/redoc/` — ReDoc alternative docs UI

## Production Features (v2 enhancements)

### Reports & Data Export (§16)
8 report types with CSV / Excel / JSON / PDF exports:
- IPO Database, GMP History, Kostak History, Subject to Sauda
- Subscription Reports, Listing Performance, SME IPOs, Company Database
- Monthly & yearly market summary reports
- API usage report for developers

URL: `/reports/`

### IPO Comparison Tool (§7.3)
Side-by-side comparison of up to 4 IPOs on 26+ attributes:
- Price, issue size, lot, dates, GMP, subscription, listing performance
URL: `/ipos/compare/`

### Google Calendar Export (§6)
- Bulk .ics export for all upcoming IPO events: `/calendar/export.ics`
- Per-IPO .ics: `/calendar/<slug>/export.ics`
- Google Calendar redirect: `/calendar/<slug>/google-calendar/?type=open`

### Global Search
- Web UI: `/search/?q=...`
- API: `GET /api/v1/search/?q=...`

### Charts (Chart.js)
IPO detail pages now show:
- GMP history line chart (area chart with color-coded points)
- Subscription progression grouped bar chart (Overall/Retail/QIB/NII)

### Bulk Data Import (§19 Data Ops)
- CSV upload for GMP records & IPO master data
- Role-protected (data ops / admin only)
- Row-by-row error reporting
URL: `/data/bulk-import/`

### Webhook Delivery (§13)
- Auto-fires on GMP changes (`gmp.change`), IPO opens (`ipo.open`), listings (`listing.update`)
- HMAC-SHA256 signed payloads (`X-IPOGrey-Signature` header)
- Records delivery status & response body in `WebhookDelivery`

### Notification Dispatch (§13)
- Channels: in-app, email, SMS (stub), WhatsApp (stub), push (stub), webhook
- Per-user preferences
- Threshold-based alerts (GMP moves > X%)

### Data Validation (§10.2)
Auto-runs on IPO & GMP save:
- Price band sanity (high >= low > 0)
- Date chronology (open < close < allotment < refund < demat < listing)
- Issue size components (fresh + OFS = total)
- Reservation percentages sum to 100
- Duplicate GMP detection (same source, 5-min window)
- Conflicting GMP detection (different sources, > 20% variance)
- Failed validations auto-queued for human review

### Custom Error Pages
- 404 / 403 / 500 with branded styling and helpful CTAs

### Test Suite
- 31 smoke tests covering all major URLs & API endpoints
- Run: `python manage.py test`

### Production Settings (`config/settings_prod.py`)
- DEBUG=False, ALLOWED_HOSTS from env
- PostgreSQL + Redis cache
- HSTS, SSL redirect, secure cookies
- SMTP email backend
- Sentry integration (optional)
- Restricted CORS

## Authentication

Two methods supported:

1. **API Key** — pass `X-API-Key: ig_live_xxx` header
2. **JWT** — for browser-based authenticated sessions

Anonymous requests: 60/hour.
Authenticated: depends on plan (Free: 10/day, Developer: 1K/day, etc.)

## Sample Seed Data

- 16 Indian issuer companies (Tata Technologies, IdeaForge, Mankind Pharma, RR Kabel, etc.)
- 18 IPOs (Mainboard + SME) across all statuses
- 7-day GMP history per IPO
- 5-snapshot subscription history per open IPO
- Listing records with day-1 performance + post-listing returns
- 5 billing plans (Free, Developer, Startup, Business, Enterprise)
- Sample API keys, watchlists, notifications, CRM leads, support tickets

## Disclaimer

GMP, Kostak and Subject to Sauda values are unofficial, indicative grey market
quotations — NOT exchange-published prices or guaranteed listing-price indicators.
All research indicators are for educational purposes only.
