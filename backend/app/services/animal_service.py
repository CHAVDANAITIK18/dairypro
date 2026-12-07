import io
import uuid
from pathlib import Path

from fastapi import UploadFile, status
from PIL import Image, UnidentifiedImageError
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.core.exceptions import AppError, not_found_error
from app.core.i18n import SupportedLanguage
from app.models.animal import Animal, AnimalImage
from app.models.auth import Farm
from app.schemas.animal import AnimalCreate, AnimalUpdate, PaginatedAnimals
from app.services.auth_service import get_active_subscription

ALLOWED_IMAGE_FORMATS = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}


def _generate_animal_code(db: Session, farm_id: uuid.UUID) -> str:
    count = db.scalar(select(func.count(Animal.id)).where(Animal.farm_id == farm_id)) or 0
    seq = count + 1
    while True:
        candidate = f"DP-{seq:04d}"
        exists = db.scalars(
            select(Animal.id).where(Animal.farm_id == farm_id, Animal.animal_code == candidate)
        ).first()
        if not exists:
            return candidate
        seq += 1


def list_animals(
    db: Session,
    farm: Farm,
    q: str | None = None,
    animal_type: str | None = None,
    breed: str | None = None,
    animal_status: str | None = None,
    include_archived: bool = False,
    limit: int = 20,
    offset: int = 0,
) -> PaginatedAnimals:
    stmt = select(Animal).options(selectinload(Animal.images)).where(Animal.farm_id == farm.id)
    count_stmt = select(func.count(Animal.id)).where(Animal.farm_id == farm.id)

    if not include_archived:
        stmt = stmt.where(Animal.is_archived.is_(False))
        count_stmt = count_stmt.where(Animal.is_archived.is_(False))
    if animal_type:
        stmt = stmt.where(Animal.animal_type == animal_type)
        count_stmt = count_stmt.where(Animal.animal_type == animal_type)
    if breed:
        stmt = stmt.where(Animal.breed.ilike(f"%{breed.strip()}%"))
        count_stmt = count_stmt.where(Animal.breed.ilike(f"%{breed.strip()}%"))
    if animal_status:
        stmt = stmt.where(Animal.status == animal_status)
        count_stmt = count_stmt.where(Animal.status == animal_status)
    if q:
        pattern = f"%{q.strip()}%"
        search_filter = or_(
            Animal.name.ilike(pattern),
            Animal.animal_code.ilike(pattern),
            Animal.ear_tag_number.ilike(pattern),
            Animal.breed.ilike(pattern),
        )
        stmt = stmt.where(search_filter)
        count_stmt = count_stmt.where(search_filter)

    total = db.scalar(count_stmt) or 0
    items = list(db.scalars(stmt.order_by(Animal.created_at.desc()).limit(limit).offset(offset)).all())
    return PaginatedAnimals(items=items, total=total, limit=limit, offset=offset)


def get_animal_in_farm(
    db: Session,
    farm: Farm,
    animal_id: uuid.UUID,
    lang: SupportedLanguage,
) -> Animal:
    animal = db.scalars(
        select(Animal)
        .options(selectinload(Animal.images))
        .where(Animal.id == animal_id, Animal.farm_id == farm.id)
    ).first()
    if not animal:
        raise not_found_error(lang)
    return animal


def create_animal(
    db: Session,
    farm: Farm,
    payload: AnimalCreate,
    lang: SupportedLanguage,
) -> Animal:
    sub = get_active_subscription(db, farm.owner_id)
    max_animals = sub.max_animals if sub else 15
    active_count = (
        db.scalar(
            select(func.count(Animal.id)).where(
                Animal.farm_id == farm.id,
                Animal.is_archived.is_(False),
            )
        )
        or 0
    )
    if active_count >= max_animals:
        raise AppError(status.HTTP_403_FORBIDDEN, "PLAN_LIMIT_REACHED", "plan_limit_reached", lang)

    code = payload.animal_code.strip() if payload.animal_code else _generate_animal_code(db, farm.id)
    if db.scalars(select(Animal.id).where(Animal.farm_id == farm.id, Animal.animal_code == code)).first():
        raise AppError(status.HTTP_409_CONFLICT, "DUPLICATE_ANIMAL_CODE", "duplicate_animal_code", lang)

    ear_tag = payload.ear_tag_number.strip() if payload.ear_tag_number else None
    if (
        ear_tag
        and db.scalars(
            select(Animal.id).where(Animal.farm_id == farm.id, Animal.ear_tag_number == ear_tag)
        ).first()
    ):
        raise AppError(status.HTTP_409_CONFLICT, "DUPLICATE_EAR_TAG", "duplicate_ear_tag", lang)

    animal = Animal(
        farm_id=farm.id,
        animal_code=code,
        ear_tag_number=ear_tag,
        name=payload.name.strip(),
        animal_type=payload.animal_type,
        breed=payload.breed.strip() if payload.breed else None,
        date_of_birth=payload.date_of_birth,
        gender=payload.gender,
        weight_kg=payload.weight_kg,
        purchase_date=payload.purchase_date,
        purchase_price=payload.purchase_price,
        status=payload.status,
        notes=payload.notes,
    )
    db.add(animal)
    db.commit()
    return get_animal_in_farm(db, farm, animal.id, lang)


