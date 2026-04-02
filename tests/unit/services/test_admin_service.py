from __future__ import annotations

from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from src.schemas.admin import AdminUserUpdate
from src.services.admin_service import AdminService


@pytest.mark.asyncio
async def test_get_access_context_for_admin_shows_management_flags(session, make_user, make_role, make_permission):
    service = AdminService(session)
    permission = make_permission(
        create_new_role=True,
        update_role=True,
        read_permision_the_role=True,
        update_permision_the_role=True,
        delete_role=True,
        delete_user=True,
        recovery_user=True,
        update_user=True,
        check_user=True,
        create_new_product=True,
        update_product=True,
        delete_product=True,
    )
    admin_role = make_role(role_name="Админ", permission=permission)
    admin_user = make_user(role=admin_role)

    result = service.get_access_context(admin_user)

    assert result.can_manage_products is True
    assert result.can_view_users is True
    assert result.can_manage_users is True
    assert result.can_manage_roles is True
    assert result.role.role_name == "Админ"


@pytest.mark.asyncio
async def test_update_user_changes_role(session, make_user, make_role, make_permission):
    service = AdminService(session)
    actor_role = make_role(
        role_name="Админ",
        permission=make_permission(update_user=True),
    )
    actor = make_user(role=actor_role)

    old_role = make_role(role_name="Пользователь")
    target_user = make_user(role=old_role)
    new_role = make_role(role_name="Менеджер")
    updated_user = make_user(
        role=new_role,
        user_id=target_user.user_id,
        user_login=target_user.user_login,
        user_email=target_user.user_email,
        user_f_name=target_user.user_f_name,
        user_s_name=target_user.user_s_name,
        user_m_name=target_user.user_m_name,
        user_password=target_user.user_password,
        user_is_active=target_user.user_is_active,
        role_id=new_role.role_id,
    )

    service._get_user_with_role = AsyncMock(side_effect=[target_user, updated_user])
    service._get_role = AsyncMock(return_value=new_role)

    result = await service.update_user(
        target_user.user_id,
        AdminUserUpdate(role_id=new_role.role_id),
        actor,
    )

    assert result.role.role_id == new_role.role_id
    session.flush.assert_awaited_once()


@pytest.mark.asyncio
async def test_update_user_raises_403_without_permission(session, make_user, make_role, make_permission):
    service = AdminService(session)
    actor = make_user(role=make_role(permission=make_permission(update_user=False)))
    target_user_id = uuid4()

    with pytest.raises(HTTPException) as exc_info:
        await service.update_user(target_user_id, AdminUserUpdate(role_id=uuid4()), actor)

    assert exc_info.value.status_code == 403
    assert "permission" in exc_info.value.detail.lower()


@pytest.mark.asyncio
async def test_deactivate_user_rejects_self_deactivation(session, make_user, make_role, make_permission):
    service = AdminService(session)
    actor = make_user(role=make_role(permission=make_permission(delete_user=True)))

    with pytest.raises(HTTPException) as exc_info:
        await service.deactivate_user(actor.user_id, actor)

    assert exc_info.value.status_code == 400
    assert "cannot deactivate your own account" in exc_info.value.detail.lower()
