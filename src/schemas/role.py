from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from src.schemas.permission import PermissionRead

ROLE_NAME_MAX_LENGTH = 100


def normalize_role_name(value: str) -> str:
    normalized_value = str(value).strip()
    if not normalized_value:
        raise ValueError("Role name is required.")
    if len(normalized_value) > ROLE_NAME_MAX_LENGTH:
        raise ValueError(f"Role name must be at most {ROLE_NAME_MAX_LENGTH} characters long.")
    return normalized_value


class RoleSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    role_id: UUID
    role_name: str


class RoleRead(RoleSummary):
    create_at: datetime
    update_at: datetime
    permission: PermissionRead
