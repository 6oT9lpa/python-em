from fastapi.security import HTTPBearer

from src.config import get_settings

TOKEN_TYPE_ACCESS = "access"
TOKEN_TYPE_REFRESH = "refresh"
TOKEN_TYPE_EMAIL_VERIFICATION = "email_verification"
VALID_TOKEN_TYPES = {
    TOKEN_TYPE_ACCESS,
    TOKEN_TYPE_REFRESH,
    TOKEN_TYPE_EMAIL_VERIFICATION,
}

settings = get_settings()
security = HTTPBearer()
