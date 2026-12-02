"""
Password hashing utilities using Argon2 (preferred) with bcrypt fallback.
Also provides SHA-256 hashing for refresh tokens.
"""

import os
import logging
import hashlib
from typing import Tuple

logger = logging.getLogger(__name__)

# Try to import argon2, fall back to bcrypt
try:
    from argon2 import PasswordHasher
    from argon2.exceptions import VerifyMismatchError
    ARGON2_AVAILABLE = True
    ph = PasswordHasher(
        time_cost=3,        # Iterations
        memory_cost=65536,  # 64 MB
        parallelism=4,      # Threads
        hash_len=32,
        salt_len=16
    )
    logger.info("Using Argon2 for password hashing")
except ImportError:
    ARGON2_AVAILABLE = False
    try:
        import bcrypt
        BCRYPT_AVAILABLE = True
        logger.info("Using bcrypt for password hashing (argon2 not available)")
    except ImportError:
        BCRYPT_AVAILABLE = False
        logger.warning("Neither argon2 nor bcrypt available - password hashing will fail")


def hash_password(password: str) -> str:
    """
    Hash a password using Argon2 (preferred) or bcrypt (fallback).

    Args:
        password: Plain text password

    Returns:
        Hashed password string

    Raises:
        RuntimeError: If no hashing library is available
    """
    if not password:
        raise ValueError("Password cannot be empty")

    if ARGON2_AVAILABLE:
        return ph.hash(password)
    elif BCRYPT_AVAILABLE:
        # bcrypt requires bytes
        salt = bcrypt.gensalt(rounds=12)
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
    else:
        raise RuntimeError("No password hashing library available. Install argon2-cffi or bcrypt.")


def verify_password(password: str, password_hash: str) -> bool:
    """
    Verify a password against a hash.

    Args:
        password: Plain text password to verify
        password_hash: Stored password hash

    Returns:
        True if password matches, False otherwise
    """
    if not password or not password_hash:
        return False

    if ARGON2_AVAILABLE:
        try:
            ph.verify(password_hash, password)
            return True
        except VerifyMismatchError:
            return False
        except Exception as e:
            logger.error(f"Argon2 verification error: {e}")
            return False
    elif BCRYPT_AVAILABLE:
        try:
            return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))
        except Exception as e:
            logger.error(f"Bcrypt verification error: {e}")
            return False
    else:
        logger.error("No password hashing library available for verification")
        return False


def hash_sha256(token: str) -> str:
    """
    Hash a token using SHA-256.

    Args:
        token: Token to hash

    Returns:
        Hex-encoded SHA-256 hash
    """
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


def verify_sha256(token: str, token_hash: str) -> bool:
    """
    Verify a token against a SHA-256 hash.

    Args:
        token: Plain text token
        token_hash: Stored SHA-256 hash

    Returns:
        True if token matches hash, False otherwise
    """
    if not token or not token_hash:
        return False
    expected_hash = hashlib.sha256(token.encode('utf-8')).hexdigest()
    return expected_hash == token_hash


def needs_rehash(password_hash: str) -> bool:
    """
    Check if a password hash needs to be rehashed (e.g., parameters changed).

    Args:
        password_hash: Existing password hash

    Returns:
        True if rehash is recommended
    """
    if ARGON2_AVAILABLE:
        try:
            return ph.check_needs_rehash(password_hash)
        except Exception:
            return False
    elif BCRYPT_AVAILABLE:
        # For bcrypt, check if rounds are sufficient (we use 12)
        try:
            # bcrypt hash format: $2b$12$...
            parts = password_hash.split('$')
            if len(parts) >= 4:
                rounds = int(parts[3])
                return rounds < 12
        except Exception:
            pass
        return False
    return False


def get_password_strength(password: str) -> Tuple[int, str]:
    """
    Calculate password strength score (0-4) and label.

    Args:
        password: Password to evaluate

    Returns:
        Tuple of (score, label)
    """
    if not password:
        return 0, "Very Weak"

    score = 0
    if len(password) >= 8:
        score += 1
    if len(password) >= 12:
        score += 1
    if any(c.isupper() for c in password):
        score += 1
    if any(c.islower() for c in password):
        score += 1
    if any(c.isdigit() for c in password):
        score += 1
    if any(not c.isalnum() for c in password):
        score += 1

    # Cap at 4
    score = min(score, 4)

    labels = ["Very Weak", "Weak", "Fair", "Strong", "Very Strong"]
    return score, labels[score]