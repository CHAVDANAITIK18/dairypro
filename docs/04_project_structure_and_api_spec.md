# 04 – Project Folder Structure & API Endpoint Specification

## 1. Repository Folder Structure

```text
dairypro/
├── .env.example                    # Template environment variables (zero secrets)
├── .gitignore
├── docker-compose.yml              # Local PostgreSQL 17 + Backend API (+ optional Adminer)
├── README.md                       # Root project overview & quickstart
│
├── docs/                           # Architecture, DB, API, QA & setup documentation
│   ├── README.md
│   ├── 01_requirements_and_tech_stack.md
│   ├── 02_system_architecture.md
│   ├── 03_database_schema_and_er_diagram.md
│   ├── 04_project_structure_and_api_spec.md
│   ├── 05_dependencies_credentials_roadmap_risks.md
│   └── testing_guide.md            # Added during Phase 11
│
├── backend/                        # Python 3.14 + FastAPI REST API
│   ├── pyproject.toml              # Dependencies, ruff, pytest config
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/               # Incremental SQL migrations
│   ├── app/
│   │   ├── main.py                 # FastAPI app factory, CORS, exception handlers
│   │   ├── core/
│   │   │   ├── config.py           # Pydantic BaseSettings from .env
│   │   │   ├── database.py         # SQLAlchemy engine & session dependency
│   │   │   ├── security.py         # Argon2id hashing, JWT encode/decode, QR tokens
│   │   │   ├── deps.py             # get_current_user, get_active_farm, require_plan
│   │   │   ├── exceptions.py       # Standardized localized error responses
│   │   │   └── i18n.py             # gu / hi / en API message catalog
│   │   ├── models/                 # SQLAlchemy 2.0 ORM models (17+ tables)
│   │   ├── schemas/                # Pydantic v2 request/response DTOs
│   │   ├── services/               # Business logic (profit math, calving calc, QR, alerts)
│   │   ├── adapters/               # External integrations (Maps, FCM, SMS OTP, Storage, Billing)
│   │   └── api/
│   │       └── v1/
│   │           ├── router.py
│   │           ├── auth.py         # Module A
│   │           ├── farms.py        # Module A (Multi-farm)
│   │           ├── animals.py      # Module B
│   │           ├── id_card.py      # Module C (QR & printable ID card)
│   │           ├── milk.py         # Module D
│   │           ├── sales.py        # Module E (Customers, Sales, Payments)
│   │           ├── breeding.py     # Module F (Breeding & Pregnancies)
│   │           ├── health.py       # Module G (Vaccinations & Health Records)
│   │           ├── expenses.py     # Module H (Feed & Other Expenses)
│   │           ├── analytics.py    # Module I (Income, Profit & Reports)
│   │           ├── veterinary.py   # Module J (Nearby Vet Services)
│   │           ├── notifications.py# Module K
│   │           └── billing.py      # Module L (Subscriptions & Ads)
│   └── tests/
│       ├── conftest.py             # Real PostgreSQL test fixtures & farm isolation helpers
│       ├── unit/                   # Profit, calving dates, payment status, validators
│       └── integration/            # Full API + DB + RBAC + cross-farm isolation tests
│
└── frontend/                       # Client App (Flutter OR Mobile-First React/TS PWA per approval)
    ├── (If Flutter) lib/
    │   ├── core/                   # Theme (Green/White), API client, auth storage, router
    │   ├── l10n/                   # app_gu.arb (default), app_hi.arb, app_en.arb
    │   ├── features/               # 26 screens grouped by module
    │   └── test/                   # Unit & widget tests
    └── (If PWA) src/
        ├── theme/                  # Green/White design tokens + Gujarati/Devanagari fonts
        ├── locales/                # gu.json (default), hi.json, en.json
        ├── api/                    # Typed REST client
        ├── features/               # 26 responsive mobile-first screens
        └── tests/                  # Vitest + Playwright tests
```

---

## 2. REST API Endpoint Specification (`/api/v1`)

