from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from fastapi import HTTPException

from src.schemas.user import UserProfileUpdate
from src.services.user_service import UserService


@pytest.mark.asyncio
async def test_update_user_data_updates_email(session, make_user):
    service = UserService(session)
    current_user = make_user(user_email="old@example.com")
    updated_user = make_user(
        role=current_user.role,
        user_id=current_user.user_id,
        user_login=current_user.user_login,
        user_f_name=current_user.user_f_name,
        user_s_name=current_user.user_s_name,
        user_m_name=current_user.user_m_name,
        user_email="new@example.com",
        user_password=current_user.user_password,
        user_is_active=True,
    )

    service._get_user_from_access_token = AsyncMock(return_value=current_user)
    service._ensure_unique_value = AsyncMock()
    service._get_user_with_role = AsyncMock(return_value=updated_user)

    result = await service.update_user_data(
        UserProfileUpdate(user_email="new@example.com"),
        "access-token",
    )

    assert result.user_email == "new@example.com"
    service._ensure_unique_value.assert_awaited_once()
    session.flush.assert_awaited_once()


@pytest.mark.asyncio
async def test_update_user_data_rejects_same_email(session, make_user):
    service = UserService(session)
    current_user = make_user(user_email="same@example.com")
    service._get_user_from_access_token = AsyncMock(return_value=current_user)

    with pytest.raises(HTTPException) as exc_info:
        await service.update_user_data(
            UserProfileUpdate(user_email="same@example.com"),
            "access-token",
        )

    assert exc_info.value.status_code == 400
    assert "different from the current email" in exc_info.value.detail


@pytest.mark.asyncio
async def test_update_user_data_rejects_same_password(session, make_user):
    service = UserService(session)
    current_user = make_user(user_password="hashed-password")
    service._get_user_from_access_token = AsyncMock(return_value=current_user)

    with patch("src.services.user_service.verify_password", return_value=True):
        with pytest.raises(HTTPException) as exc_info:
            await service.update_user_data(
                UserProfileUpdate(
                    user_password="secret123",
                    confirm_password="secret123",
                ),
                "access-token",
            )

    assert exc_info.value.status_code == 400
    assert "different from the current password" in exc_info.value.detail


@pytest.mark.asyncio
async def test_update_user_data_rejects_when_no_changes_provided(session, make_user):
    service = UserService(session)
    current_user = make_user(user_m_name=None)
    service._get_user_from_access_token = AsyncMock(return_value=current_user)

    with pytest.raises(HTTPException) as exc_info:
        await service.update_user_data(UserProfileUpdate(), "access-token")

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == "No changes were provided."


@pytest.mark.asyncio
async def test_delete_own_account_deactivates_user(session, make_user):
    service = UserService(session)
    current_user = make_user(user_is_active=True)
    service._get_user_from_access_token = AsyncMock(return_value=current_user)

    await service.delete_own_account("access-token")

    assert current_user.user_is_active is False
    session.flush.assert_awaited_once()
