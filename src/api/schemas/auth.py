from pydantic import BaseModel, EmailStr


class RegisterRequest(BaseModel):
    """New user registration payload."""

    email: EmailStr
    password: str


class LoginRequest(BaseModel):
    """Login payload."""

    email: EmailStr
    password: str


class AuthResponse(BaseModel):
    """Returned after successful registration or login."""

    access_token: str
    token_type: str = "bearer"
    user_id: str
