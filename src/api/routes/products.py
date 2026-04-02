from fastapi import APIRouter, Depends

from src.schemas.admin import ProductListResponse
from src.services.admin_service import AdminService, get_admin_service

router = APIRouter()


@router.get("/products", response_model=ProductListResponse, tags=["Products"])
async def list_products(admin_service: AdminService = Depends(get_admin_service)) -> ProductListResponse:
    return ProductListResponse(products=await admin_service.list_products())
