from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from src.constants import DEFAULT_USER_ROLE_ID, SYSTEM_ROLE_IDS
from src.schemas.permission import PermissionRead, PermissionUpdate
from src.schemas.product import ProductRead
from src.schemas.role import ROLE_NAME_MAX_LENGTH, RoleSummary, normalize_role_name
from src.schemas.user import (
    LOGIN_MAX_LENGTH,
    UserRead,
    normalize_email,
    normalize_user_name_payload,
    validate_login,
)


class AdminAccessResponse(BaseModel):
    role: RoleSummary
    permission: PermissionRead
    can_manage_products: bool
    can_view_users: bool
    can_manage_users: bool
    can_manage_roles: bool


class ProductListResponse(BaseModel):
    products: list[ProductRead]


class ProductResponse(BaseModel):
    detail: str
    product: ProductRead


class DetailResponse(BaseModel):
    detail: str


class AdminUsersResponse(BaseModel):
    users: list[UserRead]


class AdminUserResponse(BaseModel):
    detail: str
    user: UserRead


class AdminUserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str | None = Field(default=None, min_length=3, max_length=302)
    user_login: str | None = Field(default=None, max_length=LOGIN_MAX_LENGTH)
    user_email: EmailStr | None = None

    user_f_name: str | None = None
    user_s_name: str | None = None
    user_m_name: str | None = None
    role_id: UUID | None = None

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

    @model_validator(mode="after")
    def validate_payload(self) -> "AdminUserUpdate":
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
        return self


class RoleCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role_name: str = Field(min_length=2, max_length=ROLE_NAME_MAX_LENGTH)
    permission: PermissionUpdate

    @field_validator("role_name")
    @classmethod
    def validate_role_name(cls, value: str) -> str:
        return normalize_role_name(value)


class RoleRenameRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role_name: str = Field(min_length=2, max_length=ROLE_NAME_MAX_LENGTH)

    @field_validator("role_name")
    @classmethod
    def validate_role_name(cls, value: str) -> str:
        return normalize_role_name(value)


class RolePermissionsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    permission: PermissionUpdate


class AdminRoleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    role_id: UUID
    role_name: str
    permission: PermissionRead
    users_count: int
    is_system: bool
    is_default: bool

    @classmethod
    def from_role(cls, role, *, users_count: int) -> "AdminRoleRead":
        return cls(
            role_id=role.role_id,
            role_name=role.role_name,
            permission=PermissionRead.model_validate(role.permission),
            users_count=users_count,
            is_system=role.role_id in SYSTEM_ROLE_IDS,
            is_default=role.role_id == DEFAULT_USER_ROLE_ID,
        )


class AdminRolesResponse(BaseModel):
    roles: list[AdminRoleRead]


class AdminRoleResponse(BaseModel):
    detail: str
    role: AdminRoleRead
