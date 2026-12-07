import re
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, model_validator

from app.core.i18n import SupportedLanguage

MOBILE_RE = re.compile(r"^\+?[1-9]\d{7,14}$")


def normalize_mobile(raw: str | None) -> str | None:
    if raw is None:
        return None
    cleaned = re.sub(r"[\s\-()]", "", raw.strip())
    if not cleaned:
        return None
    if re.fullmatch(r"[6-9]\d{9}", cleaned):
        return f"+91{cleaned}"
    if not MOBILE_RE.fullmatch(cleaned):
        raise ValueError("Invalid mobile number format")
    return cleaned if cleaned.startswith("+") else f"+{cleaned}"


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    mobile_number: str | None = Field(default=None, max_length=20)
    email: EmailStr | None = None
    password: str = Field(min_length=8, max_length=128)
    farm_name: str = Field(default="મારું ડેરી ફાર્મ", min_length=2, max_length=150)
    village_city: str | None = Field(default=None, max_length=100)
    district: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default="Gujarat", max_length=100)
    preferred_language: SupportedLanguage = "gu"

    @model_validator(mode="after")
    def validate_contact(self) -> "RegisterRequest":
        self.mobile_number = normalize_mobile(self.mobile_number)
        if self.email:
            self.email = self.email.strip().lower()
        if not self.mobile_number and not self.email:
            raise ValueError("Either mobile_number or email is required")
        return self


class OtpLoginPayload(BaseModel):
    identifier: str = Field(min_length=3, max_length=255)
    otp_code: str = Field(min_length=6, max_length=6)
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    farm_name: str | None = Field(default=None, min_length=2, max_length=150)
    village_city: str | None = Field(default=None, max_length=100)
    district: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default="Gujarat", max_length=100)
    preferred_language: SupportedLanguage = "gu"


class GoogleAuthPayload(BaseModel):
    id_token: str = Field(min_length=10)
    farm_name: str | None = Field(default=None, min_length=2, max_length=150)
    village_city: str | None = Field(default=None, max_length=100)
    district: str | None = Field(default=None, max_length=100)
    preferred_language: SupportedLanguage = "gu"


class AuthProvidersOut(BaseModel):
    google_enabled: bool
    google_client_id: str | None = None
    otp_delivery_mode: Literal["dev_console", "gateway"]
    sms_enabled: bool = True
    sms_provider: str | None = None


class LoginRequest(BaseModel):
    identifier: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)
    device_name: str | None = Field(default=None, max_length=120)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=16)


class LogoutRequest(BaseModel):
    refresh_token: str = Field(min_length=16)


class OtpRequestPayload(BaseModel):
    identifier: str = Field(min_length=3, max_length=255)
    purpose: Literal["register", "login", "password_reset"] = "password_reset"


class OtpVerifyPayload(BaseModel):
    identifier: str = Field(min_length=3, max_length=255)
    purpose: Literal["register", "login", "password_reset"] = "password_reset"
    otp_code: str = Field(min_length=6, max_length=6)


class ForgotPasswordPayload(BaseModel):
    identifier: str = Field(min_length=3, max_length=255)
    otp_code: str = Field(min_length=6, max_length=6)
    new_password: str = Field(min_length=8, max_length=128)


class UserOut(BaseModel):
    id: uuid.UUID
    full_name: str
    mobile_number: str | None
    email: str | None
    role: str
    preferred_language: SupportedLanguage
    profile_photo_url: str | None
    is_mobile_verified: bool
    is_email_verified: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    mobile_number: str | None = Field(default=None, max_length=20)
    email: EmailStr | None = None
    preferred_language: SupportedLanguage | None = None

    @model_validator(mode="after")
    def clean_fields(self) -> "UserUpdate":
        if self.mobile_number is not None:
            self.mobile_number = normalize_mobile(self.mobile_number)
        if self.email is not None:
            self.email = self.email.strip().lower()
        return self


class FarmCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    registration_number: str | None = Field(default=None, max_length=80)
    address_line: str | None = None
    village_city: str | None = Field(default=None, max_length=100)
    district: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default="Gujarat", max_length=100)
    pincode: str | None = Field(default=None, max_length=10)
    latitude: Decimal | None = Field(default=None, ge=-90, le=90)
    longitude: Decimal | None = Field(default=None, ge=-180, le=180)
    is_default: bool = False


class FarmUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    registration_number: str | None = Field(default=None, max_length=80)
    address_line: str | None = None
    village_city: str | None = Field(default=None, max_length=100)
    district: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    pincode: str | None = Field(default=None, max_length=10)
    latitude: Decimal | None = Field(default=None, ge=-90, le=90)
    longitude: Decimal | None = Field(default=None, ge=-180, le=180)
    is_default: bool | None = None


class FarmOut(BaseModel):
    id: uuid.UUID
    owner_id: uuid.UUID
    name: str
    registration_number: str | None
    address_line: str | None
    village_city: str | None
    district: str | None
    state: str | None
    pincode: str | None
    latitude: Decimal | None
    longitude: Decimal | None
    is_default: bool
    is_archived: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class AuthTokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut
    farms: list[FarmOut]


class OtpRequestResponse(BaseModel):
    sent: bool
    expires_in_seconds: int
    delivery_mode: str
    dev_otp: str | None = None
