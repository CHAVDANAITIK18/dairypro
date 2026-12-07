# 02 – System Architecture

## 1. High-Level Architecture

DairyPro uses a **clean, API-first, modular monolith backend** (FastAPI + PostgreSQL 17) paired with a cross-platform client (Flutter or Mobile-First PWA), separated cleanly by RESTful JSON contracts under `/api/v1`.

```mermaid
flowchart LR
    Client["Client App (Gujarati / Hindi / English)"] -->|HTTPS REST + JWT| Gateway["FastAPI API Gateway (/api/v1)"]
    Client -->|QR Scan URL| QRRoute["Public/Auth QR Endpoint"]
    QRRoute --> Gateway

    subgraph Backend["DairyPro Backend (Modular Monolith)"]
        Auth["Auth & Multi-Farm RBAC"]
        Core["Animals, Milk, Sales, Health, Breeding, Expenses"]
        Analytics["Income & Profit Engine"]
        QR["Digital ID Card & QR Service"]
        Notify["Reminder Scheduler & Notification Engine"]
        Billing["Freemium Gate & Ads Service"]
        Adapters["External Service Adapters"]
    end

    Gateway --> Auth
    Auth --> Core
    Auth --> Analytics
    Auth --> QR
    Auth --> Notify
    Auth --> Billing

    Core --> DB[("PostgreSQL 17")]
    Analytics --> DB
    QR --> DB
    Notify --> DB
    Billing --> DB

    Core --> Media["Media Storage (Local / S3)"]
    Adapters --> Maps["Google Maps Places API (Keyed / Placeholder)"]
    Adapters --> FCM["Firebase Cloud Messaging (Keyed / Placeholder)"]
    Adapters --> SMS["OTP SMS / SMTP Gateway (Keyed / Placeholder)"]
    Adapters --> Pay["Payment Gateway Adapter (Future)"]
```

---

## 2. Multi-Farm Ownership & Security Architecture

### 2.1 Tenant & Authorization Model
Every farm-owned resource (`animals`, `milk_production`, `customers`, `milk_sales`, `payments`, `vaccinations`, `health_records`, `pregnancies`, `breeding_records`, `feed_expenses`, `other_expenses`) carries a `farm_id` foreign key.

1. **Authentication:**
   - Supports **Mobile Number (`+91`)** and **Email** login.
   - Passwords hashed using **Argon2id**.
   - Short-lived JWT Access Token (`15–30 min`) + hashed Refresh Token stored in `user_sessions` (revocable on logout / password reset).
   - Forgot-password & mobile verification via time-limited hashed OTPs (`otp_verifications`, max 5 attempts, 10-minute TTL).
2. **Authorization (Cross-Farm Isolation):**
   - Every protected request resolves `current_user` and validates `X-Farm-Id` (or path `farm_id`) against `farms.owner_id == current_user.id` (with future `farm_members` role table readiness for farm managers / vets).
   - **Zero trusting client-supplied IDs without ownership verification:** Querying `/animals/{animal_id}` or `/sales/{sale_id}` always joins/filters by `farm_id` owned by `current_user`. Unauthorized access returns `403 Forbidden` or `404 Not Found` (preventing ID enumeration).
3. **Roles:**
   - `farmer` (standard owner of one or more farms)
   - `admin` (platform operator for advertisements & support)
   - `veterinarian` (reserved role for future expansion)

---

## 3. Digital Animal Identity Card & QR Security Model

```mermaid
sequenceDiagram
    participant Scanner as Any QR Scanner / App
    participant API as FastAPI QR Endpoint
    participant Auth as JWT Guard
    participant DB as PostgreSQL

    Scanner->>API: GET /api/v1/id-card/{qr_token}
    API->>DB: Lookup Animal by opaque qr_token
    alt Unauthenticated or Non-Owner
        API-->>Scanner: 200 Public Safe Card (Animal Code, Name, Type, Breed, Photo, Health Status Badge, Farm Name/District ONLY — NO phone, address, or financials)
    else Authenticated Authorized Farm Owner
        Auth->>API: Verify JWT + farm_id ownership
        API-->>Scanner: 200 Full Digital Profile (Owner details, Milk summary, Vaccinations, Health, Breeding, Pregnancies, Expenses, Printable Card)
    end
```

### Key Privacy Safeguards
- **Opaque UUID/Random Token (`qr_token`):** QR codes encode `https://<host>/card/<qr_token>` (or app deep link) — **never** predictable sequential primary keys (`id=1, 2, 3`).
- **Regenerable Token:** Farmers can rotate/regenerate an animal's `qr_token` if a tag is lost or compromised.
- **Public vs Private Field Separation:** Unauthenticated scans never expose farmer mobile number, email, home address, purchase price, or financial records.

---

## 4. Financial Integrity & Anti-Double-Counting Model

Module E and Module I explicitly require preventing double-counting between sales and payments, and distinguishing revenue from cash received.

### Accounting Rules
1. **Milk Sales (`milk_sales`):**
   - Represents **Accrued Revenue** (`total_amount = ROUND(quantity_litres * rate_per_litre, 2)`).
   - Computed server-side (never trusted blindly from client totals).
