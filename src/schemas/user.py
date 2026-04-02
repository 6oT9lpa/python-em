from __future__ import annotations

import re
from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, TypeAdapter, computed_field, model_validator, field_validator

from src.schemas.role import RoleSummary

LOGIN_MAX_LENGTH = 50
NAME_MAX_LENGTH = 100
PASSWORD_MIN_LENGTH = 8
FULL_NAME_MIN_PARTS = 2
FULL_NAME_MAX_PARTS = 3

LOGIN_PATTERN = r"^[A-Za-z]+$"
NAME_PART_PATTERN = re.compile(
    r"^[A-Za-z\u0410-\u042F\u0430-\u044F\u0401\u0451]+(?:[-'][A-Za-z\u0410-\u042F\u0430-\u044F\u0401\u0451]+)*$"
)

email_adapter = TypeAdapter(EmailStr)


def clean_non_empty(value: Any) -> str | None:
    if value is None:
        return None

    cleaned_value = str(value).strip()
    if not cleaned_value:
        return None

    return cleaned_value


def normalize_email(value: EmailStr | str) -> str:
    normalized_value = clean_non_empty(value)
    if normalized_value is None:
        raise ValueError("Email is required.")

    return str(email_adapter.validate_python(normalized_value)).lower()


def normalize_login(value: str) -> str:
    normalized_value = clean_non_empty(value)
    if normalized_value is None:
        raise ValueError("Login is required.")

    return normalized_value.lower()


def validate_login(value: str) -> str:
    normalized_value = normalize_login(value)

    if len(normalized_value) > LOGIN_MAX_LENGTH:
        raise ValueError(f"Login must be at most {LOGIN_MAX_LENGTH} characters long.")

    if not re.fullmatch(LOGIN_PATTERN, normalized_value):
        raise ValueError("Login must contain Latin letters only.")

    return normalized_value


def validate_password_strength(value: str) -> str:
    normalized_value = clean_non_empty(value)
    if normalized_value is None:
        raise ValueError("Password is required.")

    if len(normalized_value) < PASSWORD_MIN_LENGTH:
        raise ValueError(f"Password must be at least {PASSWORD_MIN_LENGTH} characters long.")

    return normalized_value


def normalize_name_part(value: str | None, *, field_name: str, required: bool) -> str | None:
    normalized_value = clean_non_empty(value)
    if normalized_value is None:
        if required:
            raise ValueError(f"{field_name} is required.")
        return None

    if len(normalized_value) > NAME_MAX_LENGTH:
        raise ValueError(f"{field_name} must be at most {NAME_MAX_LENGTH} characters long.")

    if not NAME_PART_PATTERN.fullmatch(normalized_value):
        raise ValueError(f"{field_name} must contain Cyrillic or Latin letters only.")

    return normalized_value.title()


def normalize_full_name(value: str) -> str:
    normalized_value = clean_non_empty(value)
    if normalized_value is None:
        raise ValueError("Full name is required.")

    normalized_parts = [part for part in re.split(r"\s+", normalized_value) if part]
    if len(normalized_parts) < FULL_NAME_MIN_PARTS:
        raise ValueError("Full name must include first name and last name.")
    if len(normalized_parts) > FULL_NAME_MAX_PARTS:
        raise ValueError("Full name may contain first name, last name, and optional middle name only.")

    first_name = normalize_name_part(normalized_parts[0], field_name="First name", required=True)
    last_name = normalize_name_part(normalized_parts[1], field_name="Last name", required=True)
    middle_name = None
    if len(normalized_parts) == FULL_NAME_MAX_PARTS:
        middle_name = normalize_name_part(normalized_parts[2], field_name="Middle name", required=False)

    return " ".join(part for part in (first_name, last_name, middle_name) if part is not None)


def normalize_auth_identifier(value: str) -> str:
    normalized_value = clean_non_empty(value)
    if normalized_value is None:
        raise ValueError("Login or email is required.")

    if "@" in normalized_value:
        return normalize_email(normalized_value)

    return validate_login(normalized_value)


