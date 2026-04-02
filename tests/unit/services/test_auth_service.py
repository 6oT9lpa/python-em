from __future__ import annotations

from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

import pytest
from fastapi import HTTPException

from src.schemas.auth import SignInRequest, SignUpRequest
from src.services.auth_service import AuthService


@pytest.mark.asyncio
async def test_sign_in_success(session, make_user, result_factory):
    service = AuthService(session)
    user = make_user(user_password="hashed-password")
    session.execute.return_value = result_factory(scalar=user)
    expected_response = object()
    service._build_auth_response = Mock(return_value=expected_response)

    with patch("src.services.auth_service.verify_password", return_value=True) as verify_password_mock:
        result = await service.sign_in(
            SignInRequest(identifier=user.user_login, user_password="secret123")
        )

    assert result is expected_response
    verify_password_mock.assert_called_once_with("secret123", "hashed-password")
    service._build_auth_response.assert_called_once_with(user, detail="Login successful.")


@pytest.mark.asyncio
async def test_sign_in_raises_401_for_invalid_password(session, make_user, result_factory):
    service = AuthService(session)
    user = make_user(user_password="hashed-password")
    session.execute.return_value = result_factory(scalar=user)

    with patch("src.services.auth_service.verify_password", return_value=False):
        with pytest.raises(HTTPException) as exc_info:
            await service.sign_in(
                SignInRequest(identifier=user.user_login, user_password="wrongpass")
            )

    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "Login or password is incorrect."


@pytest.mark.asyncio
async def test_sign_in_raises_403_for_inactive_user(session, make_user, result_factory):
    service = AuthService(session)
    user = make_user(user_password="hashed-password", user_is_active=False)
    session.execute.return_value = result_factory(scalar=user)

    with patch("src.services.auth_service.verify_password", return_value=True):
        with pytest.raises(HTTPException) as exc_info:
            await service.sign_in(
                SignInRequest(identifier=user.user_email, user_password="secret123")
            )

    assert exc_info.value.status_code == 403
    assert "deactivated" in exc_info.value.detail.lower()


@pytest.mark.asyncio
async def test_sign_up_success(session, make_user, make_role, result_factory):
    service = AuthService(session)
    role = make_role()
    created_user = make_user(
        role=role,
        user_id=uuid4(),
        user_login="newuser",
        user_email="newuser@example.com",
        user_password="hashed-password",
    )
    session.execute.return_value = result_factory(scalar=None)
    expected_response = object()
    service.get_default_role_id = AsyncMock(return_value=role.role_id)
    service.get_user_with_role = AsyncMock(return_value=created_user)
    service._build_auth_response = Mock(return_value=expected_response)

    def add_user_side_effect(user):
        user.user_id = created_user.user_id

    session.add.side_effect = add_user_side_effect

    with patch("src.services.auth_service.get_password_hash", return_value="hashed-password"):
        result = await service.sign_up(
            SignUpRequest(
                full_name="Ivan Ivanov",
                user_login="newuser",
                user_email="newuser@example.com",
                user_password="secret123",
                confirm_password="secret123",
            )
        )

    assert result is expected_response
    service.get_default_role_id.assert_awaited_once()
    service.get_user_with_role.assert_awaited_once_with(created_user.user_id)
    service._build_auth_response.assert_called_once_with(
        created_user,
        detail="Account created successfully.",
    )
    session.flush.assert_awaited_once()


@pytest.mark.asyncio
async def test_sign_up_raises_409_for_duplicate_credentials(session, result_factory):
    service = AuthService(session)
    session.execute.return_value = result_factory(scalar=uuid4())

    with pytest.raises(HTTPException) as exc_info:
        await service.sign_up(
            SignUpRequest(
                full_name="Ivan Ivanov",
                user_login="existinguser",
                user_email="existing@example.com",
                user_password="secret123",
                confirm_password="secret123",
            )
        )

    assert exc_info.value.status_code == 409
    assert exc_info.value.detail == "Login or email already in use."


@pytest.mark.asyncio
async def test_refresh_success(session, make_user):
    service = AuthService(session)
    user = make_user()
    expected_response = object()
    service.get_user_with_role = AsyncMock(return_value=user)
    service._build_auth_response = Mock(return_value=expected_response)

    with patch(
        "src.services.auth_service.decode_token",
        return_value={"sub": str(user.user_id), "type": "refresh"},
    ):
        result = await service.refresh("refresh-token")

    assert result is expected_response
    service.get_user_with_role.assert_awaited_once_with(user.user_id)
    service._build_auth_response.assert_called_once_with(
        user,
        detail="Tokens refreshed successfully.",
    )
