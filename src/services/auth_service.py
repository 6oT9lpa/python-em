from __future__ import annotations

from uuid import UUID

from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.constants import DEFAULT_USER_ROLE_ID
from src.database import get_session
from src.models.role import Role
from src.models.user import User
from src.schemas.auth import AuthResponse, SignInRequest, SignUpRequest
from src.schemas.user import UserRead
from src.services.security import (
    TOKEN_TYPE_REFRESH,
    create_tokens,
    decode_token,
    get_password_hash,
    verify_password,
)

class AuthService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def sign_up(self, data: SignUpRequest) -> AuthResponse:
        """Зарегистрировать нового пользователя с предоставленными данными. Проверить, что логин и email не заняты, создать нового пользователя с хэшированным паролем и назначить ему роль по умолчанию. Вернуть данные аутентификации для нового пользователя."""

        # Проверить, что логин и email не заняты другим пользователем
        existing_user_result = await self.session.execute(
            select(User.user_id).where(
                (User.user_login == data.user_login) |
                (User.user_email == data.user_email)
            )
        )

        # Если найден пользователь с таким же логином или email, вернуть ошибку 409
        if existing_user_result.scalar_one_or_none() is not None:
            raise self._credentials_conflict_error()

        # Создать нового пользователя с хэшированным паролем и назначить ему роль по умолчанию
        new_user = User(
            user_login=data.user_login,
            user_f_name=data.user_f_name or "",
            user_s_name=data.user_s_name or "",
            user_m_name=data.user_m_name,
            user_email=data.user_email,
            user_password=get_password_hash(data.user_password),
            user_is_active=True,
            role_id=await self.get_default_role_id(),
        )
        self.session.add(new_user)

        try:
            await self.session.flush()

        except IntegrityError as exc:
            # Если произошла ошибка целостности данных, вернуть ошибку 409
            raise self._credentials_conflict_error() from exc
        
        created_user = await self.get_user_with_role(new_user.user_id)
        if created_user is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="User could not be loaded after registration.",
            )

        return self._build_auth_response(created_user, detail="Account created successfully.")

    async def sign_in(self, data: SignInRequest) -> AuthResponse:
        """Аутентифицировать пользователя с предоставленными данными. Найти пользователя по логину или email, проверить пароль и статус активности."""

        # Найти пользователя по логину или email
        user_result = await self.session.execute(
            self._user_with_role_query().where(
                (User.user_login == data.identifier) |
                (User.user_email == data.identifier)
            )
        )
        user = user_result.scalar_one_or_none()

        # Проверить, что пользователь найден и пароль верный
        if not user or not verify_password(data.user_password, user.user_password):
            raise self._invalid_credentials_error()

        # Проверить, что аккаунт пользователя активен
        self._ensure_user_is_active(user)

        return self._build_auth_response(user, detail="Login successful.")


    async def refresh(self, refresh_token: str) -> AuthResponse:
        """Обновить токены доступа и обновления для пользователя на основе предоставленного токена обновления."""

        # Декодировать токен обновления и извлечь идентификатор пользователя
        payload = decode_token(refresh_token, expected_type=TOKEN_TYPE_REFRESH)

        # Преобразовать идентификатор пользователя из строки в UUID и загрузить пользователя из базы данных
        user_id = self._parse_subject_to_uuid(payload["sub"])

        # Загрузить пользователя с его ролью из базы данных
        user = await self.get_user_with_role(user_id)

        # Проверить, что пользователь найден и его аккаунт активен, затем вернуть новый набор токенов для пользователя
        if user is None:
            raise self._invalid_credentials_error(detail="User not found.")

        # Проверить, что аккаунт пользователя активен
        self._ensure_user_is_active(user)
        return self._build_auth_response(user, detail="Tokens refreshed successfully.")

    async def get_default_role_id(self) -> UUID:
        """Получить идентификатор роли по умолчанию для новых пользователей."""

        default_role_result = await self.session.execute(
            select(Role.role_id).where(Role.role_id == DEFAULT_USER_ROLE_ID)
        )
        role_id = default_role_result.scalar_one_or_none()
        if role_id is not None:
            return role_id

        fallback_role_result = await self.session.execute(
            select(Role.role_id).order_by(Role.create_at.asc())
        )
        fallback_role_id = fallback_role_result.scalars().first()
        if fallback_role_id is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Default role is not configured.",
            )

        return fallback_role_id

    async def get_user_with_role(self, user_id: UUID) -> User | None:
        """Загрузить пользователя с его ролью из базы данных по идентификатору пользователя. Вернуть объект User или None, если пользователь не найден."""
        user_result = await self.session.execute(
            self._user_with_role_query().where(User.user_id == user_id)
        )
        return user_result.scalar_one_or_none()

    @staticmethod
    def _build_auth_response(user: User, *, detail: str) -> AuthResponse:
       
        return AuthResponse(
            detail=detail,
            user=UserRead.model_validate(user),
            tokens=create_tokens(user),
        )

    @staticmethod
    def _user_with_role_query():
        return select(User).options(selectinload(User.role))

    @staticmethod
    def _parse_subject_to_uuid(subject: str) -> UUID:
        try:
            return UUID(subject)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token subject.",
                headers={"WWW-Authenticate": "Bearer"},
            ) from exc

    @staticmethod
    def _ensure_user_is_active(user: User) -> None:
        if not user.user_is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your account has been deactivated. Please contact support for more information.",
            )

    @staticmethod
    def _invalid_credentials_error(*, detail: str = "Login or password is incorrect.") -> HTTPException:
        return HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=detail,
            headers={"WWW-Authenticate": "Bearer"},
        )

    @staticmethod
    def _credentials_conflict_error() -> HTTPException:
        return HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Login or email already in use.",
        )


def get_auth_service(session: AsyncSession = Depends(get_session)) -> AuthService:
    return AuthService(session)