def normalize_user_name_payload(
    *,
    full_name: str | None,
    user_f_name: str | None,
    user_s_name: str | None,
    user_m_name: str | None,
    require_required_parts: bool,
) -> dict[str, str | None]:
    if full_name is not None:
        normalized_full_name = normalize_full_name(full_name)
        full_name_parts = normalized_full_name.split(" ")
        normalized_first_name = full_name_parts[0]
        normalized_last_name = full_name_parts[1]
        normalized_middle_name = full_name_parts[2] if len(full_name_parts) == FULL_NAME_MAX_PARTS else None
    else:
        normalized_first_name = normalize_name_part(user_f_name, field_name="First name", required=require_required_parts)
        normalized_last_name = normalize_name_part(user_s_name, field_name="Last name", required=require_required_parts)
        normalized_middle_name = normalize_name_part(user_m_name, field_name="Middle name", required=False)

        if normalized_first_name is None and normalized_last_name is None and normalized_middle_name is None:
            return {
                "full_name": None,
                "user_f_name": None,
                "user_s_name": None,
                "user_m_name": None,
            }

        if normalized_first_name is None or normalized_last_name is None:
            raise ValueError("First name and last name must be provided together.")

        normalized_full_name = " ".join(
            part for part in (normalized_first_name, normalized_last_name, normalized_middle_name) if part is not None
        )

    return {
        "full_name": normalized_full_name,
        "user_f_name": normalized_first_name,
        "user_s_name": normalized_last_name,
        "user_m_name": normalized_middle_name,
    }


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID
    user_login: str
    user_f_name: str
    user_s_name: str
    user_m_name: str | None
    user_email: EmailStr
    user_is_active: bool
    role: RoleSummary
    create_at: datetime
    update_at: datetime

    @computed_field(return_type=str)
    @property
    def full_name(self) -> str:
        return " ".join(
            part for part in (self.user_f_name, self.user_s_name, self.user_m_name) if part is not None and part != ""
        )

class UserResponse(BaseModel):
    detail: str
    user: UserRead


class UserDeleteResponse(BaseModel):
    detail: str


class UserProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str | None = Field(default=None, min_length=3, max_length=302)
    user_login: str | None = Field(default=None, max_length=LOGIN_MAX_LENGTH)
    user_email: EmailStr | None = None
    user_password: str | None = Field(default=None, min_length=PASSWORD_MIN_LENGTH, max_length=255)
    confirm_password: str | None = Field(default=None, min_length=PASSWORD_MIN_LENGTH, max_length=255)

    user_f_name: str | None = None
    user_s_name: str | None = None
    user_m_name: str | None = None

    @field_validator("user_login")
    @classmethod
    def validate_user_login(cls, value: str | None) -> str | None:
        if value is None:
            return value

        return validate_login(value)

    @field_validator("user_email")
    @classmethod
    def normalize_user_email(cls, value: EmailStr | None) -> str | None:
        if value is None:
            return value

        return normalize_email(value)

    @field_validator("user_password", "confirm_password")
    @classmethod
    def validate_password(cls, value: str | None) -> str | None:
        if value is None:
            return value

        return validate_password_strength(value)

    @model_validator(mode="after")
    def validate_payload(self) -> "UserProfileUpdate":
        normalized_name_payload = normalize_user_name_payload(
            full_name=self.full_name,
            user_f_name=self.user_f_name,
            user_s_name=self.user_s_name,
            user_m_name=self.user_m_name,
            require_required_parts=False,
        )

        self.full_name = normalized_name_payload["full_name"]
        self.user_f_name = normalized_name_payload["user_f_name"]
        self.user_s_name = normalized_name_payload["user_s_name"]
        self.user_m_name = normalized_name_payload["user_m_name"]

        password_values = (self.user_password, self.confirm_password)
        if any(value is not None for value in password_values):
            if any(value is None for value in password_values):
                raise ValueError("Both password fields must be provided together.")
            if self.user_password != self.confirm_password:
                raise ValueError("Passwords do not match.")

        return self