**Standard Auth Headers:**
- `Authorization: Bearer <access_token>`
- `X-Farm-Id: <farm_uuid>` (for farm-scoped endpoints; defaults to user's `is_default=true` farm if omitted)
- `Accept-Language: gu | hi | en` (defaults to user profile language or `gu`)

### System & Health
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/health` | Public | Liveness & PostgreSQL connectivity probe |

### Module A: Authentication, User Profile & Multi-Farm
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/api/v1/auth/register` | Public | Register with mobile/email, password, name, default language (`gu`) |
| `POST` | `/api/v1/auth/login` | Public | Login with mobile or email + password; returns access + refresh tokens |
| `POST` | `/api/v1/auth/otp/request` | Public | Request OTP for mobile verification, login, or password reset |
| `POST` | `/api/v1/auth/otp/verify` | Public | Verify OTP code |
| `POST` | `/api/v1/auth/forgot-password` | Public | Reset password using verified OTP token |
| `POST` | `/api/v1/auth/refresh` | Public | Rotate refresh token and issue new access token |
| `POST` | `/api/v1/auth/logout` | User | Revoke active session / refresh token |
| `GET` | `/api/v1/users/me` | User | Get current user profile & language preference |
| `PATCH` | `/api/v1/users/me` | User | Update name, email, mobile, `preferred_language` (`gu`/`hi`/`en`), photo |
| `GET` | `/api/v1/farms` | User | List all farms owned by authenticated user |
| `POST` | `/api/v1/farms` | User | Create a new farm (checks subscription `max_farms` limit) |
| `PATCH` | `/api/v1/farms/{farm_id}` | Owner | Update farm details or set default farm |
| `DELETE` | `/api/v1/farms/{farm_id}` | Owner | Archive farm (if not last active farm) |

### Module B: Animal Management
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/animals` | Farm Owner | List/search/filter animals (`type`, `breed`, `status`, `q`, pagination) |
| `POST` | `/api/v1/animals` | Farm Owner | Add animal (auto-generates `animal_code` & `qr_token`; enforces plan `max_animals`) |
| `GET` | `/api/v1/animals/{animal_id}` | Farm Owner | Full animal profile + summary stats |
| `PATCH` | `/api/v1/animals/{animal_id}` | Farm Owner | Update animal metadata or status (`active`, `sold`, `deceased`) |
| `DELETE` | `/api/v1/animals/{animal_id}` | Farm Owner | Archive animal (`is_archived=true`); blocks hard delete if history exists |
| `POST` | `/api/v1/animals/{animal_id}/images` | Farm Owner | Upload validated animal photo (`jpg/png/webp`, max 5 MB) |
| `DELETE` | `/api/v1/animals/{animal_id}/images/{image_id}` | Farm Owner | Remove animal photo |

### Module C: Digital Animal Identity Card & QR
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/id-card/{qr_token}` | Optional Auth | **Unauthenticated:** safe public ID card (no phone/address/financials). **Authorized Owner:** full profile + complete history (milk, vax, health, breeding, pregnancy, expenses) |
| `GET` | `/api/v1/animals/{animal_id}/id-card` | Farm Owner | Get structured ID card payload + QR SVG/PNG data |
| `GET` | `/api/v1/animals/{animal_id}/id-card/print` | Farm Owner | Printable HTML/PDF Digital Identity Card (in `gu`/`hi`/`en`) |
| `POST` | `/api/v1/animals/{animal_id}/id-card/rotate-qr` | Farm Owner | Regenerate `qr_token` (invalidates old QR tag) |

### Module D: Milk Production
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/milk-production` | Farm Owner | List records filtered by `date_from`, `date_to`, `animal_id`, `session` |
| `POST` | `/api/v1/milk-production` | Farm Owner | Record morning/evening yield (validates `animal_id` belongs to active farm) |
| `PATCH` | `/api/v1/milk-production/{record_id}` | Farm Owner | Edit entry with optional `edited_reason` |
| `DELETE` | `/api/v1/milk-production/{record_id}` | Farm Owner | Delete mistaken entry |
| `GET` | `/api/v1/milk-production/reports` | Farm Owner | Daily, monthly, yearly, animal-wise & period comparison totals |

### Module E: Customers, Milk Sales & Payments
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/customers` | Farm Owner | List/search customers with current outstanding balance |
| `POST` | `/api/v1/customers` | Farm Owner | Create customer |
| `PATCH` | `/api/v1/customers/{customer_id}` | Farm Owner | Edit customer |
| `DELETE` | `/api/v1/customers/{customer_id}` | Farm Owner | Archive customer (history protected) |
| `GET` | `/api/v1/milk-sales` | Farm Owner | List sales filtered by date, customer, `payment_status` |
| `POST` | `/api/v1/milk-sales` | Farm Owner | Record milk sale; server computes `total_amount = qty * rate` |
| `PATCH` | `/api/v1/milk-sales/{sale_id}` | Farm Owner | Edit sale (recomputes `total_amount` & reconciles `payment_status`) |
| `GET` | `/api/v1/milk-sales/reports` | Farm Owner | Daily/monthly & customer-wise sales reports |
| `GET` | `/api/v1/payments` | Farm Owner | List payment history (`customer_id`, date range) |
| `POST` | `/api/v1/payments` | Farm Owner | Record payment; transactionally updates `milk_sales.paid_amount` & `payment_status` |

### Module F: Breeding & Pregnancy
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/breeding-records` | Farm Owner | List breeding / AI records (filter by `animal_id`, `outcome`) |
| `POST` | `/api/v1/breeding-records` | Farm Owner | Log AI/natural breeding; optionally creates suspected pregnancy with species-based `estimated_calving_date` |
| `PATCH` | `/api/v1/breeding-records/{record_id}` | Farm Owner | Update breeding outcome |
| `GET` | `/api/v1/pregnancies` | Farm Owner | List pregnancies clearly tagging `estimated` vs `vet_confirmed` |
| `POST` | `/api/v1/pregnancies` | Farm Owner | Create pregnancy record |
| `PATCH` | `/api/v1/pregnancies/{pregnancy_id}/confirm` | Farm Owner | Mark veterinarian confirmation & confirmed calving date |
| `PATCH` | `/api/v1/pregnancies/{pregnancy_id}/calving` | Farm Owner | Record actual calving date & calf details (optional auto-create calf animal profile) |

### Module G: Vaccination & Animal Health
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/vaccinations` | Farm Owner | List vaccination logs + upcoming due filter |
| `POST` | `/api/v1/vaccinations` | Farm Owner | Record vaccine (auto-links cost to `other_expenses` if `cost > 0`) |
| `PATCH` | `/api/v1/vaccinations/{vax_id}` | Farm Owner | Update vaccination record & synced expense |
| `GET` | `/api/v1/health-records` | Farm Owner | List disease, symptom, vet consultation, treatment logs |
| `POST` | `/api/v1/health-records` | Farm Owner | Log medical visit/treatment (auto-links `medical_cost` to `other_expenses`) |
| `PATCH` | `/api/v1/health-records/{record_id}` | Farm Owner | Update recovery status, follow-up, or cost |

### Module H: Feed & Other Expenses
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/expenses/feed` | Farm Owner | List feed & fodder expenses (daily/weekly/monthly/category/animal) |
| `POST` | `/api/v1/expenses/feed` | Farm Owner | Add feed expense |
| `PATCH` | `/api/v1/expenses/feed/{id}` | Farm Owner | Update feed expense |
| `DELETE` | `/api/v1/expenses/feed/{id}` | Farm Owner | Delete manual feed expense |
| `GET` | `/api/v1/expenses/other` | Farm Owner | List other expenses (`medicines`, `veterinary_fees`, `labour`, `electricity`, `equipment`, `transportation`, `other`) |
| `POST` | `/api/v1/expenses/other` | Farm Owner | Add manual non-feed expense |
| `PATCH` | `/api/v1/expenses/other/{id}` | Farm Owner | Update manual expense |
| `DELETE` | `/api/v1/expenses/other/{id}` | Farm Owner | Delete manual expense |
| `GET` | `/api/v1/expenses/summary` | Farm Owner | Daily, weekly, monthly, category-wise, and animal-wise breakdown |

### Module I: Income & Profit Dashboard
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/analytics/dashboard` | Farm Owner | KPIs: Total milk, Billed sales, Cash collected, Pending receivables, Expenses, Net profit |
| `GET` | `/api/v1/analytics/profit-loss` | Farm Owner | Monthly income vs expense series & P&L statement (`period`, `year`) |
| `GET` | `/api/v1/analytics/animal-performance` | Farm Owner | Animal-wise milk yield, allocated costs, and productivity ranking |
| `GET` | `/api/v1/analytics/export` | Premium Owner | Export CSV/PDF financial & production report |

### Module J: Nearby Veterinary Services
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/veterinary/nearby` | Farm Owner | Query real nearby vet clinics/doctors via Google Maps Places API (`lat`, `lng`, `radius_km`). Returns `integration_not_configured` if key absent (never fake data). |

### Module K: Notifications & Reminders
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/notifications` | User | List in-app notifications & unread count |
| `PATCH` | `/api/v1/notifications/{id}/read` | User | Mark notification read |
| `POST` | `/api/v1/notifications/read-all` | User | Mark all read |
| `POST` | `/api/v1/notifications/device-token` | User | Register/update FCM push token on active session |
| `POST` | `/api/v1/notifications/run-reminders` | Admin / Cron | Trigger due reminder sweep (vaccination, calving, health follow-up) |

### Module L: Subscriptions & Advertisements
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/subscriptions/plans` | Public | List Free vs Premium plan features & limits |
| `GET` | `/api/v1/subscriptions/me` | User | Get user's active subscription & quota usage |
| `POST` | `/api/v1/subscriptions/checkout` | User | Future payment gateway checkout stub (`501` until credentials configured) |
| `GET` | `/api/v1/ads` | User | Fetch active localized ads (`gu`/`hi`/`en`) by placement |
| `POST` | `/api/v1/ads/{ad_id}/event` | User | Track `impression` or `click` |
