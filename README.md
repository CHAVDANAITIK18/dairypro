# DairyPro – Complete Dairy Management System

**Tagline:** *Smart Dairy. Better Farming.*

DairyPro is a multilingual (`ગુજરાતી` default, `हिन्दी`, `English`) digital dairy management platform built for Indian dairy farmers, cattle owners, and dairy businesses.

---

## Architecture & Stack

- **Backend:** Python 3.14 + FastAPI + SQLAlchemy 2.0 + Alembic + Psycopg 3
- **Database:** PostgreSQL 17
- **Frontend:** Mobile-First PWA (React + TypeScript + Vite + Tailwind CSS + `i18next`)
- **Documentation:** See [docs/README.md](./docs/README.md)

---

## Quick Setup (Development)

### 1. Environment Variables
```bash
cp .env.example .env
```

### 2. Backend Setup
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend Setup & Verification
```bash
cd frontend
npm install
npm test
npm run build
npm run dev
```

### 4. Backend Tests & Lint
```bash
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -v
.\backend\.venv\Scripts\ruff.exe check backend
```

---

## Development Status

- **Phase 1:** Requirement Analysis, System Architecture, ER Diagram, API Spec, Roadmap & Risk Register — **Complete** ([docs/](./docs/))
- **Phase 2:** UI/UX Design Tokens, Multilingual Setup (`gu`/`hi`/`en`), and Project Scaffolding — **Complete**
- **Phase 3:** Database Design, 19 SQLAlchemy ORM Models & Alembic Initial Migration (`0001_initial_schema`) — **Complete & Live PostgreSQL 17 Verified (`upgrade` + `downgrade` round-trip)**
- **Phase 4:** Authentication (Mobile/Email, OTP Reset), Multi-Farm Management & Animal Management (CRUD, Search/Filter, Archive Protection, Photo Upload) — **Complete & Live PostgreSQL 17 Verified (`13/13` backend tests + `4/4` frontend tests)**
- **Phase 5:** Milk Production (Morning/Evening, Reports & Charts), Customers, Milk Sales (`qty × rate`) & Payments Reconciliation — **Complete & Live PostgreSQL 17 Verified (`15/15` backend tests + `5/5` frontend tests)**
- **Phase 6:** Health, Vaccination, Pregnancy (Estimated vs. Vet-Confirmed) & Breeding + Calving Management — **Complete & Live PostgreSQL 17 Verified (`17/17` backend tests + `6/6` frontend tests)**
- **Phase 7:** Feed & Other Expenses, Expense Summaries & Income/Profit Dashboard (Zero Double-Counting) — **Complete & Live PostgreSQL 17 Verified (`19/19` backend tests + `7/7` frontend tests)**
- **Phase 8:** Digital Animal Identity Card, QR Generation/Rotation, Public Privacy-Safe Scan & Printable Card — **Complete & Live PostgreSQL 17 Verified (`21/21` backend tests + `8/8` frontend tests)**
- **Phase 9:** Nearby Veterinary Services (Google Maps Adapter + Honest Placeholder) & Deduplicated Notifications/Reminders — **Complete & Live PostgreSQL 17 Verified (`23/23` backend tests + `9/9` frontend tests)**
- **Phase 10:** Freemium Subscription Gating, Premium CSV Export, Payment Gateway Placeholder & Localized Advertisements — **Complete & Live PostgreSQL 17 Verified (`24/24` backend tests + `10/10` frontend tests)**
- **Phase 11 (Next):** Full Regression Testing, Debugging & Optimization
