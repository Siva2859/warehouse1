import os
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import User, ActivityLog
from ..schemas import (
    UserLogin,
    UserResponse,
    UserProfileUpdate,
    UserPasswordChange,
    UserCreateAdmin,
    TokenResponse
)
from ..auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_user,
    require_roles,
    seed_default_admin
)

router = APIRouter(prefix="/api/auth", tags=["Authentication & Profile"])

# Environment-aware cookie security configuration
ENVIRONMENT = os.environ.get("ENVIRONMENT", os.environ.get("ENV", "development")).lower()
is_production = ENVIRONMENT in ["production", "prod"] or bool(os.environ.get("RAILWAY_ENVIRONMENT"))
cookie_secure = is_production or os.environ.get("COOKIE_SECURE", "false").lower() == "true"


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLogin, response: Response, db: Session = Depends(get_db)):
    """
    Authenticates user with username or email and returns a signed JWT access token.
    """
    # Ensure default admin exists if database is newly initialized
    seed_default_admin(db)

    identifier = payload.username_or_email.strip().lower()
    user = db.query(User).filter(
        (User.email.ilike(identifier)) | (User.username.ilike(identifier))
    ).first()

    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email/username or password. Please try again."
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account has been suspended or deactivated."
        )

    user.last_login = datetime.utcnow()
    db.commit()
    db.refresh(user)

    # Issue JWT token
    token = create_access_token(data={"sub": str(user.id), "username": user.username, "role": user.role})

    # Set secure HttpOnly cookie for browser sessions
    response.set_cookie(
        key="warehouseiq_token",
        value=token,
        httponly=True,
        secure=cookie_secure,
        max_age=86400 * 7,
        samesite="lax"
    )

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=UserResponse.model_validate(user)
    )


@router.post("/logout")
def logout(response: Response):
    """
    Invalidates client session and clears authentication cookies.
    """
    response.delete_cookie(
        key="warehouseiq_token",
        httponly=True,
        secure=cookie_secure,
        samesite="lax"
    )
    return {
        "success": True,
        "message": "Signed out successfully."
    }


@router.get("/me", response_model=UserResponse)
def get_current_user_profile(current_user: User = Depends(get_current_user)):
    """
    Returns the currently authenticated user's profile details.
    """
    return UserResponse.model_validate(current_user)


@router.put("/profile", response_model=UserResponse)
def update_profile(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Updates the authenticated user's personal details and notification preferences.
    """
    if payload.first_name is not None:
        current_user.first_name = payload.first_name.strip()
    if payload.last_name is not None:
        current_user.last_name = payload.last_name.strip()
    if payload.email is not None and payload.email.strip():
        new_email = payload.email.strip().lower()
        if new_email != current_user.email:
            existing = db.query(User).filter(User.email == new_email).first()
            if existing:
                raise HTTPException(status_code=400, detail="Email address is already in use by another account.")
            current_user.email = new_email

    if payload.notification_critical_stockout is not None:
        current_user.notification_critical_stockout = payload.notification_critical_stockout
    if payload.notification_orders_at_risk is not None:
        current_user.notification_orders_at_risk = payload.notification_orders_at_risk
    if payload.notification_exception_alerts is not None:
        current_user.notification_exception_alerts = payload.notification_exception_alerts
    if payload.notification_daily_summary is not None:
        current_user.notification_daily_summary = payload.notification_daily_summary

    current_user.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(current_user)

    return UserResponse.model_validate(current_user)


@router.post("/change-password")
def change_password(
    payload: UserPasswordChange,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Changes password after verifying the user's current password.
    """
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password verification failed. Please verify your existing password."
        )

    if len(payload.new_password.strip()) < 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be at least 6 characters in length."
        )

    current_user.password_hash = hash_password(payload.new_password)
    current_user.updated_at = datetime.utcnow()
    db.commit()

    return {
        "success": True,
        "message": "Password changed successfully."
    }


@router.get("/users", response_model=List[UserResponse])
def list_users(
    current_user: User = Depends(require_roles(["ADMIN"])),
    db: Session = Depends(get_db)
):
    """
    Lists all users in the system. Restricted strictly to ADMIN users.
    """
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [UserResponse.model_validate(u) for u in users]


@router.post("/users", response_model=UserResponse, status_code=201)
def create_user(
    payload: UserCreateAdmin,
    current_user: User = Depends(require_roles(["ADMIN"])),
    db: Session = Depends(get_db)
):
    """
    Creates a new user account with a specific role. Restricted strictly to ADMIN users.
    """
    username = payload.username.strip()
    email = payload.email.strip().lower()

    if db.query(User).filter(User.username == username).first():
        raise HTTPException(status_code=400, detail=f"Username '{username}' already exists.")
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=400, detail=f"Email '{email}' already registered.")

    allowed_roles = ["ADMIN", "MANAGER", "OPERATOR", "VIEWER"]
    role = payload.role.strip().upper()
    if role not in allowed_roles:
        raise HTTPException(status_code=400, detail=f"Invalid role. Allowed roles: {', '.join(allowed_roles)}")

    new_user = User(
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
        username=username,
        email=email,
        password_hash=hash_password(payload.password),
        role=role,
        is_active=True,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    log = ActivityLog(
        action_type="USER_CREATED",
        description=f"New user {new_user.username} ({new_user.role}) created by admin {current_user.username}."
    )
    db.add(log)
    db.commit()

    return UserResponse.model_validate(new_user)
