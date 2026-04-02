from __future__ import annotations

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator, field_validator

from src.schemas.user import (
    PASSWORD_MIN_LENGTH,
    UserRead,
    normalize_auth_identifier,
    normalize_email,
    normalize_user_name_payload,
    validate_login,
    validate_password_strength,
)

class SignInRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    identifier: str = Field(max_length=255)
    user_password: str = Field(min_length=PASSWORD_MIN_LENGTH, max_length=255)

    @field_validator("identifier")
    @classmethod
    def validate_identifier(cls, value: str) -> str:
        return normalize_auth_identifier(value)

    @field_validator("user_password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return validate_password_strength(value)


class SignUpRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str | None = Field(default=None, min_length=3, max_length=302)
    user_login: str = Field(max_length=50)
    user_email: EmailStr
    user_password: str = Field(min_length=PASSWORD_MIN_LENGTH, max_length=255)
    confirm_password: str = Field(min_length=PASSWORD_MIN_LENGTH, max_length=255)

    user_f_name: str | None = None
    user_s_name: str | None = None
    user_m_name: str | None = None

    @field_validator("user_login")
    @classmethod
    def validate_user_login(cls, value: str) -> str:
        return validate_login(value)

    @field_validator("user_email")
    @classmethod
    def normalize_user_email(cls, value: EmailStr) -> str:
        return normalize_email(value)

    @field_validator("user_password", "confirm_password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return validate_password_strength(value)

    @model_validator(mode="after")
    def validate_payload(self) -> "SignUpRequest":
        if self.user_password != self.confirm_password:
            raise ValueError("Passwords do not match.")

        normalized_name_payload = normalize_user_name_payload(
            full_name=self.full_name,
            user_f_name=self.user_f_name,
            user_s_name=self.user_s_name,
            user_m_name=self.user_m_name,
            require_required_parts=True,
        )

        self.full_name = normalized_name_payload["full_name"]
        self.user_f_name = normalized_name_payload["user_f_name"]
        self.user_s_name = normalized_name_payload["user_s_name"]
        self.user_m_name = normalized_name_payload["user_m_name"]
        return self


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class AuthResponse(BaseModel):
    detail: str
    user: UserRead
    tokens: Token


class AuthSessionResponse(BaseModel):
    detail: str
    user: UserRead


class LogoutResponse(BaseModel):
    detail: str
