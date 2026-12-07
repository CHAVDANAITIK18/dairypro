# DairyPro – Complete Dairy Management System

**Tagline:** *Smart Dairy. Better Farming.*

DairyPro is a production-oriented, multilingual (**ગુજરાતી** default, **हिन्दी**, **English**) digital dairy management platform designed for Indian dairy farmers, cattle owners, and dairy businesses.

---

## Core Modules (All 12 Implemented)

- **A. Authentication & Multi-Farm:** Mobile (`+91`) / Email registration & login, Argon2id password hashing, JWT access + rotating refresh tokens, OTP password reset, user profile, and multi-farm switching.
- **B. Animal Management:** Individual cow/buffalo/goat/sheep profiles, auto `DP-0001` codes, ear tags, search/filters, validated photo uploads, and archive history protection.
- **C. Digital Animal Identity Card & QR:** Inline SVG QR codes, privacy-safe public scan (redacts owner contact/financials) vs. owner full history, printable HTML ID card (`gu`/`hi`/`en`), and QR token rotation.
- **D. Milk Production:** Morning/evening milk recording, duplicate-session guard, audit-safe editing (`edited_reason`), and daily/monthly/yearly/animal-wise/comparison reports.
- **E. Customers, Milk Sales & Payments:** Customer ledger, server-computed `Total = Quantity × Rate`, FIFO & bill-linked payments, and `pending -> partial -> paid` reconciliation.
- **F. Breeding & Pregnancy:** AI/natural breeding logs, species gestation auto-calculation (`cow` +283d, `buffalo` +310d, `goat`/`sheep` +150d), clear separation of **Estimated** vs. **Veterinarian-Confirmed** calving dates, and calving + auto-calf creation.
- **G. Animal Health & Vaccination:** Vaccination due tracking, disease/symptom/vet/treatment logs, and 1:1 synced `other_expenses` entries (never double-counted).
- **H. Feed & Other Expenses:** Categorized feed/fodder & operational expenses with daily, weekly, monthly, category-wise, and animal-wise summaries.
- **I. Income & Profit Dashboard:** Anti-double-counting KPIs (`Billed Sales` vs. `Cash Collected` vs. `Net Profit = Income − Expenses`), monthly P&L series, and animal cost-per-litre analytics.
- **J. Nearby Veterinary Services:** Google Maps Places API adapter returning real clinics or an explicit `not_configured` status when `GOOGLE_MAPS_API_KEY` is absent (zero fabricated vets/phones).
- **K. Notifications & Reminders:** Deduplicated (`notification_key`) reminders for vaccinations, calving, and medical follow-ups, plus FCM push adapter.
- **L. Subscriptions & Advertisements:** Free vs. Premium quota enforcement, Premium CSV export (`/api/v1/analytics/export`), payment gateway adapter stub, and localized sponsor placements.

---

## Tech Stack

- **Backend:** Python 3.14, FastAPI, SQLAlchemy 2.0, Alembic, Psycopg 3, Pydantic v2, Argon2id (`pwdlib`), PyJWT, `qrcode[pil]`
- **Database:** PostgreSQL 17
- **Frontend:** Mobile-First PWA (React 19, TypeScript, Vite, Tailwind CSS v4, `i18next`)
- **Documentation:** [docs/README.md](./docs/README.md), [ER Diagram & Schema](./docs/03_database_schema_and_er_diagram.md), [OpenAPI Spec](./docs/openapi.json), [Testing Guide](./docs/06_testing_guide.md)

---

## Quick Setup (Local Development)

### 1. Environment Variables
```bash
cp .env.example .env
```
*(Never commit `.env` or real API keys. Update `JWT_SECRET_KEY` and any optional keys like `GOOGLE_MAPS_API_KEY`.)*

### 2. Start PostgreSQL 17 (Docker) & Run Migrations
```powershell
docker compose up -d db
docker exec dairypro-postgres psql -U dairypro -d dairypro -c "CREATE DATABASE dairypro_test OWNER dairypro;"
cd backend
..\backend\.venv\Scripts\alembic.exe upgrade head
```

### 3. Run Backend API
```powershell
.\backend\.venv\Scripts\uvicorn.exe app.main:app --app-dir backend --reload --port 8000
```
API docs available at `http://localhost:8000/docs`.

### 4. Run Frontend PWA
```powershell
npm --prefix frontend install
npm --prefix frontend run dev
```
App available at `http://localhost:5173`.

### 5. Full-Stack Docker Compose
```powershell
docker compose up --build
```

---

## Verification & Testing

```powershell
# Backend lint & live PostgreSQL test suite
.\backend\.venv\Scripts\ruff.exe check backend
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -v --cov=backend/app --cov-report=term-missing

# Frontend tests & production build
npm --prefix frontend test
npm --prefix frontend run build
```

---

## Phase Completion Status (12 / 12 Complete)

- **Phase 1–10:** Architecture, UI/UX & Localization (`gu`/`hi`/`en`), PostgreSQL 17 Schema & Migrations, and all Modules A–L (26 screens) — **Complete**
- **Phase 11:** Full Regression, Security, Anti-Double-Counting, QR Privacy & 26-Screen Audit — **Complete**
- **Phase 12:** Dockerfiles, Nginx Proxy, OpenAPI Export & Final Documentation — **Complete**
