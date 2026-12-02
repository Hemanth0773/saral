"""
Authentication API routes.
Handles user registration, login, logout, token refresh, and profile management.
"""

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field, EmailStr
from typing import Optional

from app.core.config import settings
from app.core.logging import get_logger
from app.schemas.document import ErrorResponse
from app.services import auth_service
from app.db.database import get_db
from app.core.security import validate_file_upload

logger = get_logger(__name__)

router = APIRouter(prefix="/auth", tags=["authentication"])


# Request/Response Schemas
class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=255, description="User's full legal name")
    email: EmailStr = Field(..., description="User's email address")
    password: str = Field(..., min_length=8, max_length=128, description="User's password")
    confirm_password: str = Field(..., description="Password confirmation")


class LoginRequest(BaseModel):
    email: EmailStr = Field(..., description="User's email address")
    password: str = Field(..., description="User's password")
    remember_me: bool = Field(default=False, description="Extend refresh token expiry")


class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(..., description="Refresh token")


class TokenResponse(BaseModel):
    success: bool = True
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds
    user: dict


class UserProfileResponse(BaseModel):
    success: bool = True
    user: dict


class UpdateProfileRequest(BaseModel):
    full_name: Optional[str] = Field(None, min_length=1, max_length=255)
    preferred_language: Optional[str] = Field(None, pattern="^(en|hi|mr|kn|ta|bn|te)$")
    profile_picture_url: Optional[str] = Field(None, max_length=500)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)
    confirm_password: str = Field(..., min_length=8, max_length=128)


class PasswordStrengthResponse(BaseModel):
    success: bool = True
    score: int
    label: str


class LogoutResponse(BaseModel):
    success: bool = True
    message: str = "Logged out successfully"


# Cookie settings
def set_auth_cookies(response: Response, access_token: str, refresh_token: str, remember_me: bool = False):
    """Set authentication cookies on response."""
    # Access token cookie (short-lived)
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=not settings.DEBUG,  # Secure in production
        samesite="lax",
        max_age=auth_service.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )

    # Refresh token cookie (long-lived)
    refresh_max_age = auth_service.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60
    if remember_me:
        refresh_max_age = 365 * 24 * 60 * 60  # 1 year for "remember me"

    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=not settings.DEBUG,
        samesite="lax",
        max_age=refresh_max_age,
        path="/api/auth/refresh",
    )


def clear_auth_cookies(response: Response):
    """Clear authentication cookies."""
    response.delete_cookie(key="access_token", path="/", httponly=True, secure=not settings.DEBUG, samesite="lax")
    response.delete_cookie(key="refresh_token", path="/api/auth/refresh", httponly=True, secure=not settings.DEBUG, samesite="lax")


def get_token_from_cookie_or_header(request: Request, token_name: str) -> Optional[str]:
    """Extract token from cookie or Authorization header."""
    # Try cookie first
    token = request.cookies.get(token_name)
    if token:
        return token

    # Try Authorization header
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        return auth_header[7:]

    return None


async def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> auth_service.User:
    """
    Dependency to get the current authenticated user from access token.
    """
    token = get_token_from_cookie_or_header(request, "access_token")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "success": False,
                "error": {
                    "code": "UNAUTHORIZED",
                    "message": "Authentication required"
                }
            }
        )

    try:
        payload = auth_service.verify_access_token(token)
        user_id = payload["sub"]
    except auth_service.TokenError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "success": False,
                "error": {
                    "code": "INVALID_TOKEN",
                    "message": str(e)
                }
            }
        )

    user = auth_service.get_user_by_id(db, user_id)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "success": False,
                "error": {
                    "code": "USER_NOT_FOUND",
                    "message": "User not found or deactivated"
                }
            }
        )

    return user


