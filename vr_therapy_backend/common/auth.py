"""
Authentication Utilities
Handles admin code verification, credential generation, and JWT tokens
"""

import secrets
import string
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import jwt
from passlib.context import CryptContext
import logging

from config import settings

logger = logging.getLogger(__name__)

ALGORITHM = "HS256"
if settings.JWT_SECRET_KEY:
    SECRET_KEY = settings.JWT_SECRET_KEY
else:
    SECRET_KEY = secrets.token_hex(32)
    logger.warning("JWT_SECRET_KEY is not set; using a temporary key until restart")

# Password context for bcrypt
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Bcrypt has a 72-byte limit, so we'll use 60 chars to be safe
MAX_PASSWORD_LENGTH = 60

class AuthenticationError(Exception):
    """Custom exception for authentication errors"""
    pass


def verify_admin_access_code(access_code: str) -> bool:
    """Check the admin access code from .env (refused when none is set)."""
    expected = settings.ADMIN_ACCESS_CODE
    if not expected:
        logger.error("ADMIN_ACCESS_CODE is not set; admin registration is disabled")
        return False
    return secrets.compare_digest(access_code.encode(), expected.encode())


def hash_password(password: str) -> str:
    """
    Hash password using bcrypt safely
    Bcrypt has a 72-byte limit, so we truncate to 60 characters for safety
    """
    # Ensure ASCII-only and truncate to safe length
    safe_password = password.encode("ascii", errors="ignore")[:MAX_PASSWORD_LENGTH].decode("ascii")
    return pwd_context.hash(safe_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify password against hash safely
    Apply same truncation as during hashing
    """
    # Apply same truncation as during hashing
    safe_password = plain_password.encode("ascii", errors="ignore")[:MAX_PASSWORD_LENGTH].decode("ascii")
    return pwd_context.verify(safe_password, hashed_password)


def generate_random_string(length: int, include_numbers: bool = True, 
                           include_special: bool = False) -> str:
    """
    Generate a random ASCII string
    
    Args:
        length: Length of string (will be capped at MAX_PASSWORD_LENGTH for passwords)
        include_numbers: Include digits
        include_special: Include special characters
    """
    chars = string.ascii_letters
    if include_numbers:
        chars += string.digits
    if include_special:
        chars += "!@#$%^&*"  # ASCII-safe special chars
    
    result = ''.join(secrets.choice(chars) for _ in range(length))
    return result


def generate_admin_credentials() -> Dict[str, str]:
    """
    Generate admin username and password
    Username: admin_XXXXX (5 random chars)
    Password: 16 character secure password (well under 72-byte bcrypt limit)
    """
    username = f"admin_{generate_random_string(5)}"
    # 16 characters is safe for bcrypt (well under 72 bytes)
    password = generate_random_string(16, include_special=True)
    
    return {
        "username": username,
        "password": password
    }


def generate_user_id() -> str:
    """
    Generate user ID with max 3 digits (001-999)
    Returns string like "001", "042", "999"

    IDs are short because users speak them at VR login. The caller must retry
    when the ID is already taken.
    """
    return f"{secrets.randbelow(999) + 1:03d}"


def generate_visitor_id() -> str:
    """Six digits, the same kind of number the headset gives. Hard to guess, easy to type."""
    return str(secrets.randbelow(900000) + 100000)


def generate_user_credentials(name: str) -> Dict[str, str]:
    """
    Generate user credentials
    Username: firstname_XXX (3 random chars)
    Password: 12 character password
    """
    # Extract first name (before space)
    first_name = name.split()[0].lower()
    
    # Clean first name (remove special chars)
    first_name = ''.join(c for c in first_name if c.isascii() and c.isalnum()) or "user"
    
    username = f"{first_name}_{generate_random_string(4).lower()}"
    password = generate_random_string(12, include_special=True)
    
    return {
        "username": username,
        "password": password
    }


def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """
    Create JWT access token
    """
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({
        "exp": expire,
        "iat": datetime.utcnow()
    })
    
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def decode_access_token(token: str) -> Dict[str, Any]:
    """
    Decode and verify JWT token
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise AuthenticationError("Token has expired")
    except jwt.InvalidTokenError:
        raise AuthenticationError("Invalid token")


def create_admin_token(admin_id: str, username: str) -> str:
    """Create JWT token for admin"""
    token_data = {
        "sub": admin_id,
        "username": username,
        "role": "admin",
        "type": "access"
    }
    return create_access_token(token_data)


def create_user_token(user_id: str, username: str, days: Optional[int] = None) -> str:
    """Create JWT token for user. Visitors have no password, so theirs lasts for days."""
    token_data = {
        "sub": user_id,
        "username": username,
        "role": "user",
        "type": "access"
    }
    return create_access_token(token_data, timedelta(days=days) if days else None)


def create_vr_token(user_id: str, name: str) -> str:
    """Create JWT token for a VR headset login"""
    return create_access_token({
        "sub": user_id,
        "username": name,
        "role": "vr",
        "type": "access"
    })


def verify_token_role(token: str, required_role: str) -> Dict[str, Any]:
    """
    Verify token and check if user has required role
    Returns decoded token data if valid
    """
    try:
        payload = decode_access_token(token)
        
        if payload.get("role") != required_role:
            raise AuthenticationError(f"Insufficient permissions. Required role: {required_role}")
        
        return payload
    
    except AuthenticationError:
        raise
    except Exception as e:
        logger.error(f"Token verification failed: {str(e)}")
        raise AuthenticationError("Token verification failed")


def get_current_user_from_token(token: str) -> Dict[str, Any]:
    """
    Extract current user information from token
    Returns: {user_id, username, role}
    """
    payload = decode_access_token(token)
    
    return {
        "user_id": payload.get("sub"),
        "username": payload.get("username"),
        "role": payload.get("role")
    }


# Token dependency for FastAPI
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

# Create security scheme for Swagger UI
security = HTTPBearer()

async def get_current_admin(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Dict[str, Any]:
    """
    FastAPI dependency to verify admin token
    Usage: admin = Depends(get_current_admin)
    """
    try:
        token = credentials.credentials
        payload = verify_token_role(token, "admin")
        return payload
    
    except AuthenticationError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Dict[str, Any]:
    """
    FastAPI dependency to verify user token
    Usage: user = Depends(get_current_user)
    """
    try:
        token = credentials.credentials
        payload = decode_access_token(token)
        
        # Allow both admin and user roles
        if payload.get("role") not in ["admin", "user"]:
            raise AuthenticationError("Invalid role")
        
        return payload
    
    except AuthenticationError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )


async def get_current_admin_or_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Dict[str, Any]:
    """
    FastAPI dependency that accepts both admin and user tokens
    Usage: current_user = Depends(get_current_admin_or_user)
    """
    return await get_current_user(credentials)


optional_security = HTTPBearer(auto_error=False)


async def get_optional_token(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(optional_security)
) -> Optional[Dict[str, Any]]:
    """Return the token payload, None when no token was sent, 401 when invalid."""
    if credentials is None:
        return None
    try:
        return decode_access_token(credentials.credentials)
    except AuthenticationError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))


async def require_token(
    payload: Optional[Dict[str, Any]] = Depends(get_optional_token)
) -> Dict[str, Any]:
    """Require any valid token (admin, dashboard user or VR user)."""
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required"
        )
    return payload


def ensure_can_access_user(payload: Dict[str, Any], user_id: str) -> None:
    """Admins may read any user's data; everyone else only their own."""
    if payload.get("role") != "admin" and payload.get("sub") != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
