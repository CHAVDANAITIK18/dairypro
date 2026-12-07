# 05 – Dependencies, External Credentials, Roadmap & Technical Risks

## 1. Required Dependencies

### 1.1 Backend (Python 3.14 + FastAPI)
| Package | Purpose |
|---|---|
| `fastapi`, `uvicorn[standard]` | REST API framework & ASGI server |
| `sqlalchemy>=2.0`, `alembic`, `psycopg[binary]` | ORM, schema migrations, PostgreSQL 17 driver |
| `pydantic>=2.10`, `pydantic-settings`, `email-validator` | Request/response validation & `.env` settings |
| `pyjwt`, `pwdlib[argon2]` (or `argon2-cffi`) | JWT access/refresh tokens & Argon2id password hashing |
| `python-multipart` | Image file uploads (`animal_images`) |
| `qrcode[pil]`, `pillow` | Animal Digital ID Card QR generation & image validation |
| `httpx` | External HTTP adapter calls (Google Maps, FCM, SMS) + API testing |
| `apscheduler` | Daily reminder job scheduling |
| `pytest`, `pytest-cov`, `ruff` | Unit/integration test runner, coverage, linting |

### 1.2 Database & Infrastructure
- **PostgreSQL 17** (already installed locally at `C:\Program Files\PostgreSQL\17`) or **Docker (`postgres:17-alpine`)** via `docker-compose.yml`.

### 1.3 Frontend Dependencies
- **If Option 1 (Flutter — requires SDK install first):**
  `flutter_localizations`, `intl`, `go_router`, `flutter_riverpod`, `dio`, `flutter_secure_storage`, `qr_flutter`, `mobile_scanner`, `fl_chart`, `printing`, `pdf`, `google_maps_flutter`, `firebase_messaging`, `image_picker`.
- **If Option 2 (Mobile-First React/TS PWA — runnable immediately):**
  `react`, `react-router-dom`, `i18next`, `react-i18next`, `recharts`, `qrcode.react`, `html5-qrcode`, `lucide-react`, `tailwindcss`, `vitest`, `@testing-library/react`, `playwright`.

---

## 2. External API Credentials & `.env` Configuration Blueprint

No secrets will ever be committed to Git. `.env.example` will document all variables:

| Credential / Variable | Purpose | Required for MVP? | Behavior When Missing |
|---|---|---|---|
| `DATABASE_URL` | PostgreSQL 17 connection string | **Yes** | App fails fast on startup |
| `JWT_SECRET_KEY` | Signing access & refresh tokens | **Yes** (dev key in `.env` local only) | App fails fast in production |
| `GOOGLE_MAPS_API_KEY` | Nearby veterinary clinics & geocoding (Module J) | Optional | Endpoint returns explicit `not_configured` status; zero fake vets returned |
| `FIREBASE_CREDENTIALS_JSON` / `FCM_PROJECT_ID` | Push notifications (Module K) | Optional | In-app notifications work; push delivery skipped & logged |
| `SMS_PROVIDER` / `SMS_API_KEY` | Mobile OTP SMS delivery (Module A) | Optional in dev | Dev mode logs OTP safely in local test/dev output; prod blocks unconfigured SMS |
| `SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD` | Email OTP / password reset | Optional in dev | Same safe dev-adapter fallback |
| `STORAGE_BACKEND` (`local` \| `s3`) + S3 keys | Animal photos | `local` works immediately | Local validated `uploads/` directory |
| `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET` | Subscription payments (Module L) | Future | Checkout endpoint returns `501` placeholder |

---

## 3. 12-Phase Development Roadmap (With Mandatory Verification Gates)

After **each** phase: review implemented functionality, run automated tests, fix errors, update documentation, and report completed vs. pending work before moving forward.

