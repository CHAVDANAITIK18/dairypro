import io
import uuid
from datetime import timedelta

import jwt
import pytest
from PIL import Image

from app.core.exceptions import AppError
from app.core.security import (
    create_access_token,
    decode_access_token,
    generate_otp_code,
    hash_password,
    hash_token,
    verify_password,
)
from app.schemas.auth import RegisterRequest, normalize_mobile
from app.services.animal_service import validate_and_extract_image_ext


def test_argon2_password_hashing_and_verification() -> None:
    hashed = hash_password("DairyPro@2026")
    assert hashed != "DairyPro@2026"
    assert verify_password("DairyPro@2026", hashed) is True
    assert verify_password("WrongPassword", hashed) is False


def test_jwt_create_decode_and_reject_tampered() -> None:
    user_id = uuid.uuid4()
    token = create_access_token(user_id, role="farmer")
    payload = decode_access_token(token)
    assert payload["sub"] == str(user_id)
    assert payload["role"] == "farmer"

    expired = create_access_token(user_id, role="farmer", expires_delta=timedelta(seconds=-5))
    with pytest.raises(jwt.PyJWTError):
        decode_access_token(expired)


def test_otp_and_token_hashing() -> None:
    otp = generate_otp_code()
    assert len(otp) == 6
    assert otp.isdigit()
    assert hash_token(otp) == hash_token(otp)
    assert hash_token(otp) != otp


def test_indian_mobile_normalization_and_register_validation() -> None:
    assert normalize_mobile("9876543210") == "+919876543210"
    assert normalize_mobile("+91 98765-43210") == "+919876543210"
    with pytest.raises(ValueError):
        normalize_mobile("123")

    req = RegisterRequest(
        full_name="Ramesh Patel",
        mobile_number="9876543210",
        password="Password123",
    )
    assert req.mobile_number == "+919876543210"
    assert req.preferred_language == "gu"


def test_animal_image_signature_validation() -> None:
    buf = io.BytesIO()
    Image.new("RGB", (10, 10), color="green").save(buf, format="PNG")
    assert validate_and_extract_image_ext(buf.getvalue(), "gu") == "png"

    with pytest.raises(AppError):
        validate_and_extract_image_ext(b"not-a-real-image", "en")

    with pytest.raises(AppError):
        validate_and_extract_image_ext(b"", "gu")
