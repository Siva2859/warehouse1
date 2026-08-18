import os
import bcrypt
import jwt
from datetime import datetime, timedelta
from typing import Optional, List
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from .database import get_db, SessionLocal
from .models import User

# Environment & Secret Key Configuration
ENVIRONMENT = os.environ.get("ENVIRONMENT", os.environ.get("ENV", "development")).lower()
is_production = ENVIRONMENT in ["production", "prod"] or bool(os.environ.get("RAILWAY_ENVIRONMENT"))

_RAW_SECRET = os.environ.get("SECRET_KEY")
DEV_FALLBACK_SECRET = "warehouseiq-dev-insecure-secret-key-change-in-production-2026"

_RAW_ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")
DEV_FALLBACK_PASSWORD = "admin12345"

if is_production:
    if not _RAW_SECRET or _RAW_SECRET == DEV_FALLBACK_SECRET or "dev" in _RAW_SECRET.lower():
        raise RuntimeError(
            "CRITICAL SECURITY CONFIGURATION ERROR: SECRET_KEY environment variable is required in production mode. "
            "Set a strong, random SECRET_KEY in your cloud environment settings."
        )
    if not _RAW_ADMIN_PASSWORD or _RAW_ADMIN_PASSWORD == DEV_FALLBACK_PASSWORD:
        raise RuntimeError(
            "CRITICAL SECURITY CONFIGURATION ERROR: ADMIN_PASSWORD environment variable is required in production mode. "
            "Do not use default credentials in production. Configure a strong ADMIN_PASSWORD in your cloud environment settings."
        )
    SECRET_KEY = _RAW_SECRET
    ADMIN_PASSWORD = _RAW_ADMIN_PASSWORD
else:
    SECRET_KEY = _RAW_SECRET if _RAW_SECRET else DEV_FALLBACK_SECRET
    ADMIN_PASSWORD = _RAW_ADMIN_PASSWORD if _RAW_ADMIN_PASSWORD else DEV_FALLBACK_PASSWORD

ALGORITHM = os.environ.get("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.environ.get("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))  # 24 hours

ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@warehouseiq.internal")
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_FIRST_NAME = os.environ.get("ADMIN_FIRST_NAME", "Warehouse")
ADMIN_LAST_NAME = os.environ.get("ADMIN_LAST_NAME", "Administrator")

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


def hash_password(password: str) -> str:
    """Securely hashes a password using bcrypt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plain-text password against a hashed password."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except Exception:
        return False


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Creates a signed JWT access token."""
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> Optional[dict]:
    """Decodes and validates a signed JWT token."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except Exception:
        return None


def get_token_from_request(request: Request) -> Optional[str]:
    """
    Extracts JWT token from Authorization header (Bearer <token>) or auth cookie.
    """
    # 1. Check Authorization Bearer Header
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        return auth_header[7:].strip()

    # 2. Check Cookie
    token_cookie = request.cookies.get("warehouseiq_token")
    if token_cookie:
        return token_cookie.strip()

    return None


def get_current_user(
    request: Request,
    db: Session = Depends(get_db)
) -> User:
    """
    Dependency that enforces authentication and returns the current active User.
    Raises HTTP 401 if missing, invalid, or expired.
    """
    token = get_token_from_request(request)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please sign in to WarehouseIQ.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session has expired or is invalid. Please sign in again.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload credentials.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    try:
        user = db.query(User).filter(User.id == int(user_id)).first()
    except (ValueError, TypeError):
        user = None

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account associated with this session no longer exists.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated. Please contact your system administrator."
        )

    return user


def get_optional_user(
    request: Request,
    db: Session = Depends(get_db)
) -> Optional[User]:
    """
    Returns the authenticated user if valid token exists, otherwise returns None.
    Does not raise 401 error.
    """
    token = get_token_from_request(request)
    if not token:
        return None

    payload = decode_access_token(token)
    if not payload:
        return None

    user_id = payload.get("sub")
    if not user_id:
        return None

    try:
        return db.query(User).filter(User.id == int(user_id)).first()
    except Exception:
        return None


def require_roles(allowed_roles: List[str]):
    """
    RBAC dependency factory that checks if current_user role is in allowed_roles.
    Raises 401 if unauthenticated, 403 Forbidden if role not authorized.
    """
    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role.upper() not in [r.upper() for r in allowed_roles]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access forbidden: Role '{current_user.role}' is not authorized to perform this operation. Required: {', '.join(allowed_roles)}."
            )
        return current_user
    return role_checker


def seed_default_admin(db: Session = None) -> User:
    """
    Seeds a default development/demo administrator account if none exists.
    Uses environment variables or safe defaults.
    """
    close_at_end = False
    if db is None:
        db = SessionLocal()
        close_at_end = True

    try:
        # Check if an admin exists
        existing_admin = db.query(User).filter(User.role == "ADMIN").first()
        if existing_admin:
            return existing_admin

        # Check by email or username
        existing_user = db.query(User).filter(
            (User.email == ADMIN_EMAIL) | (User.username == ADMIN_USERNAME)
        ).first()

        if existing_user:
            existing_user.role = "ADMIN"
            existing_user.is_active = True
            db.commit()
            return existing_user

        admin_user = User(
            first_name=ADMIN_FIRST_NAME,
            last_name=ADMIN_LAST_NAME,
            username=ADMIN_USERNAME,
            email=ADMIN_EMAIL,
            password_hash=hash_password(ADMIN_PASSWORD),
            role="ADMIN",
            is_active=True,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        db.add(admin_user)
        db.commit()
        db.refresh(admin_user)
        return admin_user
    finally:
        if close_at_end:
            db.close()
