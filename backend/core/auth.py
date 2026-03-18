from fastapi import Security, HTTPException, status
from fastapi.security.api_key import APIKeyHeader
from core.config import get_settings

settings = get_settings()
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

async def get_api_key(api_key: str = Security(api_key_header)):
    if api_key == settings.api_key:
        return api_key
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={
            "error": "unauthorized",
            "message": "Invalid or missing API key",
            "code": "AUTH_INVALID_KEY"
        }
    )