| Phase | Scope & Deliverables | Verification & Test Gate |
|---|---|---|
| **Phase 1** *(Current)* | Requirement analysis, architecture, DB schema, ER diagram, folder structure, API spec, dependencies, roadmap, risk register (`docs/`) | Planning review & user approval of frontend option + architecture |
| **Phase 2** | UI/UX design tokens (Green & White, Gujarati/Hindi/English typography), repo scaffolding, `.env.example`, `docker-compose.yml`, frontend & backend skeleton, l10n setup (`gu` default) | App boots cleanly; language switcher renders `gu`, `hi`, `en`; health endpoint `200 OK` |
| **Phase 3** | PostgreSQL 17 setup, all 17+ SQLAlchemy models, initial Alembic migration, seed reference plans/breeds | `alembic upgrade head` & downgrade/upgrade clean; schema constraint tests pass |
| **Phase 4** | **Module A & B:** Registration, mobile/email login, OTP reset, user & multi-farm CRUD, animal CRUD, photo upload, search/filters, archive protection | Unit + integration tests: auth flows, RBAC, cross-farm isolation (`403`/`404`), archive protection |
| **Phase 5** | **Module D & E:** Morning/evening milk production, reports/charts, customer CRUD, milk sales (`qty × rate`), payments & status reconciliation | Tests: milk edit audit, sales math accuracy, payment status transitions (`pending -> partial -> paid`), customer balances |
| **Phase 6** | **Module F & G:** Breeding/AI logs, pregnancies (estimated vs vet-confirmed calving dates), calving outcome, vaccinations & health records with linked expenses | Tests: gestation date math, vet-confirmation state, linked expense uniqueness (no duplicate expenses) |
| **Phase 7** | **Module H & I:** Feed & other expense CRUD, daily/weekly/monthly/animal reports, Income & Profit Dashboard (accrual revenue vs cash collected vs net profit) | Tests: zero double-counting of sales + payments, medical expense linkage accuracy, P&L aggregation queries |
| **Phase 8** | **Module C:** Digital Animal Identity Card, opaque `qr_token` generation, QR scanner flow, public safe card vs private owner card, printable card (`gu`/`hi`/`en`) | Security tests: unauthenticated QR scan redacts PII/financials; token rotation invalidates old QR |
| **Phase 9** | **Module J & K:** Google Maps vet service adapter (with honest unconfigured state), reminder sweep engine (vaccinations, calving, follow-ups), in-app notifications & FCM adapter | Tests: reminder deduplication (`notification_key`), read state updates, Maps unconfigured response |
| **Phase 10** | **Module L:** Freemium plan enforcement (`max_animals`, `max_farms`, premium report gate), payment checkout stub, localized advertisement delivery & impression/click tracking | Tests: free plan animal/farm cap enforcement, premium gate `403`, ad localization & tracking |
| **Phase 11** | Full regression suite (unit, integration, DB, security, UI/widget or Playwright E2E), performance query audit, bug fixes | All test suites executed and 100% passing with zero skipped core assertions |
| **Phase 12** | Production deployment configs, final `README.md`, API docs (OpenAPI export), setup & testing documentation, final verification run | Clean fresh-clone setup & full test verification |

---

## 4. Technical Risks & Mitigations

| # | Risk | Impact | Mitigation |
|---|---|---|---|
| 1 | **Flutter SDK / Java / Android SDK absent in environment** | Cannot compile or run Flutter UI/widget tests locally right now | Explicitly surfaced in Phase 1; either install Flutter SDK before Phase 2 or approve Mobile-First React/TS PWA so full UI + E2E tests run locally |
| 2 | **Python 3.14 binary wheel availability** | Newly released Python 3.14 may lack precompiled wheels for older C-extension packages (e.g., `weasyprint`, older `asyncpg`/`pydantic` pins) | Verify `pip install` inside a clean `.venv` in Phase 2; use pure-Python or 3.14-wheel-ready packages (`psycopg[binary]`, `pyjwt`, `qrcode[pil]`) and HTML/CSS print-to-PDF fallback if needed |
| 3 | **Financial double-counting (`milk_sales` + `payments`, or `health_records` + `other_expenses`)** | Inflated revenue or duplicated expenses destroy farmer trust | Enforce single-source-of-truth ledger: revenue = `SUM(milk_sales.total_amount)`, cash collected = `SUM(payments.amount)`, and medical/vaccine costs auto-sync 1:1 via `(source_type, source_id)` unique index on `other_expenses` |
| 4 | **Cross-farm data leaks / IDOR via Animal ID or QR Code** | Farmer A could view/modify Farmer B's animals or PII | Enforce `farm_id` ownership dependency on every endpoint; use UUIDs + opaque `qr_token`; redact farmer contact & financial data on unauthenticated QR scans |
| 5 | **Gujarati & Hindi font rendering / PDF export corruption** | Broken glyphs ("tofu" boxes) on printable Digital Animal ID Cards | Bundle `Noto Sans Gujarati` and `Noto Sans Devanagari` fonts directly in frontend/print templates |
| 6 | **Missing Google Maps / FCM / SMS / Payment credentials** | Features break or tempt placeholder fake data | Clean adapter interfaces: real API calls when keys are set; explicit `not_configured` UI state for Vet Maps & Payments (never fake doctors/phones) |
| 7 | **Rural connectivity & simple farmer UX** | Complex forms or tiny controls cause abandonment | Large touch targets, Gujarati-first clear icons, optimistic validation, and clear error/retry states |
