# 03 – Database Schema & ER Diagram (PostgreSQL 17)

## 1. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    users ||--o{ farms : owns
    users ||--o{ user_sessions : authenticates
    users ||--o{ otp_verifications : requests
    users ||--o{ notifications : receives
    users ||--o{ subscriptions : subscribes

    farms ||--o{ animals : houses
    farms ||--o{ milk_production : records
    farms ||--o{ customers : serves
    farms ||--o{ milk_sales : generates
    farms ||--o{ payments : collects
    farms ||--o{ vaccinations : schedules
    farms ||--o{ health_records : logs
    farms ||--o{ pregnancies : tracks
    farms ||--o{ breeding_records : logs
    farms ||--o{ feed_expenses : incurs
    farms ||--o{ other_expenses : incurs

    animals ||--o{ animal_images : has
    animals ||--o{ milk_production : produces
    animals ||--o{ vaccinations : receives
    animals ||--o{ health_records : has
    animals ||--o{ breeding_records : participates_as_dam
    animals ||--o{ pregnancies : carries
    animals ||--o{ feed_expenses : allocated_to
    animals ||--o{ other_expenses : allocated_to

    breeding_records ||--o| pregnancies : initiates
    customers ||--o{ milk_sales : buys
    customers ||--o{ payments : pays
    milk_sales ||--o{ payments : settles
    other_expenses ||--o| health_records : links_medical_cost
    other_expenses ||--o| vaccinations : links_vaccine_cost
```

---

## 2. Core Design & Integrity Conventions

- **Primary Keys:** `UUID` (`gen_random_uuid()`) across all domain tables to prevent sequential ID enumeration.
- **Timestamps:** Every table includes `created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()` and `updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`.
- **Soft-Delete / Archive Protection:** `animals` and `customers` use `is_archived` / `archived_at` (plus `status` on `animals`) so historical milk, sales, medical, and breeding logs are never orphaned or destroyed.
- **Cross-Farm Isolation:** Every farm-scoped table includes `farm_id UUID NOT NULL REFERENCES farms(id)` and composite indexes beginning with `(farm_id, ...)`.
- **Financial Precision:** All monetary columns use `NUMERIC(12, 2)`; milk volume uses `NUMERIC(8, 2)`; feed weight uses `NUMERIC(10, 2)`.
- **Multilingual UTF-8:** Full Unicode storage for Gujarati, Hindi, and English strings.

---

## 3. Normalized Table Specifications (All 17 Core Tables + Auth Support)

### 3.1 `users` (Table 1)
Stores registered farmers, farm owners, and platform admins.

| Column | Type | Constraints / Notes |
|---|---|---|
| `id` | `UUID` | `PK, DEFAULT gen_random_uuid()` |
| `full_name` | `VARCHAR(120)` | `NOT NULL` |
| `mobile_number` | `VARCHAR(20)` | `UNIQUE` (E.164 e.g. `+919876543210`; at least one of mobile/email required via `CHECK`) |
| `email` | `VARCHAR(255)` | `UNIQUE` |
| `password_hash` | `TEXT` | `NOT NULL` (Argon2id) |
| `role` | `VARCHAR(20)` | `NOT NULL DEFAULT 'farmer'` (`farmer`, `admin`, `veterinarian`) |
| `preferred_language` | `VARCHAR(5)` | `NOT NULL DEFAULT 'gu'` (`gu`, `hi`, `en`) |
| `profile_photo_url` | `TEXT` | `NULL` |
| `is_mobile_verified` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` |
| `is_email_verified` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` |
| `is_active` | `BOOLEAN` | `NOT NULL DEFAULT TRUE` |
| `last_login_at` | `TIMESTAMPTZ` | `NULL` |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` |

**Indexes:** `UNIQUE INDEX uq_users_mobile`, `UNIQUE INDEX uq_users_email`.  
**Check:** `CHECK (mobile_number IS NOT NULL OR email IS NOT NULL)`.

---

### 3.2 `farms` (Table 2)
Supports multiple farms per user.

| Column | Type | Constraints / Notes |
|---|---|---|
| `id` | `UUID` | `PK` |
| `owner_id` | `UUID` | `NOT NULL REFERENCES users(id) ON DELETE RESTRICT` |
| `name` | `VARCHAR(150)` | `NOT NULL` |
| `registration_number` | `VARCHAR(80)` | `NULL` |
| `address_line` | `TEXT` | `NULL` |
| `village_city` | `VARCHAR(100)` | `NULL` |
| `district` | `VARCHAR(100)` | `NULL` |
| `state` | `VARCHAR(100)` | `NULL DEFAULT 'Gujarat'` |
| `pincode` | `VARCHAR(10)` | `NULL` |
| `latitude` | `NUMERIC(9,6)` | `NULL` (for nearby vet lookup) |
| `longitude` | `NUMERIC(9,6)` | `NULL` |
| `is_default` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` |
| `is_archived` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | `NOT NULL` |

**Indexes:** `idx_farms_owner_id (owner_id)`.

---

### 3.3 `animals` (Table 3)
Individual animal registry with Digital ID Card token.

| Column | Type | Constraints / Notes |
|---|---|---|
| `id` | `UUID` | `PK` |
| `farm_id` | `UUID` | `NOT NULL REFERENCES farms(id) ON DELETE RESTRICT` |
| `animal_code` | `VARCHAR(30)` | `NOT NULL` (human-readable e.g. `DP-0001`, unique per farm) |
| `ear_tag_number` | `VARCHAR(60)` | `NULL` (unique per farm when present) |
| `qr_token` | `UUID` | `NOT NULL UNIQUE DEFAULT gen_random_uuid()` |
| `name` | `VARCHAR(100)` | `NOT NULL` |
| `animal_type` | `VARCHAR(30)` | `NOT NULL` (`cow`, `buffalo`, `goat`, `sheep`, `other`) |
| `breed` | `VARCHAR(80)` | `NULL` |
| `date_of_birth` | `DATE` | `NULL` |
| `gender` | `VARCHAR(15)` | `NOT NULL` (`female`, `male`) |
| `weight_kg` | `NUMERIC(7,2)` | `NULL CHECK (weight_kg > 0)` |
| `purchase_date` | `DATE` | `NULL` |
| `purchase_price` | `NUMERIC(12,2)` | `NULL CHECK (purchase_price >= 0)` |
| `status` | `VARCHAR(20)` | `NOT NULL DEFAULT 'active'` (`active`, `sold`, `deceased`) |
| `status_changed_at` | `DATE` | `NULL` |
| `notes` | `TEXT` | `NULL` |
| `is_archived` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | `NOT NULL` |

**Indexes & Constraints:**
- `UNIQUE (farm_id, animal_code)`
- `UNIQUE (farm_id, ear_tag_number) WHERE ear_tag_number IS NOT NULL`
- `UNIQUE INDEX uq_animals_qr_token (qr_token)`
- `INDEX idx_animals_farm_type_status (farm_id, animal_type, status, is_archived)`

---

### 3.4 `animal_images` (Table 4)
| Column | Type | Constraints / Notes |
|---|---|---|
| `id` | `UUID` | `PK` |
| `farm_id` | `UUID` | `NOT NULL REFERENCES farms(id)` |
| `animal_id` | `UUID` | `NOT NULL REFERENCES animals(id) ON DELETE CASCADE` |
| `image_url` | `TEXT` | `NOT NULL` |
| `is_primary` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` |
| `uploaded_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | `NOT NULL` |

**Indexes:** `idx_animal_images_animal_id (animal_id)`.

---

### 3.5 `milk_production` (Table 5)
Morning and evening milk yield per animal per date.

| Column | Type | Constraints / Notes |
|---|---|---|
| `id` | `UUID` | `PK` |
| `farm_id` | `UUID` | `NOT NULL REFERENCES farms(id)` |
| `animal_id` | `UUID` | `NOT NULL REFERENCES animals(id) ON DELETE RESTRICT` |
| `recorded_date` | `DATE` | `NOT NULL` |
| `session` | `VARCHAR(10)` | `NOT NULL CHECK (session IN ('morning', 'evening'))` |
| `quantity_litres` | `NUMERIC(8,2)` | `NOT NULL CHECK (quantity_litres >= 0)` |
| `fat_percentage` | `NUMERIC(4,2)` | `NULL CHECK (fat_percentage >= 0 AND fat_percentage <= 20)` |
| `snf_percentage` | `NUMERIC(4,2)` | `NULL CHECK (snf_percentage >= 0 AND snf_percentage <= 20)` |
| `notes` | `TEXT` | `NULL` |
| `edited_reason` | `VARCHAR(255)` | `NULL` (populated when farmer corrects an entry) |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | `NOT NULL` |

**Constraints & Indexes:**
- `UNIQUE (animal_id, recorded_date, session)` (prevents accidental double entry; farmers edit the existing morning/evening record)
- `INDEX idx_milk_prod_farm_date (farm_id, recorded_date DESC)`

---

### 3.6 `customers` (Table 6)
| Column | Type | Constraints / Notes |
|---|---|---|
| `id` | `UUID` | `PK` |
| `farm_id` | `UUID` | `NOT NULL REFERENCES farms(id)` |
| `name` | `VARCHAR(120)` | `NOT NULL` |
| `phone` | `VARCHAR(20)` | `NULL` |
| `address` | `TEXT` | `NULL` |
| `customer_type` | `VARCHAR(30)` | `NOT NULL DEFAULT 'household'` (`household`, `dairy_society`, `shop`, `hotel`, `other`) |
| `default_rate_per_litre` | `NUMERIC(8,2)` | `NULL CHECK (default_rate_per_litre >= 0)` |
| `is_archived` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | `NOT NULL` |

**Indexes:** `idx_customers_farm_name (farm_id, name)`.

---

### 3.7 `milk_sales` (Table 7)
| Column | Type | Constraints / Notes |
|---|---|---|
| `id` | `UUID` | `PK` |
| `farm_id` | `UUID` | `NOT NULL REFERENCES farms(id)` |
| `customer_id` | `UUID` | `NOT NULL REFERENCES customers(id) ON DELETE RESTRICT` |
| `sale_date` | `DATE` | `NOT NULL` |
| `session` | `VARCHAR(15)` | `NOT NULL DEFAULT 'morning'` (`morning`, `evening`, `daily`) |
| `quantity_litres` | `NUMERIC(8,2)` | `NOT NULL CHECK (quantity_litres > 0)` |
| `rate_per_litre` | `NUMERIC(8,2)` | `NOT NULL CHECK (rate_per_litre >= 0)` |
| `total_amount` | `NUMERIC(12,2)` | `NOT NULL` (server-computed: `ROUND(quantity_litres * rate_per_litre, 2)`) |
| `paid_amount` | `NUMERIC(12,2)` | `NOT NULL DEFAULT 0 CHECK (paid_amount >= 0)` |
| `payment_status` | `VARCHAR(15)` | `NOT NULL DEFAULT 'pending'` (`pending`, `partial`, `paid`) |
| `notes` | `TEXT` | `NULL` |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | `NOT NULL` |

**Indexes:** `idx_milk_sales_farm_date (farm_id, sale_date DESC)`, `idx_milk_sales_customer (farm_id, customer_id, payment_status)`.

---

### 3.8 `payments` (Table 8)
| Column | Type | Constraints / Notes |
|---|---|---|
| `id` | `UUID` | `PK` |
| `farm_id` | `UUID` | `NOT NULL REFERENCES farms(id)` |
| `customer_id` | `UUID` | `NOT NULL REFERENCES customers(id) ON DELETE RESTRICT` |
| `milk_sale_id` | `UUID` | `NULL REFERENCES milk_sales(id) ON DELETE RESTRICT` |
| `payment_date` | `DATE` | `NOT NULL` |
| `amount` | `NUMERIC(12,2)` | `NOT NULL CHECK (amount > 0)` |
| `payment_method` | `VARCHAR(20)` | `NOT NULL DEFAULT 'cash'` (`cash`, `upi`, `bank_transfer`, `other`) |
| `reference_number` | `VARCHAR(80)` | `NULL` |
| `notes` | `TEXT` | `NULL` |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | `NOT NULL` |

**Indexes:** `idx_payments_farm_date (farm_id, payment_date DESC)`, `idx_payments_sale_id (milk_sale_id)`.

---

### 3.9 `vaccinations` (Table 9)
| Column | Type | Constraints / Notes |
|---|---|---|
| `id` | `UUID` | `PK` |
| `farm_id` | `UUID` | `NOT NULL REFERENCES farms(id)` |
| `animal_id` | `UUID` | `NOT NULL REFERENCES animals(id) ON DELETE RESTRICT` |
| `vaccine_name` | `VARCHAR(120)` | `NOT NULL` |
| `vaccination_date` | `DATE` | `NOT NULL` |
| `next_due_date` | `DATE` | `NULL` |
| `dose_number` | `INTEGER` | `NULL CHECK (dose_number > 0)` |
| `administered_by` | `VARCHAR(120)` | `NULL` |
| `cost` | `NUMERIC(12,2)` | `NOT NULL DEFAULT 0 CHECK (cost >= 0)` |
| `expense_id` | `UUID` | `NULL REFERENCES other_expenses(id) ON DELETE SET NULL` |
| `notes` | `TEXT` | `NULL` |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | `NOT NULL` |

**Indexes:** `idx_vaccinations_due (farm_id, next_due_date)` , `idx_vaccinations_animal (animal_id, vaccination_date DESC)`.

---

### 3.10 `health_records` (Table 10)
| Column | Type | Constraints / Notes |
|---|---|---|
| `id` | `UUID` | `PK` |
| `farm_id` | `UUID` | `NOT NULL REFERENCES farms(id)` |
| `animal_id` | `UUID` | `NOT NULL REFERENCES animals(id) ON DELETE RESTRICT` |
| `record_date` | `DATE` | `NOT NULL` |
| `disease_or_condition` | `VARCHAR(150)` | `NOT NULL` |
| `symptoms` | `TEXT` | `NULL` |
| `veterinarian_name` | `VARCHAR(120)` | `NULL` |
| `consultation_notes` | `TEXT` | `NULL` |
| `treatment_details` | `TEXT` | `NULL` |
| `medicine_details` | `TEXT` | `NULL` |
| `follow_up_date` | `DATE` | `NULL` |
| `medical_cost` | `NUMERIC(12,2)` | `NOT NULL DEFAULT 0 CHECK (medical_cost >= 0)` |
| `expense_id` | `UUID` | `NULL REFERENCES other_expenses(id) ON DELETE SET NULL` |
| `recovery_status` | `VARCHAR(20)` | `NOT NULL DEFAULT 'ongoing'` (`ongoing`, `recovered`, `chronic`) |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | `NOT NULL` |

**Indexes:** `idx_health_animal_date (animal_id, record_date DESC)`, `idx_health_followup (farm_id, follow_up_date)`.

---

### 3.11 `breeding_records` (Table 11)
| Column | Type | Constraints / Notes |
|---|---|---|
| `id` | `UUID` | `PK` |
| `farm_id` | `UUID` | `NOT NULL REFERENCES farms(id)` |
| `animal_id` | `UUID` | `NOT NULL REFERENCES animals(id) ON DELETE RESTRICT` |
| `breeding_date` | `DATE` | `NOT NULL` |
| `method` | `VARCHAR(30)` | `NOT NULL` (`artificial_insemination`, `natural`) |
| `sire_details` | `VARCHAR(150)` | `NULL` (bull/semen straw ID & breed) |
| `technician_or_vet` | `VARCHAR(120)` | `NULL` |
| `cost` | `NUMERIC(12,2)` | `NOT NULL DEFAULT 0 CHECK (cost >= 0)` |
| `outcome` | `VARCHAR(25)` | `NOT NULL DEFAULT 'pending'` (`pending`, `conceived`, `failed`) |
| `notes` | `TEXT` | `NULL` |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | `NOT NULL` |

**Indexes:** `idx_breeding_animal_date (animal_id, breeding_date DESC)`.

---

### 3.12 `pregnancies` (Table 12)
Explicitly separates estimated dates from vet-confirmed dates and captures calving outcome.

| Column | Type | Constraints / Notes |
|---|---|---|
| `id` | `UUID` | `PK` |
| `farm_id` | `UUID` | `NOT NULL REFERENCES farms(id)` |
| `animal_id` | `UUID` | `NOT NULL REFERENCES animals(id) ON DELETE RESTRICT` |
| `breeding_record_id` | `UUID` | `NULL REFERENCES breeding_records(id) ON DELETE SET NULL` |
| `estimated_calving_date` | `DATE` | `NULL` (system-calculated from breeding date) |
| `is_vet_confirmed` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` |
| `confirmation_date` | `DATE` | `NULL` |
| `confirmed_by_vet` | `VARCHAR(120)` | `NULL` |
| `confirmed_calving_date` | `DATE` | `NULL` (vet-confirmed due date) |
| `status` | `VARCHAR(25)` | `NOT NULL DEFAULT 'suspected'` (`suspected`, `confirmed`, `calved`, `aborted`, `false_alarm`) |
| `actual_calving_date` | `DATE` | `NULL` |
| `calf_gender` | `VARCHAR(15)` | `NULL` (`female`, `male`, `twins`, `unknown`) |
| `calf_animal_id` | `UUID` | `NULL REFERENCES animals(id) ON DELETE SET NULL` |
| `calf_notes` | `TEXT` | `NULL` |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | `NOT NULL` |

**Indexes:** `idx_pregnancies_farm_status (farm_id, status)`, `idx_pregnancies_calving (farm_id, estimated_calving_date, confirmed_calving_date)`.

---

### 3.13 `feed_expenses` (Table 13)
| Column | Type | Constraints / Notes |
|---|---|---|
| `id` | `UUID` | `PK` |
| `farm_id` | `UUID` | `NOT NULL REFERENCES farms(id)` |
| `animal_id` | `UUID` | `NULL REFERENCES animals(id) ON DELETE SET NULL` (NULL = whole-farm feed) |
| `expense_date` | `DATE` | `NOT NULL` |
| `feed_category` | `VARCHAR(30)` | `NOT NULL` (`cattle_feed`, `green_fodder`, `dry_fodder`, `mineral_mix`, `other_feed`) |
| `item_name` | `VARCHAR(120)` | `NOT NULL` |
| `quantity_kg` | `NUMERIC(10,2)` | `NULL CHECK (quantity_kg >= 0)` |
| `unit_price` | `NUMERIC(10,2)` | `NULL CHECK (unit_price >= 0)` |
| `total_cost` | `NUMERIC(12,2)` | `NOT NULL CHECK (total_cost >= 0)` |
| `supplier_name` | `VARCHAR(120)` | `NULL` |
| `notes` | `TEXT` | `NULL` |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | `NOT NULL` |

**Indexes:** `idx_feed_exp_farm_date (farm_id, expense_date DESC)`, `idx_feed_exp_category (farm_id, feed_category)`.

---

### 3.14 `other_expenses` (Table 14)
Canonical table for non-feed expenses (including linked medical/vaccination costs).

| Column | Type | Constraints / Notes |
|---|---|---|
| `id` | `UUID` | `PK` |
| `farm_id` | `UUID` | `NOT NULL REFERENCES farms(id)` |
| `animal_id` | `UUID` | `NULL REFERENCES animals(id) ON DELETE SET NULL` |
| `expense_date` | `DATE` | `NOT NULL` |
| `category` | `VARCHAR(30)` | `NOT NULL` (`medicines`, `veterinary_fees`, `labour`, `electricity`, `equipment`, `transportation`, `other`) |
| `title` | `VARCHAR(150)` | `NOT NULL` |
| `amount` | `NUMERIC(12,2)` | `NOT NULL CHECK (amount >= 0)` |
| `source_type` | `VARCHAR(30)` | `NOT NULL DEFAULT 'manual'` (`manual`, `health_record`, `vaccination`, `breeding`) |
| `source_id` | `UUID` | `NULL` (prevents double-counting linked module costs) |
| `notes` | `TEXT` | `NULL` |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | `NOT NULL` |

**Indexes:** `idx_other_exp_farm_date (farm_id, expense_date DESC)`, `UNIQUE (source_type, source_id) WHERE source_id IS NOT NULL`.

---

### 3.15 `notifications` (Table 15)
| Column | Type | Constraints / Notes |
|---|---|---|
| `id` | `UUID` | `PK` |
| `user_id` | `UUID` | `NOT NULL REFERENCES users(id) ON DELETE CASCADE` |
| `farm_id` | `UUID` | `NULL REFERENCES farms(id) ON DELETE CASCADE` |
| `animal_id` | `UUID` | `NULL REFERENCES animals(id) ON DELETE SET NULL` |
| `category` | `VARCHAR(30)` | `NOT NULL` (`vaccination`, `pregnancy`, `calving`, `health_followup`, `payment_due`, `system`) |
| `notification_key` | `VARCHAR(150)` | `NULL` (deduplication key e.g. `vax:<id>:7d`) |
| `template_key` | `VARCHAR(100)` | `NOT NULL` |
| `template_params` | `JSONB` | `NOT NULL DEFAULT '{}'` |
| `title` | `VARCHAR(200)` | `NOT NULL` |
| `body` | `TEXT` | `NOT NULL` |
| `channel` | `VARCHAR(20)` | `NOT NULL DEFAULT 'in_app'` (`in_app`, `push`, `both`) |
| `is_read` | `BOOLEAN` | `NOT NULL DEFAULT FALSE` |
| `read_at` | `TIMESTAMPTZ` | `NULL` |
| `scheduled_for` | `TIMESTAMPTZ` | `NULL` |
| `sent_at` | `TIMESTAMPTZ` | `NULL` |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | `NOT NULL` |

**Indexes:** `idx_notifications_user_unread (user_id, is_read, created_at DESC)`, `UNIQUE (user_id, notification_key) WHERE notification_key IS NOT NULL`.

---

### 3.16 `subscriptions` (Table 16)
| Column | Type | Constraints / Notes |
|---|---|---|
| `id` | `UUID` | `PK` |
| `user_id` | `UUID` | `NOT NULL REFERENCES users(id) ON DELETE RESTRICT` |
| `plan_code` | `VARCHAR(20)` | `NOT NULL DEFAULT 'free'` (`free`, `premium_monthly`, `premium_yearly`) |
| `status` | `VARCHAR(20)` | `NOT NULL DEFAULT 'active'` (`active`, `expired`, `cancelled`, `pending`) |
| `max_animals` | `INTEGER` | `NOT NULL DEFAULT 15` (Free tier cap; Premium higher/unlimited) |
| `max_farms` | `INTEGER` | `NOT NULL DEFAULT 1` |
| `starts_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` |
| `ends_at` | `TIMESTAMPTZ` | `NULL` |
| `gateway_provider` | `VARCHAR(30)` | `NULL` (`razorpay`, `cashfree`, `manual`) |
| `gateway_subscription_id` | `VARCHAR(120)` | `NULL` |
| `amount_paid` | `NUMERIC(10,2)` | `NOT NULL DEFAULT 0` |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | `NOT NULL` |

**Indexes:** `idx_subscriptions_user_status (user_id, status)`.

---

### 3.17 `advertisements` (Table 17)
| Column | Type | Constraints / Notes |
|---|---|---|
| `id` | `UUID` | `PK` |
| `advertiser_name` | `VARCHAR(150)` | `NOT NULL` |
| `category` | `VARCHAR(40)` | `NOT NULL` (`cattle_feed`, `veterinary_products`, `dairy_equipment`, `animal_care`) |
| `title_gu` | `VARCHAR(160)` | `NOT NULL` |
| `title_hi` | `VARCHAR(160)` | `NOT NULL` |
| `title_en` | `VARCHAR(160)` | `NOT NULL` |
| `body_gu` | `TEXT` | `NULL` |
| `body_hi` | `TEXT` | `NULL` |
| `body_en` | `TEXT` | `NULL` |
| `image_url` | `TEXT` | `NULL` |
| `target_url` | `TEXT` | `NULL` |
| `placement` | `VARCHAR(30)` | `NOT NULL DEFAULT 'dashboard_banner'` |
| `target_states` | `JSONB` | `NOT NULL DEFAULT '[]'` |
| `starts_at` | `TIMESTAMPTZ` | `NOT NULL` |
| `ends_at` | `TIMESTAMPTZ` | `NOT NULL` |
| `is_active` | `BOOLEAN` | `NOT NULL DEFAULT TRUE` |
| `impressions_count` | `INTEGER` | `NOT NULL DEFAULT 0` |
| `clicks_count` | `INTEGER` | `NOT NULL DEFAULT 0` |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | `NOT NULL` |

**Indexes:** `idx_ads_active_window (is_active, placement, starts_at, ends_at)`.

---

### 3.18 Supporting Auth & Push Tables

1. **`user_sessions`:** `id (PK)`, `user_id (FK -> users)`, `refresh_token_hash`, `device_name`, `fcm_token`, `expires_at`, `revoked_at`, `created_at`, `updated_at`.
2. **`otp_verifications`:** `id (PK)`, `user_id (FK -> users, nullable)`, `identifier` (mobile/email), `purpose` (`register`, `login`, `password_reset`), `otp_hash`, `attempts`, `expires_at`, `consumed_at`, `created_at`.