@router.post(
    "/register",
    response_model=TokenResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Validation error"},
        409: {"model": ErrorResponse, "description": "Email already registered"},
        500: {"model": ErrorResponse, "description": "Server error"},
    },
    summary="Register a new user",
    description="Create a new user account with email and password. Returns access and refresh tokens.",
)
async def register(
    request: RegisterRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    """
    Register a new user account.

    - Validates email format and uniqueness
    - Validates password strength
    - Hashes password securely
    - Creates user account
    - Returns JWT tokens in HttpOnly cookies
    """
    try:
        # Validate passwords match
        if request.password != request.confirm_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "success": False,
                    "error": {
                        "code": "PASSWORD_MISMATCH",
                        "message": "Passwords do not match"
                    }
                }
            )

        # Register user
        user, access_token, refresh_token = auth_service.register_user(
            db=db,
            full_name=request.full_name,
            email=request.email,
            password=request.password,
        )

        # Set cookies
        set_auth_cookies(response, access_token, refresh_token)

        return {
            "success": True,
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": auth_service.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            "user": {
                "id": user.id,
                "full_name": user.full_name,
                "email": user.email,
                "preferred_language": user.preferred_language,
                "is_verified": user.is_verified,
                "created_at": user.created_at.isoformat() if user.created_at else None,
            }
        }

    except auth_service.UserAlreadyExistsError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "success": False,
                "error": {
                    "code": "EMAIL_ALREADY_REGISTERED",
                    "message": str(e)
                }
            }
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "success": False,
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": str(e)
                }
            }
        )
    except Exception as e:
        logger.error(f"Registration error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": {
                    "code": "REGISTRATION_FAILED",
                    "message": "An error occurred during registration"
                }
            }
        )


@router.post(
    "/login",
    response_model=TokenResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Validation error"},
        401: {"model": ErrorResponse, "description": "Invalid credentials"},
        423: {"model": ErrorResponse, "description": "Account locked"},
        500: {"model": ErrorResponse, "description": "Server error"},
    },
    summary="Log in user",
    description="Authenticate user with email and password. Returns access and refresh tokens.",
)
async def login(
    request: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    """
    Authenticate user and create session.

    - Validates credentials
    - Handles account locking after failed attempts
    - Returns JWT tokens in HttpOnly cookies
    """
    try:
        user, access_token, refresh_token = auth_service.login_user(
            db=db,
            email=request.email,
            password=request.password,
        )

        # Set cookies
        set_auth_cookies(response, access_token, refresh_token, remember_me=request.remember_me)

        return {
            "success": True,
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": auth_service.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            "user": {
                "id": user.id,
                "full_name": user.full_name,
                "email": user.email,
                "preferred_language": user.preferred_language,
                "is_verified": user.is_verified,
                "created_at": user.created_at.isoformat() if user.created_at else None,
            }
        }

    except auth_service.InvalidCredentialsError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "success": False,
                "error": {
                    "code": "INVALID_CREDENTIALS",
                    "message": str(e)
                }
            }
        )
    except auth_service.AccountLockedError as e:
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail={
                "success": False,
                "error": {
                    "code": "ACCOUNT_LOCKED",
                    "message": str(e)
                }
            }
        )
    except Exception as e:
        logger.error(f"Login error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": {
                    "code": "LOGIN_FAILED",
                    "message": "An error occurred during login"
                }
            }
        )


