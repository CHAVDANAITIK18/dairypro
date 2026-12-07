# 01 – Requirements Analysis & Technology Stack

## 1. Workspace & Environment Inspection

**Workspace Path:** `c:\Users\Naitik Chavda\OneDrive\Desktop\dairypro`  
**Initial State:** Empty directory (no existing source code, git repository, or configuration files).

| Tool / Runtime | Status | Observed Version / Path |
|---|---|---|
| Python | Installed | `3.14.7` (`pip` available) |
| Node.js / npm | Installed | `v26.13.0` / `11.20.0` |
| PostgreSQL | Installed | `17` (`C:\Program Files\PostgreSQL\17`) |
| Docker | Installed | `29.10.1` |
| Git | Installed | `2.55.0.windows.3` |
| Flutter SDK | **Not Found** | Not on `PATH`, `C:\src\flutter`, `C:\flutter`, or `%LOCALAPPDATA%` |
| Dart SDK | **Not Found** | Not installed |
| Java JDK / Android SDK | **Not Found** | `java` command unavailable |

---

## 2. Requirements Analysis

### 2.1 Target Users & Multi-Tenancy
- **Primary Users:** Individual Indian dairy farmers, small & large dairy farm owners, cattle owners, and commercial dairy businesses.
- **Future Personas (extensible via RBAC):** Veterinary doctors (read/annotate shared records), Dairy suppliers & advertisers (managed ad placements).
- **Multi-Farm Support:** One user account can own/manage multiple farms (`farms`), with strict active-farm scoping (`farm_id`) enforced on every query and mutation.

### 2.2 Functional Modules Summary (Modules A–L)

| Module | Core Capabilities & Domain Rules |
|---|---|
| **A. Auth & User Management** | Register & login via mobile number (`+91`) or email; password reset (OTP/token); user profile; multiple farms per user; farm switching; Argon2id/bcrypt password hashing; JWT access + rotating refresh tokens. |
| **B. Animal Management** | Full animal lifecycle (`Active`, `Sold`, `Deceased`, archived); unique human-readable `animal_code` + ear tag; species (`cow`, `buffalo`, `goat`, `sheep`, `other`), Indian breeds (Gir, Murrah, Mehsana, Jaffarabadi, HF, Jersey, etc.), DOB, gender, weight, purchase date/price, multiple photos; search & multi-filter; archive/history protection (animals with production/medical history cannot be hard-deleted). |
| **C. Digital Animal Identity Card** | Printable & shareable digital ID card (Photo, Animal ID, Name, Breed, Type, DOB, Owner summary, Health & Milk summary, QR code). Unguessable `qr_token` URL/deep-link; unauthenticated scans expose only safe public verification attributes (never farmer phone/address/financials); authenticated owner scans open full history (milk, vaccinations, treatments, pregnancies, breeding, calving, expenses). |
| **D. Milk Production** | Animal-wise `morning` & `evening` entries in litres (`NUMERIC(8,2)`); daily farm totals; date-wise, monthly, yearly summaries & animal/period comparisons; charts; audit-safe editing of incorrect entries (`updated_at`, edit reason/history). |
| **E. Milk Sales & Payments** | Customer directory; milk sales records (`quantity_litres × rate_per_litre = total_amount`); payment statuses (`paid`, `partial`, `pending`) computed/synchronized from `payments`; payment history (cash/UPI/bank); customer-wise ledger & daily/monthly sales reports. |
| **F. Pregnancy & Breeding** | AI / natural breeding logs; pregnancy check & vet confirmation flag; clear UI/API separation between **estimated calving date** (gestation rule: ~283 days cow, ~310 days buffalo, ~150 days goat/sheep) and **veterinarian-confirmed date**; actual calving date + calf linkage/details; automated reminders. |
| **G. Health & Vaccination** | Vaccination schedules with `next_due_date` & automated reminders; disease/symptom logs; vet consultation, treatments, medicines, and medical expenses (linked cleanly to financial expense views without double-counting). |
| **H. Feed & Expense Management** | Dedicated `feed_expenses` (cattle feed, green fodder, dry fodder) and `other_expenses` (medicines, vet fees, labour, electricity, equipment, transport, other); optional `animal_id` allocation; daily, weekly, monthly, category-wise, and animal-wise reports. |
| **I. Income & Profit Dashboard** | KPIs: Total Milk Production (L), Billed Milk Sales Revenue (INR), Cash Collected (INR), Outstanding Receivables (INR), Total Expenses (INR), Net Profit (`Total Income - Total Expenses`); animal-wise ROI/yield; monthly income vs expense charts; strict anti-double-counting rule. |
| **J. Nearby Veterinary Services** | Map + list view via Google Maps Places/Geocoding API adapter. **Zero fabricated doctors, phone numbers, or addresses.** When `GOOGLE_MAPS_API_KEY` is absent, returns explicit `integration_not_configured` status with documented setup steps. |
| **K. Notifications & Reminders** | Automated scheduled/event-driven reminders for upcoming vaccinations, pregnancy follow-ups, expected calving, and vet appointments; in-app notification center + read state + FCM push token registry. |
| **L. Subscription & Ads** | Freemium gating (`free` vs `premium` plan limits, e.g., max animals, advanced analytics, CSV/PDF export, multi-farm) + sponsored `advertisements` placement schema (cattle feed, vet products, dairy equipment). Payment gateway (`razorpay`/`cashfree`) stubbed behind adapter interface until credentials are provided. |

