import i18n from "../i18n";

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

export interface UserDto {
  id: string;
  full_name: string;
  mobile_number: string | null;
  email: string | null;
  role: string;
  preferred_language: "gu" | "hi" | "en";
  profile_photo_url: string | null;
  is_mobile_verified: boolean;
  is_email_verified: boolean;
}

export interface FarmDto {
  id: string;
  owner_id: string;
  name: string;
  village_city: string | null;
  district: string | null;
  state: string | null;
  is_default: boolean;
  is_archived: boolean;
}

export interface AuthResponseDto {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: UserDto;
  farms: FarmDto[];
}

export interface AnimalImageDto {
  id: string;
  image_url: string;
  is_primary: boolean;
  uploaded_at: string;
}

export interface AnimalDto {
  id: string;
  farm_id: string;
  animal_code: string;
  ear_tag_number: string | null;
  qr_token: string;
  name: string;
  animal_type: "cow" | "buffalo" | "goat" | "sheep" | "other";
  breed: string | null;
  date_of_birth: string | null;
  gender: "female" | "male";
  weight_kg: string | null;
  purchase_date: string | null;
  purchase_price: string | null;
  status: "active" | "sold" | "deceased";
  notes: string | null;
  is_archived: boolean;
  images: AnimalImageDto[];
}

export interface PaginatedAnimalsDto {
  items: AnimalDto[];
  total: number;
  limit: number;
  offset: number;
}

export interface MilkProductionDto {
  id: string;
  farm_id: string;
  animal_id: string;
  animal_name: string | null;
  animal_code: string | null;
  recorded_date: string;
  session: "morning" | "evening";
  quantity_litres: string;
  fat_percentage: string | null;
  snf_percentage: string | null;
  notes: string | null;
  edited_reason: string | null;
}

export interface MilkReportsDto {
  total_litres: string;
  daily: { date: string; morning_litres: string; evening_litres: string; total_litres: string }[];
  monthly: { month: string; morning_litres: string; evening_litres: string; total_litres: string }[];
  by_animal: { animal_id: string; animal_code: string; animal_name: string; total_litres: string }[];
  month_comparison: {
    current_period_litres: string;
    previous_period_litres: string;
    delta_litres: string;
    delta_percent: string | null;
  };
}

export interface CustomerDto {
  id: string;
  name: string;
  phone: string | null;
  address: string | null;
  customer_type: "household" | "dairy_society" | "shop" | "hotel" | "other";
  default_rate_per_litre: string | null;
  total_billed: string;
  total_paid: string;
  outstanding_balance: string;
}

export interface MilkSaleDto {
  id: string;
  customer_id: string;
  customer_name: string | null;
  sale_date: string;
  session: "morning" | "evening" | "daily";
  quantity_litres: string;
  rate_per_litre: string;
  total_amount: string;
  paid_amount: string;
  payment_status: "pending" | "partial" | "paid";
}

export interface PaymentDto {
  id: string;
  customer_id: string;
  customer_name: string | null;
  milk_sale_id: string | null;
  payment_date: string;
  amount: string;
  payment_method: "cash" | "upi" | "bank_transfer" | "other";
  reference_number: string | null;
}

export interface SalesReportsDto {
  total_litres: string;
  total_billed: string;
  total_collected: string;
  total_outstanding: string;
}

export interface BreedingRecordDto {
  id: string;
  animal_id: string;
  animal_name: string | null;
  animal_code: string | null;
  breeding_date: string;
  method: "artificial_insemination" | "natural";
  sire_details: string | null;
  technician_or_vet: string | null;
  cost: string;
  outcome: "pending" | "conceived" | "failed";
}

export interface PregnancyDto {
  id: string;
  animal_id: string;
  animal_name: string | null;
  animal_code: string | null;
  estimated_calving_date: string | null;
  is_vet_confirmed: boolean;
  confirmation_date: string | null;
  confirmed_by_vet: string | null;
  confirmed_calving_date: string | null;
  effective_calving_date: string | null;
  date_source: "vet_confirmed" | "estimated" | "unset";
  status: "suspected" | "confirmed" | "calved" | "aborted" | "false_alarm";
  actual_calving_date: string | null;
  calf_gender: string | null;
}

export interface VaccinationDto {
  id: string;
  animal_id: string;
  animal_name: string | null;
  animal_code: string | null;
  vaccine_name: string;
  vaccination_date: string;
  next_due_date: string | null;
  administered_by: string | null;
  cost: string;
}

export interface HealthRecordDto {
  id: string;
  animal_id: string;
  animal_name: string | null;
  animal_code: string | null;
  record_date: string;
  disease_or_condition: string;
  symptoms: string | null;
  veterinarian_name: string | null;
  treatment_details: string | null;
  medicine_details: string | null;
  follow_up_date: string | null;
  medical_cost: string;
  recovery_status: "ongoing" | "recovered" | "chronic";
}

