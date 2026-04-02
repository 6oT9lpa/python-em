from __future__ import annotations

from uuid import UUID

from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute, selectinload

from src.database import get_session
from src.models.user import User
from src.schemas.user import UserProfileUpdate, UserRead
from src.services.security import TOKEN_TYPE_ACCESS, decode_token, get_password_hash, verify_password

PROFILE_NAME_FIELDS = {"full_name", "user_f_name", "user_s_name", "user_m_name"}


class UserService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def update_user_data(self, data: UserProfileUpdate, access_token: str) -> UserRead:
        """Обновить данные профиля текущего пользователя с предоставленными данными."""

        # Получить текущего пользователя из токена доступа и проверить, что он активен. Если пользователь не найден или неактивен, вернуть соответствующую ошибку.
        user = await self._get_user_from_access_token(access_token)
        has_changes = False
        
        if data.user_login is not None:
            if data.user_login != user.user_login:
                await self._ensure_unique_value(
                    User.user_login,
                    data.user_login,
                    user.user_id,
                    detail="Login already in use.",
                )
                user.user_login = data.user_login
                has_changes = True

        if data.user_email is not None:
            if data.user_email == user.user_email:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="New email must be different from the current email.",
                )

            await self._ensure_unique_value(
                User.user_email,
                data.user_email,
                user.user_id,
                detail="Email already in use.",
            )
            user.user_email = data.user_email
            has_changes = True

        if data.user_password is not None:
            if verify_password(data.user_password, user.user_password):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="New password must be different from the current password.",
                )

            user.user_password = get_password_hash(data.user_password)
            has_changes = True

        if self._should_update_name(data):
            name_changed = False

            if data.user_f_name is not None and data.user_f_name != user.user_f_name:
                user.user_f_name = data.user_f_name
                name_changed = True

            if data.user_s_name is not None and data.user_s_name != user.user_s_name:
                user.user_s_name = data.user_s_name
                name_changed = True

            should_update_middle_name = "user_m_name" in data.model_fields_set or data.full_name is not None
            if should_update_middle_name and data.user_m_name != user.user_m_name:
                user.user_m_name = data.user_m_name
                name_changed = True

            has_changes = has_changes or name_changed

        # Если не было предоставлено никаких изменений, вернуть ошибку 400
        if not has_changes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No changes were provided.",
            )

        try:
            await self.session.flush()
            
        except IntegrityError as exc:
            # Если произошла ошибка целостности данных, вернуть ошибку 409
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="User data could not be updated because of a uniqueness conflict.",
            ) from exc


        # После успешного обновления данных пользователя, загрузить обновленного пользователя с его ролью из базы данных. Если пользователь не найден после обновления, вернуть ошибку 500.
        updated_user = await self._get_user_with_role(user.user_id)
        if updated_user is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="User could not be loaded after update.",
            )

        return UserRead.model_validate(updated_user)

    async def delete_own_account(self, access_token: str) -> None:
        user = await self._get_user_from_access_token(access_token)
        user.user_is_active = False
        await self.session.flush()

    async def _get_user_from_access_token(self, access_token: str) -> User:
        access_token_payload = decode_token(access_token, expected_type=TOKEN_TYPE_ACCESS)
        user_id = self._parse_subject_to_uuid(access_token_payload["sub"])
        user = await self._get_user_with_role(user_id)

        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found.",
            )

        self._ensure_user_is_active(user)
        return user

    async def _get_user_with_role(self, user_id: UUID) -> User | None:
        result = await self.session.execute(
            select(User)
            .options(selectinload(User.role))
            .where(User.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def _ensure_unique_value(
        self,
        column: InstrumentedAttribute,
        value: str,
        current_user_id: UUID,
        *,
        detail: str,
    ) -> None:
        result = await self.session.execute(
            select(User.user_id).where(
                (column == value) &
                (User.user_id != current_user_id)
            )
        )
        if result.scalar_one_or_none() is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=detail,
            )

    @staticmethod
    def _parse_subject_to_uuid(subject: str) -> UUID:
        try:
            return UUID(subject)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid access token subject.",
            ) from exc

    @staticmethod
    def _ensure_user_is_active(user: User) -> None:
        if not user.user_is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your account has been deactivated. Please contact support for more information.",
            )

    @staticmethod
    def _should_update_name(data: UserProfileUpdate) -> bool:
        return bool(data.model_fields_set & PROFILE_NAME_FIELDS)


def get_user_service(session: AsyncSession = Depends(get_session)) -> UserService:
    return UserService(session)
