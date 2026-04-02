from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

PRODUCT_NAME_MAX_LENGTH = 255
PRODUCT_DESCRIPTION_MAX_LENGTH = 4000


def clean_product_text(value: str | None) -> str | None:
    if value is None:
        return value

    cleaned_value = value.strip()
    if not cleaned_value:
        raise ValueError("Field cannot be blank.")

    return cleaned_value


class ProductCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name_product: str = Field(min_length=2, max_length=PRODUCT_NAME_MAX_LENGTH)
    desc_product: str = Field(min_length=5, max_length=PRODUCT_DESCRIPTION_MAX_LENGTH)
    price_product: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)

    @field_validator("name_product", "desc_product")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return clean_product_text(value) or ""


class ProductUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name_product: str | None = Field(default=None, min_length=2, max_length=PRODUCT_NAME_MAX_LENGTH)
    desc_product: str | None = Field(default=None, min_length=5, max_length=PRODUCT_DESCRIPTION_MAX_LENGTH)
    price_product: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)

    @field_validator("name_product", "desc_product")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        return clean_product_text(value)


class ProductRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    product_id: UUID
    name_product: str
    desc_product: str
    url_img_product: str | None
    price_product: Decimal | None
    create_at: datetime
    update_at: datetime