def update_animal(
    db: Session,
    farm: Farm,
    animal_id: uuid.UUID,
    payload: AnimalUpdate,
    lang: SupportedLanguage,
) -> Animal:
    animal = get_animal_in_farm(db, farm, animal_id, lang)
    data = payload.model_dump(exclude_unset=True)

    if "ear_tag_number" in data:
        ear_tag = data["ear_tag_number"].strip() if data["ear_tag_number"] else None
        if (
            ear_tag
            and db.scalars(
                select(Animal.id).where(
                    Animal.farm_id == farm.id,
                    Animal.ear_tag_number == ear_tag,
                    Animal.id != animal.id,
                )
            ).first()
        ):
            raise AppError(status.HTTP_409_CONFLICT, "DUPLICATE_EAR_TAG", "duplicate_ear_tag", lang)
        data["ear_tag_number"] = ear_tag

    for key, value in data.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(animal, key, value)

    db.commit()
    return get_animal_in_farm(db, farm, animal.id, lang)


def archive_animal(
    db: Session,
    farm: Farm,
    animal_id: uuid.UUID,
    lang: SupportedLanguage,
) -> Animal:
    """Archive animal rather than hard deleting so production/health history is preserved."""
    animal = get_animal_in_farm(db, farm, animal_id, lang)
    animal.is_archived = True
    db.commit()
    return get_animal_in_farm(db, farm, animal.id, lang)


def validate_and_extract_image_ext(content: bytes, lang: SupportedLanguage) -> str:
    """Validate byte size and actual image signature using Pillow."""
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if not content or len(content) > max_bytes:
        raise AppError(status.HTTP_400_BAD_REQUEST, "INVALID_IMAGE", "invalid_image", lang)

    try:
        with Image.open(io.BytesIO(content)) as img:
            img_format = (img.format or "").upper()
            img.verify()
    except (UnidentifiedImageError, OSError, SyntaxError) as exc:
        raise AppError(status.HTTP_400_BAD_REQUEST, "INVALID_IMAGE", "invalid_image", lang) from exc

    ext = ALLOWED_IMAGE_FORMATS.get(img_format)
    if not ext:
        raise AppError(status.HTTP_400_BAD_REQUEST, "INVALID_IMAGE", "invalid_image", lang)
    return ext


async def upload_animal_image(
    db: Session,
    farm: Farm,
    animal_id: uuid.UUID,
    file: UploadFile,
    is_primary: bool,
    lang: SupportedLanguage,
) -> AnimalImage:
    animal = get_animal_in_farm(db, farm, animal_id, lang)
    raw_bytes = await file.read()
    ext = validate_and_extract_image_ext(raw_bytes, lang)

    rel_dir = Path("animals") / str(farm.id) / str(animal.id)
    target_dir = settings.upload_path / rel_dir
    target_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4()}.{ext}"
    target_file = target_dir / filename
    target_file.write_bytes(raw_bytes)

    if is_primary or not animal.images:
        for existing in animal.images:
            existing.is_primary = False
        is_primary = True

    image_record = AnimalImage(
        farm_id=farm.id,
        animal_id=animal.id,
        image_url=f"/uploads/{rel_dir.as_posix()}/{filename}",
        is_primary=is_primary,
    )
    db.add(image_record)
    db.commit()
    db.refresh(image_record)
    return image_record


def delete_animal_image(
    db: Session,
    farm: Farm,
    animal_id: uuid.UUID,
    image_id: uuid.UUID,
    lang: SupportedLanguage,
) -> None:
    animal = get_animal_in_farm(db, farm, animal_id, lang)
    img = db.scalars(
        select(AnimalImage).where(
            AnimalImage.id == image_id,
            AnimalImage.animal_id == animal.id,
            AnimalImage.farm_id == farm.id,
        )
    ).first()
    if not img:
        raise not_found_error(lang)

    rel_path = img.image_url.removeprefix("/uploads/").lstrip("/")
    file_path = settings.upload_path / rel_path
    if file_path.exists() and file_path.is_file():
        file_path.unlink()

    db.delete(img)
    db.commit()
