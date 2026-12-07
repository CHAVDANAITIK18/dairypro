# 06 – Testing & Quality Verification Guide

## 1. Test Architecture

DairyPro combines unit tests, live PostgreSQL 17 integration tests, static linting, and frontend UI/route tests.

### Backend (`backend/tests/`)
| Test File | Scope Covered |
|---|---|
| `test_health_and_i18n.py` | `/api/v1/health`, Gujarati (`gu`) default, Hindi (`hi`) & English (`en`) header resolution |
| `test_models_and_schema.py` | All 17 core + 2 auth ORM tables, `farm_id` FK enforcement, unique/partial indexes, offline Alembic DDL |
| `test_security_and_validation.py` | Argon2id password hashing, JWT expiry/tamper rejection, OTP hashing, `+91` mobile normalization, Pillow image magic-byte validation |
| `test_auth_and_animals_api.py` | Registration, multi-farm, animal CRUD, auto `DP-0001` codes, cross-farm isolation (`403`/`404`), archive protection |
| `test_milk_and_sales_api.py` | Morning/evening milk, duplicate session guard (`409`), audit edit, `qty * rate` math, partial/full payments, overpayment block |
| `test_health_and_breeding_api.py` | Species gestation dates, estimated vs. vet-confirmed calving, calving + auto calf profile, 1:1 linked `OtherExpense` sync |
| `test_expenses_and_analytics_api.py` | Feed & manual expenses, linked expense protection, anti-double-counting KPIs (`billed` vs `cash_collected`), P&L & animal performance |
| `test_id_card_and_qr_api.py` | SVG QR generation, public redacted vs. owner full scan, Gujarati printable HTML card, QR token rotation |
| `test_veterinary_and_notifications_api.py` | Haversine distance, honest unconfigured Maps placeholder (zero fake vets), deduplicated localized reminders, read state |
| `test_billing_and_ads_api.py` | Freemium plan limits (`max_farms=1`), Premium CSV export gate (`403` vs `200`), `501` checkout stub, admin-only localized ads |
| `test_regression_e2e.py` | Refresh token rotation, OTP password reset + session revocation, animal search/filter, PNG upload/delete, FIFO customer payment |

### Frontend (`frontend/src/test/`)
- `App.test.tsx`: Gujarati default rendering, live `gu`/`hi`/`en` switching, auth/module route checks, and full 26-screen smoke rendering verifying zero placeholder screens remain.

---

## 2. How to Run Tests

### Prerequisites
Start PostgreSQL 17 container and ensure `dairypro_test` exists:
```powershell
docker compose up -d db
docker exec dairypro-postgres psql -U dairypro -d dairypro -c "CREATE DATABASE dairypro_test OWNER dairypro;"
```

### Run Backend Lint & Live PostgreSQL Suite
```powershell
.\backend\.venv\Scripts\ruff.exe check backend
.\backend\.venv\Scripts\python.exe -m pytest backend\tests -v --cov=backend/app --cov-report=term-missing
```

### Run Frontend Tests & Production Build
```powershell
npm --prefix frontend test
npm --prefix frontend run build
```
