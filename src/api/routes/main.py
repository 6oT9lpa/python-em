from fastapi import APIRouter

router = APIRouter()


@router.get("/", tags=["Root"])
async def index() -> dict[str, object]:
    return {
        "project": "ProjectEM",
        "service": "Authentication and authorization API",
        "docs": "/docs",
        "redoc": "/redoc",
        "modules": {
            "auth": "/auth",
            "user": "/user",
            "admin": "/admin",
        },
    }


@router.get("/health", tags=["Root"])
async def healthcheck() -> dict[str, str]:
    return {"status": "ok"}
