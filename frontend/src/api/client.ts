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
