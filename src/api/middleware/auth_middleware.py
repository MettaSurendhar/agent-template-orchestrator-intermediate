"""JWT (HS256, local secret) auth middleware.

Single-mode auth at this tier — no SSO. Every request except the public paths must
carry a valid bearer token; the decoded user_id is attached to `request.state.user_id`
for routers to read. See the advanced tiers if you need Azure AD SSO alongside this.
"""

import jwt
from fastapi.responses import JSONResponse

from api import settings
from api.exceptions.custom_exceptions import APIException, ErrorCode

PUBLIC_PATHS = ["/ping", "/docs", "/openapi.json", "/redoc", "/auth/register", "/auth/login"]


async def auth_middleware(request, call_next):
    """Verify the bearer token and attach the user_id to request.state."""
    if request.method == "OPTIONS" or any(request.url.path.startswith(p) for p in PUBLIC_PATHS):
        return await call_next(request)

    auth_header = request.headers.get("Authorization", "")

    if not auth_header.startswith("Bearer "):
        return _error_response(401, ErrorCode.UNAUTHORIZED, "Missing bearer token.")

    token = auth_header.removeprefix("Bearer ").strip()

    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        request.state.user_id = payload["user_id"]
    except jwt.ExpiredSignatureError:
        return _error_response(401, ErrorCode.TOKEN_EXPIRED, "Token has expired. Please log in again.")
    except jwt.InvalidTokenError as e:
        return _error_response(401, ErrorCode.UNAUTHORIZED, "Invalid token.", str(e))

    return await call_next(request)


def _error_response(status_code: int, error_code: ErrorCode, message: str, details: str | None = None) -> JSONResponse:
    exc = APIException(status_code=status_code, error_code=error_code, message=message, details=details)
    return JSONResponse(
        status_code=exc.status_code,
        content={"error_code": exc.error_code.value, "message": exc.message, "details": exc.details},
    )
