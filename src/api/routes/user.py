from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from src.services.user_service import UserService, get_user_service
from src.schemas.user import UserDeleteResponse, UserProfileUpdate, UserResponse
from src.services.security import clear_auth_cookies, settings

router = APIRouter()


def _get_access_token_from_cookies(request: Request) -> str:
    access_token = request.cookies.get(settings.access_cookie_name)

    if access_token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token is missing.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return access_token

@router.post("/update-user-data", response_model=UserResponse)
async def update_user_data(
    data: UserProfileUpdate,
    request: Request,
    auth_service: UserService = Depends(get_user_service),
) -> UserResponse:
    access_token = _get_access_token_from_cookies(request)
    result = await auth_service.update_user_data(data, access_token)

    return UserResponse(
        detail="User profile updated successfully.",
        user=result,
    )


@router.delete("/delete-account", response_model=UserDeleteResponse)
async def delete_account(
    request: Request,
    response: Response,
    auth_service: UserService = Depends(get_user_service),
) -> UserDeleteResponse:
    access_token = _get_access_token_from_cookies(request)
    await auth_service.delete_own_account(access_token)
    clear_auth_cookies(response)
    return UserDeleteResponse(detail="Account deactivated successfully.")
