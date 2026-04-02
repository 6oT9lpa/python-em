from fastapi import APIRouter

from src.api.routes.admin import router as admin_router
from src.api.routes.auth import router as auth_router
from src.api.routes.main import router as main_router
from src.api.routes.products import router as products_router
from src.api.routes.user import router as user_router

api_router = APIRouter()

api_router.include_router(main_router, tags=[""])
api_router.include_router(products_router)
api_router.include_router(admin_router, prefix="/admin", tags=["Admin"])
api_router.include_router(auth_router, prefix="/auth", tags=["Auth"])
api_router.include_router(user_router, prefix="/user", tags=["User"])