export interface FeedExpenseDto {
  id: string;
  animal_id: string | null;
  animal_name: string | null;
  expense_date: string;
  feed_category: "cattle_feed" | "green_fodder" | "dry_fodder" | "mineral_mix" | "other_feed";
  item_name: string;
  quantity_kg: string | null;
  unit_price: string | null;
  total_cost: string;
  supplier_name: string | null;
}

export interface OtherExpenseDto {
  id: string;
  animal_id: string | null;
  animal_name: string | null;
  expense_date: string;
  category:
    | "medicines"
    | "veterinary_fees"
    | "labour"
    | "electricity"
    | "equipment"
    | "transportation"
    | "other";
  title: string;
  amount: string;
  source_type: string;
}

export interface DashboardKpiDto {
  total_animals: number;
  active_animals: number;
  total_milk_litres: string;
  today_milk_litres: string;
  total_milk_sales_litres: string;
  total_billed_income: string;
  total_cash_collected: string;
  outstanding_receivables: string;
  total_feed_expenses: string;
  total_other_expenses: string;
  total_expenses: string;
  net_profit: string;
  net_cash_flow: string;
}

export interface MonthlyProfitLossDto {
  month: string;
  billed_income: string;
  cash_collected: string;
  total_expenses: string;
  net_profit: string;
}

export interface AnimalPerformanceDto {
  animal_id: string;
  animal_code: string;
  animal_name: string;
  total_milk_litres: string;
  allocated_expenses: string;
  cost_per_litre: string | null;
}

export interface DigitalIdCardDto {
  access_level: "public" | "owner";
  animal_id: string;
  animal_code: string;
  ear_tag_number: string | null;
  qr_token: string;
  qr_url: string;
  qr_svg: string;
  name: string;
  animal_type: string;
  breed: string | null;
  date_of_birth: string | null;
  gender: string;
  weight_kg: string | null;
  status: string;
  photo_url: string | null;
  farm_name: string;
  farm_location: string | null;
  owner_name: string;
  owner_mobile: string | null;
  owner_email: string | null;
  purchase_price: string | null;
  health_summary: {
    total_vaccinations: number;
    latest_vaccine_name: string | null;
    next_vaccination_due: string | null;
    total_health_records: number;
    ongoing_conditions: number;
  };
  milk_summary: {
    total_litres: string;
    last_30_days_litres: string;
    total_records: number;
    last_recorded_date: string | null;
  };
  history: {
    category: string;
    event_date: string;
    title: string;
    details: string | null;
    amount: string | null;
  }[];
}

export interface NearbyVetResponseDto {
  status: "ok" | "not_configured" | "upstream_error";
  provider: string;
  message: string;
  setup_instructions: string | null;
  results: {
    name: string;
    address: string | null;
    phone_number: string | null;
    distance_km: number | null;
    latitude: number;
    longitude: number;
    maps_url: string;
    rating: number | null;
  }[];
}

export interface NotificationListDto {
  unread_count: number;
  items: {
    id: string;
    category: string;
    title: string;
    body: string;
    is_read: boolean;
    created_at: string;
  }[];
}

export interface PlanDto {
  plan_code: string;
  name_gu: string;
  name_hi: string;
  name_en: string;
  price_inr: string;
  max_animals: number;
  max_farms: number;
  advanced_analytics: boolean;
  data_export: boolean;
}

export interface SubscriptionMeDto {
  plan_code: string;
  status: string;
  is_premium: boolean;
  max_animals: number;
  animals_used: number;
  max_farms: number;
  farms_used: number;
  can_export_data: boolean;
}

export interface AdDto {
  id: string;
  advertiser_name: string;
  category: string;
  title: string;
  body: string | null;
  target_url: string | null;
}

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(status: number, message: string, code = "API_ERROR") {
    super(message);
    this.status = status;
    this.code = code;
  }
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit & {
    token?: string | null;
    farmId?: string | null;
  } = {},
): Promise<T> {
  const { token, farmId, headers, ...rest } = options;
  const reqHeaders = new Headers(headers);
  reqHeaders.set("Accept-Language", (i18n.language || "gu").split("-")[0]);

  if (!(rest.body instanceof FormData) && !reqHeaders.has("Content-Type")) {
    reqHeaders.set("Content-Type", "application/json");
  }
  if (token) {
    reqHeaders.set("Authorization", `Bearer ${token}`);
  }
  if (farmId) {
    reqHeaders.set("X-Farm-Id", farmId);
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...rest,
    headers: reqHeaders,
  });

  if (response.status === 204) {
    return undefined as T;
  }

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = data?.detail;
    const message =
      (typeof detail === "object" ? detail?.message : detail) ||
      `Request failed (${response.status})`;
    const code = typeof detail === "object" && detail?.code ? detail.code : "API_ERROR";
    throw new ApiError(response.status, message, code);
  }
  return data as T;
}
