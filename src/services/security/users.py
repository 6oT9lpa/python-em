from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from src.database import get_session
from src.models.role import Role
from src.models.user import User
from src.schemas.auth import Token
from src.services.security.settings import TOKEN_TYPE_ACCESS, TOKEN_TYPE_REFRESH, settings
from src.services.security.tokens import create_access_token, create_refresh_token, decode_token


async def _get_user_by_id(user_id: UUID) -> User | None:
    async for session in get_session():
        result = await session.execute(
            select(User)
            .options(selectinload(User.role).selectinload(Role.permission))
            .where(User.user_id == user_id)
        )
        return result.scalar_one_or_none()

    return None


def _parse_subject_to_uuid(subject: str) -> UUID:
    try:
        return UUID(subject)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject.",
        ) from exc


async def get_current_user(request: Request, raise_exception: bool = True) -> User | None:
    token = request.cookies.get(settings.access_cookie_name)
    if token is None:
        if raise_exception:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Not authenticated.",
            )
        return None

    try:
        payload = decode_token(token, expected_type=TOKEN_TYPE_ACCESS)
        user_id = _parse_subject_to_uuid(payload["sub"])
        user = await _get_user_by_id(user_id)

        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found.",
            )

        if not user.user_is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your account has been deactivated. Please contact support for more information.",
            )

        return user
    except HTTPException:
        if raise_exception:
            raise
        return None


def create_tokens(user: User | str | UUID) -> Token:
    user_id = user.user_id if isinstance(user, User) else user
    return Token(
        access_token=create_access_token(user_id),
        refresh_token=create_refresh_token(user_id),
        token_type="bearer",
    )


async def refresh_tokens(refresh_token: str) -> Token:
    payload = decode_token(refresh_token, expected_type=TOKEN_TYPE_REFRESH)
    user_id = _parse_subject_to_uuid(payload["sub"])
    user = await _get_user_by_id(user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found.",
        )

    if not user.user_is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been deactivated. Please contact support for more information.",
        )

    return create_tokens(user)
