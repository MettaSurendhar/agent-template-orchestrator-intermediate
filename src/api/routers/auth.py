from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter

from api import settings
from api.exceptions.custom_exceptions import APIException, ErrorCode
from api.schemas.auth import AuthResponse, LoginRequest, RegisterRequest
from api.utils import sqlite_util
from api.utils.password_util import hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["Auth"])


def _issue_token(user_id: str) -> str:
    expiry = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expiry_minutes)
    return jwt.encode({"user_id": user_id, "exp": expiry}, settings.jwt_secret, algorithm=settings.jwt_algorithm)


@router.post("/register", response_model=AuthResponse)
async def register(body: RegisterRequest):
    """Create a new user account and return a bearer token."""
    if sqlite_util.get_user_by_email(body.email):
        raise APIException(
            status_code=409, error_code=ErrorCode.USER_ALREADY_EXISTS, message="An account with this email already exists."
        )

    password_hash, salt = hash_password(body.password)
    user_id = sqlite_util.create_user(email=body.email, password_hash=password_hash, salt=salt)
    sqlite_util.log_event(user_id, None, "REGISTER", f"New account registered: {body.email}")

    return AuthResponse(access_token=_issue_token(user_id), user_id=user_id)


@router.post("/login", response_model=AuthResponse)
async def login(body: LoginRequest):
    """Authenticate and return a bearer token."""
    user = sqlite_util.get_user_by_email(body.email)

    if not user or not verify_password(body.password, user["password_hash"], user["salt"]):
        raise APIException(status_code=401, error_code=ErrorCode.UNAUTHORIZED, message="Invalid email or password.")

    sqlite_util.log_event(user["user_id"], None, "LOGIN", f"User logged in: {body.email}")

    return AuthResponse(access_token=_issue_token(user["user_id"]), user_id=user["user_id"])
