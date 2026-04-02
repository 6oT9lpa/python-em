from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, UploadFile, status

from src.models.user import User
from src.schemas.admin import (
    AdminAccessResponse,
    AdminRoleResponse,
    AdminRolesResponse,
    AdminUserResponse,
    AdminUserUpdate,
    AdminUsersResponse,
    DetailResponse,
    ProductResponse,
    RoleCreateRequest,
    RolePermissionsRequest,
    RoleRenameRequest,
)
from src.schemas.product import ProductCreate, ProductUpdate
from src.services.admin_service import AdminService, get_admin_service
from src.services.security import get_current_user

router = APIRouter()


def _build_product_payload(
    *,
    name_product: str | None,
    desc_product: str | None,
    price_product: str | None,
) -> dict[str, str]:
    payload: dict[str, str] = {}
    if name_product is not None:
        payload["name_product"] = name_product
    if desc_product is not None:
        payload["desc_product"] = desc_product
    if price_product not in (None, ""):
        payload["price_product"] = price_product
    return payload

@router.get("/access", response_model=AdminAccessResponse)
async def admin_access(
    current_user: User = Depends(get_current_user),
    admin_service: AdminService = Depends(get_admin_service),
) -> AdminAccessResponse:
    return admin_service.get_access_context(current_user)


@router.post("/products", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
async def create_product(
    name_product: str = Form(...),
    desc_product: str = Form(...),
    price_product: str | None = Form(default=None),
    image: UploadFile | None = File(default=None),
    current_user: User = Depends(get_current_user),
    admin_service: AdminService = Depends(get_admin_service),
) -> ProductResponse:
    payload = ProductCreate.model_validate(
        _build_product_payload(
            name_product=name_product,
            desc_product=desc_product,
            price_product=price_product,
        )
    )
    product = await admin_service.create_product(payload, image, current_user)
    return ProductResponse(detail="Product created successfully.", product=product)


@router.patch("/products/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: UUID,
    name_product: str | None = Form(default=None),
    desc_product: str | None = Form(default=None),
    price_product: str | None = Form(default=None),
    image: UploadFile | None = File(default=None),
    current_user: User = Depends(get_current_user),
    admin_service: AdminService = Depends(get_admin_service),
) -> ProductResponse:
    payload = ProductUpdate.model_validate(
        _build_product_payload(
            name_product=name_product,
            desc_product=desc_product,
            price_product=price_product,
        )
    )
    product = await admin_service.update_product(product_id, payload, image, current_user)
    return ProductResponse(detail="Product updated successfully.", product=product)


@router.delete("/products/{product_id}", response_model=DetailResponse)
async def delete_product(
    product_id: UUID,
    current_user: User = Depends(get_current_user),
    admin_service: AdminService = Depends(get_admin_service),
) -> DetailResponse:
    await admin_service.delete_product(product_id, current_user)
    return DetailResponse(detail="Product deleted successfully.")


@router.get("/users", response_model=AdminUsersResponse)
async def list_users(
    current_user: User = Depends(get_current_user),
    admin_service: AdminService = Depends(get_admin_service),
) -> AdminUsersResponse:
    return AdminUsersResponse(users=await admin_service.list_users(current_user))


@router.patch("/users/{user_id}", response_model=AdminUserResponse)
async def update_user(
    user_id: UUID,
    data: AdminUserUpdate,
    current_user: User = Depends(get_current_user),
    admin_service: AdminService = Depends(get_admin_service),
) -> AdminUserResponse:
    user = await admin_service.update_user(user_id, data, current_user)
    return AdminUserResponse(detail="User updated successfully.", user=user)


@router.delete("/users/{user_id}", response_model=AdminUserResponse)
async def deactivate_user(
    user_id: UUID,
    current_user: User = Depends(get_current_user),
    admin_service: AdminService = Depends(get_admin_service),
) -> AdminUserResponse:
    user = await admin_service.deactivate_user(user_id, current_user)
    return AdminUserResponse(detail="User deactivated successfully.", user=user)


@router.post("/users/{user_id}/restore", response_model=AdminUserResponse)
async def restore_user(
    user_id: UUID,
    current_user: User = Depends(get_current_user),
    admin_service: AdminService = Depends(get_admin_service),
) -> AdminUserResponse:
    user = await admin_service.restore_user(user_id, current_user)
    return AdminUserResponse(detail="User restored successfully.", user=user)


@router.get("/roles", response_model=AdminRolesResponse)
async def list_roles(
    current_user: User = Depends(get_current_user),
    admin_service: AdminService = Depends(get_admin_service),
) -> AdminRolesResponse:
    return AdminRolesResponse(roles=await admin_service.list_roles(current_user))


@router.post("/roles", response_model=AdminRoleResponse, status_code=status.HTTP_201_CREATED)
async def create_role(
    data: RoleCreateRequest,
    current_user: User = Depends(get_current_user),
    admin_service: AdminService = Depends(get_admin_service),
) -> AdminRoleResponse:
    role = await admin_service.create_role(data, current_user)
    return AdminRoleResponse(detail="Role created successfully.", role=role)


@router.patch("/roles/{role_id}", response_model=AdminRoleResponse)
async def rename_role(
    role_id: UUID,
    data: RoleRenameRequest,
    current_user: User = Depends(get_current_user),
    admin_service: AdminService = Depends(get_admin_service),
) -> AdminRoleResponse:
    role = await admin_service.rename_role(role_id, data.role_name, current_user)
    return AdminRoleResponse(detail="Role renamed successfully.", role=role)


@router.patch("/roles/{role_id}/permissions", response_model=AdminRoleResponse)
async def update_role_permissions(
    role_id: UUID,
    data: RolePermissionsRequest,
    current_user: User = Depends(get_current_user),
    admin_service: AdminService = Depends(get_admin_service),
) -> AdminRoleResponse:
    role = await admin_service.update_role_permissions(role_id, data.permission, current_user)
    return AdminRoleResponse(detail="Role permissions updated successfully.", role=role)


@router.delete("/roles/{role_id}", response_model=DetailResponse)
async def delete_role(
    role_id: UUID,
    current_user: User = Depends(get_current_user),
    admin_service: AdminService = Depends(get_admin_service),
) -> DetailResponse:
    await admin_service.delete_role(role_id, current_user)
    return DetailResponse(detail="Role deleted successfully.")
