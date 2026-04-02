from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from src.models.user import User
from src.schemas.auth import (
    AuthResponse,
    AuthSessionResponse,
    LogoutResponse,
    SignInRequest,
    SignUpRequest,
)
from src.schemas.user import UserRead
from src.services.auth_service import AuthService, get_auth_service
from src.services.security import clear_auth_cookies, get_current_user, set_auth_cookies, settings

router = APIRouter()


def _to_session_response(result: AuthResponse) -> AuthSessionResponse:
    return AuthSessionResponse(detail=result.detail, user=result.user)

@router.post("/signin", response_model=AuthSessionResponse)
async def login(
    data: SignInRequest,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
) -> AuthSessionResponse:
    result = await auth_service.sign_in(data)
    set_auth_cookies(response, result.tokens)
    return _to_session_response(result)


@router.post("/signup", response_model=AuthSessionResponse, status_code=status.HTTP_201_CREATED)
async def register(
    data: SignUpRequest,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
) -> AuthSessionResponse:
    result = await auth_service.sign_up(data)
    set_auth_cookies(response, result.tokens)
    return _to_session_response(result)


@router.post("/refresh", response_model=AuthSessionResponse)
async def refresh(
    request: Request,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
) -> AuthSessionResponse:
    refresh_token = request.cookies.get(settings.refresh_cookie_name)
    if refresh_token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token is missing.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    result = await auth_service.refresh(refresh_token)
    set_auth_cookies(response, result.tokens)
    return _to_session_response(result)


@router.get("/me", response_model=UserRead)
async def me(current_user: User = Depends(get_current_user)) -> UserRead:
    return UserRead.model_validate(current_user)


@router.post("/logout", response_model=LogoutResponse)
async def logout(response: Response) -> LogoutResponse:
    clear_auth_cookies(response)
    return LogoutResponse(detail="Successfully logged out.")