@router.post(
    "/logout",
    response_model=LogoutResponse,
    responses={
        200: {"model": LogoutResponse, "description": "Logged out successfully"},
        401: {"model": ErrorResponse, "description": "Not authenticated"},
    },
    summary="Log out user",
    description="Clear authentication cookies and end session.",
)
async def logout(
    response: Response,
    current_user: auth_service.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Log out the current user.

    Invalidates the stored refresh token (so it can no longer be exchanged)
    and clears both authentication cookies. Access tokens are stateless and
    remain valid until their 30-minute expiry; this endpoint does not
    blacklist them.
    """
    # Invalidate the refresh token server-side so it cannot be reused.
    current_user.refresh_token_hash = None
    db.commit()

    clear_auth_cookies(response)
    return {"success": True, "message": "Logged out successfully"}


@router.post(
    "/refresh",
    response_model=TokenResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Invalid or expired refresh token"},
        500: {"model": ErrorResponse, "description": "Server error"},
    },
    summary="Refresh access token",
    description="Use refresh token to obtain new access and refresh tokens.",
)
async def refresh_token(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    """
    Refresh access token using refresh token.

    - Validates refresh token from cookie or body
    - Issues new access and refresh tokens
    - Rotates refresh token for security
    """
    # Get refresh token from cookie or request body
    refresh_token = request.cookies.get("refresh_token")

    if not refresh_token:
        # Try to get from request body
        try:
            body = await request.json()
            refresh_token = body.get("refresh_token")
        except Exception:
            pass

    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "success": False,
                "error": {
                    "code": "REFRESH_TOKEN_REQUIRED",
                    "message": "Refresh token is required"
                }
            }
        )

    try:
        new_access, new_refresh = auth_service.refresh_access_token(db, refresh_token)

        # Verify user still exists and is active
        payload = auth_service.verify_refresh_token(refresh_token)
        user = auth_service.get_user_by_id(db, payload["sub"])

        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "success": False,
                    "error": {
                        "code": "USER_NOT_FOUND",
                        "message": "User not found or deactivated"
                    }
                }
            )

        # Set new cookies
        set_auth_cookies(response, new_access, new_refresh)

        return {
            "success": True,
            "access_token": new_access,
            "refresh_token": new_refresh,
            "token_type": "bearer",
            "expires_in": auth_service.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            "user": {
                "id": user.id,
                "full_name": user.full_name,
                "email": user.email,
                "preferred_language": user.preferred_language,
                "is_verified": user.is_verified,
                "created_at": user.created_at.isoformat() if user.created_at else None,
            }
        }

    except auth_service.TokenError as e:
        clear_auth_cookies(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "success": False,
                "error": {
                    "code": "INVALID_REFRESH_TOKEN",
                    "message": str(e)
                }
            }
        )
    except Exception as e:
        logger.error(f"Token refresh error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": {
                    "code": "REFRESH_FAILED",
                    "message": "Failed to refresh token"
                }
            }
        )


@router.get(
    "/me",
    response_model=UserProfileResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        404: {"model": ErrorResponse, "description": "User not found"},
    },
    summary="Get current user profile",
    description="Returns the authenticated user's profile information.",
)
async def get_current_user_profile(
    current_user: auth_service.User = Depends(get_current_user),
):
    """Get the current authenticated user's profile."""
    return {
        "success": True,
        "user": {
            "id": current_user.id,
            "full_name": current_user.full_name,
            "email": current_user.email,
            "preferred_language": current_user.preferred_language,
            "profile_picture_url": current_user.profile_picture_url,
            "is_verified": current_user.is_verified,
            "created_at": current_user.created_at.isoformat() if current_user.created_at else None,
            "last_login_at": current_user.last_login_at.isoformat() if current_user.last_login_at else None,
        }
    }


@router.patch(
    "/profile",
    response_model=UserProfileResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Validation error"},
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        404: {"model": ErrorResponse, "description": "User not found"},
    },
    summary="Update user profile",
    description="Update the authenticated user's profile information.",
)
async def update_profile(
    request: UpdateProfileRequest,
    current_user: auth_service.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update the current user's profile."""
    try:
        updated_user = auth_service.update_user_profile(
            db=db,
            user_id=current_user.id,
            full_name=request.full_name,
            preferred_language=request.preferred_language,
            profile_picture_url=request.profile_picture_url,
        )

        return {
            "success": True,
            "user": {
                "id": updated_user.id,
                "full_name": updated_user.full_name,
                "email": updated_user.email,
                "preferred_language": updated_user.preferred_language,
                "profile_picture_url": updated_user.profile_picture_url,
                "is_verified": updated_user.is_verified,
                "created_at": updated_user.created_at.isoformat() if updated_user.created_at else None,
                "last_login_at": updated_user.last_login_at.isoformat() if updated_user.last_login_at else None,
            }
        }

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "success": False,
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": str(e)
                }
            }
        )
    except Exception as e:
        logger.error(f"Profile update error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": {
                    "code": "PROFILE_UPDATE_FAILED",
                    "message": "Failed to update profile"
                }
            }
        )


@router.post(
    "/change-password",
    response_model=dict,
    responses={
        400: {"model": ErrorResponse, "description": "Validation error"},
        401: {"model": ErrorResponse, "description": "Not authenticated or wrong current password"},
    },
    summary="Change password",
    description="Change the authenticated user's password with current password verification.",
)
async def change_password(
    request: ChangePasswordRequest,
    current_user: auth_service.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Change the current user's password."""
    if request.new_password != request.confirm_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "success": False,
                "error": {
                    "code": "PASSWORD_MISMATCH",
                    "message": "New passwords do not match"
                }
            }
        )

    try:
        auth_service.change_password(
            db=db,
            user_id=current_user.id,
            current_password=request.current_password,
            new_password=request.new_password,
        )

        return {"success": True, "message": "Password changed successfully"}

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "success": False,
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": str(e)
                }
            }
        )
    except Exception as e:
        logger.error(f"Password change error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "success": False,
                "error": {
                    "code": "PASSWORD_CHANGE_FAILED",
                    "message": "Failed to change password"
                }
            }
        )


@router.post(
    "/password-strength",
    response_model=PasswordStrengthResponse,
    summary="Check password strength",
    description="Evaluate password strength without storing it.",
)
async def check_password_strength(password: str):
    """Check password strength for real-time feedback during registration."""
    score, label = auth_service.get_password_strength(password)
    return {"success": True, "score": score, "label": label}