2. **Customer Payments (`payments`):**
   - Represents **Actual Cash / UPI / Bank Received** from a customer.
   - A payment may link to a specific `milk_sale_id` or settle customer balance FIFO/general account.
   - Server recalculates `milk_sales.paid_amount` and `milk_sales.payment_status` (`pending` when `paid_amount == 0`, `partial` when `0 < paid_amount < total_amount`, `paid` when `paid_amount >= total_amount`) inside a **DB transaction**.
3. **Dashboard Metrics (No Double Counting):**
   - **Total Billed Milk Revenue** = `SUM(milk_sales.total_amount)` (accrual basis)
   - **Total Cash Received** = `SUM(payments.amount)` (cash-flow basis)
   - **Pending Receivables** = `Total Billed Milk Revenue - Total Cash Received`
   - **Total Expenses** = `SUM(feed_expenses.total_cost) + SUM(other_expenses.amount)`
     - *Medical Expense Rule:* When a user enters a medical expense inside `health_records.medical_cost` or `vaccinations.cost`, the backend either stores a linked `other_expenses` row (`source_type='health_record'`, `source_id=...`) OR aggregates cleanly without creating duplicate unlinked rows. **Chosen Pattern:** Single-source-of-truth ledger — `health_records` / `vaccinations` record clinical details + optional `expense_id` FK to `other_expenses` (or auto-synced `other_expenses` entry with unique `(source_type, source_id)`), ensuring `other_expenses` is the canonical expense ledger and never double-counted!
   - **Net Profit (Accrual)** = `Total Billed Milk Revenue - Total Expenses`
   - **Net Cash Flow** = `Total Cash Received - Total Expenses` (shown alongside Accrual Profit for total clarity).

---

## 5. Pregnancy & Breeding Calculation Rules

- **Estimated Calving Date:** Automatically derived from `breeding_date` using species gestation constants:
  - Cow: `+283 days`
  - Buffalo: `+310 days`
  - Goat / Sheep: `+150 days`
- **Confirmed vs Estimated Separation:**
  - `pregnancies.estimated_calving_date` (system-calculated, tagged `is_vet_confirmed = false`)
  - `pregnancies.confirmed_calving_date` + `confirmed_at` + `vet_name` (`is_vet_confirmed = true`)
  - UI & API always return `date_source: "estimated" | "vet_confirmed"` so farmers never confuse estimates with veterinary confirmation.

---

## 6. Multilingual & Localization Architecture

- **Supported Locales:** `gu` (Gujarati – **default**), `hi` (Hindi), `en` (English).
- **Client-Side Localization:**
  - All UI labels, navigation, buttons, form hints, validation messages, empty states, and print templates resolve via translation keys (`gu`, `hi`, `en`).
  - User's `preferred_language` persists in `users.preferred_language` and local device storage (defaults to `gu` on first launch).
- **Backend Localization:**
  - API returns structured validation/error codes (e.g., `ANIMAL_TAG_DUPLICATE`, `INSUFFICIENT_PLAN_LIMIT`) plus localized messages based on `Accept-Language` / user preference.
  - Notifications store `template_key` + `template_params` (JSONB) alongside rendered text in the user's preferred language so language switches stay consistent.

---

## 7. Notifications & Reminders Pipeline

- **Scheduled Daily Job (e.g., 07:00 IST):**
  1. Scans `vaccinations` where `next_due_date` is within `7 days`, `1 day`, or overdue (deduplicated via `notification_key`).
  2. Scans `pregnancies` (`status = 'active'`) for trimester follow-ups and calving reminders (`14 days`, `3 days`, `due today`).
  3. Scans `health_records` with upcoming `follow_up_date`.
  4. Inserts rows into `notifications` (`channel = 'in_app' | 'push'`).
  5. Dispatches push messages via **FCM Adapter** if `FCM_SERVER_KEY` / Firebase service account is configured and user has registered `device_tokens`; otherwise logs delivery as `push_skipped_unconfigured` while keeping in-app notifications 100% functional.

---

## 8. External Integration Adapters (Graceful Fallback Policy)

| Integration | Production Provider | Missing Credentials Behavior |
|---|---|---|
| **Nearby Veterinary Services** | Google Maps Places API + Geocoding | Returns `status: "not_configured"` with clear message; **never returns fake vets/phones/addresses**. |
| **Push Notifications** | Firebase Cloud Messaging (FCM) | In-app notifications work fully; push delivery gracefully no-ops with status logged. |
| **SMS OTP (Mobile Auth/Reset)** | MSG91 / Twilio Adapter | Development mode logs OTP to secure dev console/test harness only (`ENVIRONMENT=development`); production rejects sending without provider config. |
| **Object Storage (Animal Photos)** | S3 / Cloudflare R2 / Cloudinary | Local signed/scoped `uploads/` storage adapter during development with MIME/size validation (`jpg/png/webp`, max `5MB`). |
| **Subscription Payments** | Razorpay / Cashfree Adapter | Architecture & webhook contract defined; checkout endpoint returns `501 / integration_pending` until merchant keys are configured. |
