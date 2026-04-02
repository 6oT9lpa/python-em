from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    project_name: str = Field(default="ProjectEM", validation_alias="PROJECT_NAME")
    project_version: str = Field(default="0.1.0", validation_alias="PROJECT_VERSION")
    debug: bool = Field(default=True, validation_alias="DEBUG")
    api_prefix: str = Field(default="", validation_alias="API_PREFIX")
    secret_key: str = Field(
        default="projectem-dev-secret-key-change-me-2026-32bytes",
        validation_alias="SECRET_KEY",
    )
    algorithm: str = Field(default="HS256", validation_alias="ALGORITHM")
    access_token_expire_minutes: int = Field(
        default=30,
        validation_alias="ACCESS_TOKEN_EXPIRE_MINUTES",
    )
    refresh_token_expire_days: int = Field(
        default=7,
        validation_alias="REFRESH_TOKEN_EXPIRE_DAYS",
    )
    access_cookie_name: str = Field(
        default="projectem_access_token",
        validation_alias="ACCESS_COOKIE_NAME",
    )
    refresh_cookie_name: str = Field(
        default="projectem_refresh_token",
        validation_alias="REFRESH_COOKIE_NAME",
    )
    auth_cookie_secure: bool = Field(
        default=False,
        validation_alias="AUTH_COOKIE_SECURE",
    )
    auth_cookie_samesite: str = Field(
        default="lax",
        validation_alias="AUTH_COOKIE_SAMESITE",
    )
    assets_dir: str = Field(default="assets", validation_alias="ASSETS_DIR")

    postgres_user: str = Field(default="postgres", validation_alias="POSTGRES_USER")
    postgres_password: str = Field(
        default="qwerty",
        validation_alias="POSTGRES_PASSWORD",
    )
    postgres_db: str = Field(default="qwerty123", validation_alias="POSTGRES_DB")
    postgres_host: str = Field(default="localhost", validation_alias="POSTGRES_HOST")
    postgres_port: int = Field(default=5432, validation_alias="POSTGRES_PORT")

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