### 2.3 Required Screens (26 Screens)
1. Splash Screen
2. Welcome Screen
3. Login Screen
4. Registration Screen
5. Forgot Password
6. Main Dashboard
7. Animal Management
8. Add / Edit Animal
9. Animal Details
10. Digital Animal Identity Card (with Print / Export & QR Scanner)
11. Milk Production
12. Milk Sales
13. Customers
14. Payments
15. Pregnancy Management
16. Breeding Records
17. Vaccination
18. Animal Health
19. Feed Expenses
20. Other Expenses
21. Income & Profit
22. Veterinary Services
23. Notifications
24. Subscription
25. User Profile
26. Settings (Language switcher, Farm switcher, Security)

### 2.4 Multilingual & UI/UX Requirements
- **Languages:** Gujarati (`gu` – **default**), Hindi (`hi`), English (`en`).
- **Localization Architecture:** Key-based ARB/JSON translation bundles (`l10n/app_gu.arb` or `locales/gu.json`, `hi`, `en`), UTF-8 throughout DB/API, `Noto Sans Gujarati` + `Noto Sans Devanagari` + `Inter` fonts so scripts render reliably in UI and printable ID cards.
- **Visual Design:** Primary Green (`#1B7A43` / `#145A32`) & crisp White (`#FFFFFF` / `#F7FAF8`) palette, large farmer-friendly tap targets (`>= 48px`), clear iconography, explicit loading/empty/error/success states, and mobile-first responsive layouts.

---

## 3. Finalized Technology Stack

### 3.1 Backend & Database (Confirmed & Ready Locally)
- **API Framework:** Python `3.14` + **FastAPI** + **Pydantic v2** + **Uvicorn**
- **ORM & Migrations:** **SQLAlchemy 2.0+** + **Alembic** + **Psycopg 3 (`psycopg[binary]`)**
- **Database:** **PostgreSQL 17** (native local install or Docker `postgres:17-alpine`)
- **Auth & Security:** JWT (`PyJWT`) + Argon2id (`pwdlib[argon2]` / `argon2-cffi`) + Role/Ownership Dependencies
- **QR & Printable Cards:** `qrcode` + `Pillow` + `WeasyPrint` or HTML/CSS print-ready templates (or client-side print/PDF)
- **Background Jobs (Reminders):** `APScheduler` / FastAPI background task runner (extensible to Celery/Redis for scale)
- **Testing:** `pytest`, `httpx` (`TestClient` / `AsyncClient`), `pytest-cov`, real PostgreSQL test database

### 3.2 Frontend Decision Point (Important Environment Note)
Because **Flutter SDK, Dart SDK, Java JDK, and Android SDK are NOT installed** on this machine:

| Option | Stack | Pros | Cons / Requirement |
|---|---|---|---|
| **Option 1 (Prompt Preferred — Requires SDK Setup)** | **Flutter + Dart** (Android, iOS, Web) | Matches preferred stack; native mobile APK/IPA; single codebase with `flutter_localizations` (`.arb`), `mobile_scanner`, `qr_flutter`, `fl_chart`. | Cannot compile, run, or execute Flutter widget/UI tests in this environment until **Flutter SDK + Dart + Android Studio/JDK** are installed on Windows. |
| **Option 2 (Immediately Executable Alternative)** | **React 19 + TypeScript + Vite + Tailwind CSS (Installable Mobile-First PWA)** | Runs, builds, and executes Vitest + Playwright UI tests **immediately** with installed Node.js `v26.13.0`; installable on Android/iOS home screens; instant QR/print card rendering. | Not native Flutter/Dart (though easily paired with the exact same FastAPI backend). |

**Recommendation for Review:**
- **Backend + PostgreSQL** proceeds immediately on **Python / FastAPI / PostgreSQL 17**.
- For **Frontend**, please confirm in your review:
  1. **Install Flutter SDK** before Phase 2 so we build and run tests on real Flutter/Dart, **OR**
  2. **Build Mobile-First PWA (React + TypeScript)** first so every UI screen and end-to-end test runs and verifies locally right away (with an API-first backend ready for a Flutter client anytime).

---

## 4. Flutter Setup Requirements (If Option 1 is Chosen)

To develop, run, and test Flutter locally on Windows:
1. **Git for Windows** *(already installed: `2.55.0`)*.
2. **Flutter SDK** (Stable channel, Windows x64) extracted to e.g. `C:\src\flutter` with `C:\src\flutter\bin` added to `PATH` (includes **Dart SDK**).
3. **Java JDK 17** (e.g., Eclipse Temurin 17) + **Android Studio** (Android SDK, Android SDK Platform-Tools, Android SDK Command-line Tools, and an Android Emulator or physical USB-debugging device).
4. **Google Chrome** (for `flutter run -d chrome` quick UI testing without an emulator) or **Visual Studio C++ Desktop workload** (for Windows desktop target).
5. Run `flutter doctor -v` and accept Android licenses (`flutter doctor --android-licenses`) before Phase 2.
