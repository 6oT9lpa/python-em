from uuid import UUID

from pydantic import BaseModel, ConfigDict


class PermissionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    role_id: UUID
    create_new_role: bool
    update_role: bool
    read_permision_the_role: bool
    update_permision_the_role: bool
    delete_role: bool
    delete_user: bool
    recovery_user: bool
    update_user: bool
    check_user: bool
    create_new_product: bool
    update_product: bool
    delete_product: bool


class PermissionUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    create_new_role: bool
    update_role: bool
    read_permision_the_role: bool
    update_permision_the_role: bool
    delete_role: bool
    delete_user: bool
    recovery_user: bool
    update_user: bool
    check_user: bool
    create_new_product: bool
    update_product: bool
    delete_product: bool
