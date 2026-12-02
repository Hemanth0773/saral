"""
Authentication service for user registration, login, and session management.
"""

import uuid
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.core.password import hash_password, verify_password, get_password_strength, hash_sha256, verify_sha256
from app.core.config import settings
from app.db.models import User
from app.core.logging import get_logger
import secrets

logger = get_logger(__name__)

# JWT configuration
JWT_SECRET_KEY = getattr(settings, 'JWT_SECRET_KEY', None)
if not JWT_SECRET_KEY:
    # Generate a secure default for development
    import secrets
    JWT_SECRET_KEY = secrets.token_urlsafe(32)
    logger.warning("JWT_SECRET_KEY not set in config, using generated key. Set in production!")

JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 30

# Token types
TOKEN_TYPE_ACCESS = "access"
TOKEN_TYPE_REFRESH = "refresh"


class AuthError(Exception):
    """Base authentication error."""
    pass


class UserAlreadyExistsError(AuthError):
    """Raised when registering with an existing email."""
    pass


class InvalidCredentialsError(AuthError):
    """Raised when login credentials are invalid."""
    pass


class AccountLockedError(AuthError):
    """Raised when account is temporarily locked."""
    pass


class TokenError(AuthError):
    """Raised when token is invalid or expired."""
    pass


def create_access_token(user_id: str, email: str) -> str:
    """
    Create a short-lived access token.

    Args:
        user_id: User's UUID
        email: User's email

    Returns:
        Encoded JWT access token
    """
    import jwt

    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "email": email,
        "type": TOKEN_TYPE_ACCESS,
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def create_refresh_token(user_id: str, email: str) -> str:
    """
    Create a long-lived refresh token.

    Args:
        user_id: User's UUID
        email: User's email

    Returns:
        Encoded JWT refresh token
    """
    import jwt

    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "email": email,
        "type": TOKEN_TYPE_REFRESH,
        "iat": now,
        "exp": now + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
    }
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> Dict[str, Any]:
    """
    Decode and validate a JWT token.

    Args:
        token: JWT token string

    Returns:
        Decoded token payload

    Raises:
        TokenError: If token is invalid or expired
    """
    import jwt

    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise TokenError("Token has expired")
    except jwt.InvalidTokenError as e:
        raise TokenError(f"Invalid token: {str(e)}")


def verify_access_token(token: str) -> Dict[str, Any]:
    """
    Verify an access token.

    Args:
        token: JWT access token

    Returns:
        Decoded token payload

    Raises:
        TokenError: If token is invalid, expired, or not an access token
    """
    payload = decode_token(token)
    if payload.get("type") != TOKEN_TYPE_ACCESS:
        raise TokenError("Invalid token type")
    return payload


def verify_refresh_token(token: str) -> Dict[str, Any]:
    """
    Verify a refresh token.

    Args:
        token: JWT refresh token

    Returns:
        Decoded token payload

    Raises:
        TokenError: If token is invalid, expired, or not a refresh token
    """
    payload = decode_token(token)
    if payload.get("type") != TOKEN_TYPE_REFRESH:
        raise TokenError("Invalid token type")
    return payload


def register_user(
    db: Session,
    full_name: str,
    email: str,
    password: str
) -> Tuple[User, str, str]:
    """
    Register a new user.

    Args:
        db: Database session
        full_name: User's full name
        email: User's email address
        password: Plain text password

    Returns:
        Tuple of (User, access_token, refresh_token)

    Raises:
        UserAlreadyExistsError: If email is already registered
        ValueError: If validation fails
    """
    # Validate inputs
    if not full_name or not full_name.strip():
        raise ValueError("Full name is required")
    if not email or not email.strip():
        raise ValueError("Email is required")
    if not password:
        raise ValueError("Password is required")

    email = email.strip().lower()

    # Check password strength
    strength_score, _ = get_password_strength(password)
    if strength_score < 2:  # At least "Fair"
        raise ValueError("Password is too weak. Use at least 8 characters with mixed case, numbers, and symbols.")

    # Hash password
    password_hash = hash_password(password)

    # Create user
    user = User(
        id=uuid.uuid4().hex,
        full_name=full_name.strip(),
        email=email,
        password_hash=password_hash,
        is_active=True,
        is_verified=False,  # Email verification would be implemented separately
    )

    try:
        db.add(user)
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise UserAlreadyExistsError("An account with this email already exists")

    # Create tokens
    access_token = create_access_token(user.id, user.email)
    refresh_token = create_refresh_token(user.id, user.email)

    # Store refresh token hash for rotation
    user.refresh_token_hash = hash_sha256(refresh_token)
    db.commit()

    logger.info(f"User registered: {user.email} (id: {user.id})")
    return user, access_token, refresh_token


