import uvicorn
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from src.api.router import api_router
from src.config import get_settings

settings = get_settings()
project_root = Path(__file__).resolve().parents[1]
assets_directory = project_root / settings.assets_dir
assets_directory.mkdir(parents=True, exist_ok=True)


def get_application() -> FastAPI:
    application = FastAPI(
        title=settings.project_name,
        version=settings.project_version,
        debug=settings.debug,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://127.0.0.1:3000",
            "http://localhost:3000",
            "http://127.0.0.1:8000",
            "http://localhost:8000",
        ],
        allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(api_router, prefix=settings.api_prefix)
    application.mount("/assets", StaticFiles(directory=assets_directory), name="assets")

    return application


app = get_application()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