def login_user(
    db: Session,
    email: str,
    password: str
) -> Tuple[User, str, str]:
    """
    Authenticate a user and create new tokens.

    Args:
        db: Database session
        email: User's email address
        password: Plain text password

    Returns:
        Tuple of (User, access_token, refresh_token)

    Raises:
        InvalidCredentialsError: If credentials are invalid
        AccountLockedError: If account is locked
    """
    if not email or not password:
        raise InvalidCredentialsError("Email and password are required")

    email = email.strip().lower()

    user = db.query(User).filter(User.email == email).first()

    if not user:
        logger.warning(f"Login attempt with non-existent email: {email}")
        raise InvalidCredentialsError("Invalid email or password")

    if not user.is_active:
        raise InvalidCredentialsError("Account is deactivated")

    # Check if account is locked
    if user.locked_until and user.locked_until > datetime.now(timezone.utc):
        raise AccountLockedError("Account temporarily locked due to failed attempts. Try again later.")

    # Verify password
    if not verify_password(password, user.password_hash):
        # Increment failed attempts
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= 5:
            user.locked_until = datetime.now(timezone.utc) + timedelta(minutes=15)
            logger.warning(f"Account locked for {email} after {user.failed_login_attempts} failed attempts")
        db.commit()
        raise InvalidCredentialsError("Invalid email or password")

    # Reset failed attempts on successful login
    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = datetime.now(timezone.utc)

    # Create tokens
    access_token = create_access_token(user.id, user.email)
    refresh_token = create_refresh_token(user.id, user.email)

    # Store refresh token hash for rotation
    user.refresh_token_hash = hash_sha256(refresh_token)
    db.commit()

    logger.info(f"User logged in: {user.email} (id: {user.id})")
    return user, access_token, refresh_token


def get_user_by_id(db: Session, user_id: str) -> Optional[User]:
    """Get user by ID."""
    return db.query(User).filter(User.id == user_id).first()


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    """Get user by email."""
    return db.query(User).filter(User.email == email.lower()).first()


def update_user_profile(
    db: Session,
    user_id: str,
    full_name: Optional[str] = None,
    preferred_language: Optional[str] = None,
    profile_picture_url: Optional[str] = None,
) -> User:
    """
    Update user profile information.

    Args:
        db: Database session
        user_id: User's UUID
        full_name: New full name (optional)
        preferred_language: New preferred language (optional)
        profile_picture_url: New profile picture URL (optional)

    Returns:
        Updated User object

    Raises:
        ValueError: If user not found
    """
    user = get_user_by_id(db, user_id)
    if not user:
        raise ValueError("User not found")

    if full_name is not None:
        user.full_name = full_name.strip()
    if preferred_language is not None:
        user.preferred_language = preferred_language
    if profile_picture_url is not None:
        user.profile_picture_url = profile_picture_url

    user.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)

    logger.info(f"Profile updated for user: {user.email} (id: {user.id})")
    return user


def change_password(
    db: Session,
    user_id: str,
    current_password: str,
    new_password: str
) -> bool:
    """
    Change user's password.

    Args:
        db: Database session
        user_id: User's UUID
        current_password: Current plain text password
        new_password: New plain text password

    Returns:
        True if password was changed

    Raises:
        ValueError: If user not found or current password is incorrect
    """
    user = get_user_by_id(db, user_id)
    if not user:
        raise ValueError("User not found")

    if not verify_password(current_password, user.password_hash):
        raise ValueError("Current password is incorrect")

    # Validate new password strength
    strength_score, _ = get_password_strength(new_password)
    if strength_score < 2:
        raise ValueError("New password is too weak. Use at least 8 characters with mixed case, numbers, and symbols.")

    # Hash and update
    user.password_hash = hash_password(new_password)
    user.updated_at = datetime.now(timezone.utc)
    db.commit()

    logger.info(f"Password changed for user: {user.email} (id: {user.id})")
    return True


def refresh_access_token(db: Session, refresh_token: str) -> Tuple[str, str]:
    """
    Create new access and refresh tokens from a valid refresh token.
    Implements refresh token rotation with reuse detection.

    Args:
        db: Database session
        refresh_token: Valid refresh token

    Returns:
        Tuple of (new_access_token, new_refresh_token)

    Raises:
        TokenError: If refresh token is invalid, expired, or reused
    """
    payload = verify_refresh_token(refresh_token)
    user_id = payload["sub"]
    email = payload["email"]

    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.is_active:
        raise TokenError("User not found or deactivated")

    # Verify refresh token against stored hash
    if not user.refresh_token_hash or not verify_sha256(refresh_token, user.refresh_token_hash):
        # Possible token reuse attack - invalidate all tokens for this user
        user.refresh_token_hash = None
        db.commit()
        raise TokenError("Invalid refresh token - possible reuse detected")

    # Create new tokens
    new_access = create_access_token(user_id, email)
    new_refresh = create_refresh_token(user_id, email)

    # Store new refresh token hash (rotation)
    user.refresh_token_hash = hash_sha256(new_refresh)
    db.commit()

    return new_access, new_refresh