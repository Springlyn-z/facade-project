"""
Auth routes: user registration and login.
"""

import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from auth import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from database import get_db
from models.user import User
from schemas.user import Token, UserCreate, UserLogin, UserOut

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Auth"])


# ── Register ──────────────────────────────────────────────────────────────


@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    summary="User registration",
)
def register(body: UserCreate, db: Session = Depends(get_db)):
    """Register a new user.

    Username and email must be unique; the password is hashed with bcrypt before storage.
    """
    # Check for duplicate username
    if db.query(User).filter(User.username == body.username).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already taken",
        )

    # Check for duplicate email
    if db.query(User).filter(User.email == body.email).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    # Create user
    user = User(
        username=body.username,
        email=body.email,
        hashed_password=hash_password(body.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    logger.info("New user registered: id=%d username=%s email=%s", user.id, user.username, user.email)
    return user


# ── Login ──────────────────────────────────────────────────────────────


@router.post(
    "/login",
    response_model=Token,
    summary="User login",
)
def login(body: UserLogin, db: Session = Depends(get_db)):
    """Authenticate with username and password, returns a JWT access token.

    Token expires in 30 minutes by default; configure via ``ACCESS_TOKEN_EXPIRE_MINUTES``.
    """
    user = db.query(User).filter(User.username == body.username).first()
    if not user or not verify_password(body.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    token = create_access_token(user.id)
    logger.info("User logged in: id=%d username=%s", user.id, user.username)
    return Token(access_token=token)


# ── Get Current User Info ─────────────────────────────────────────────


@router.get(
    "/me",
    response_model=UserOut,
    summary="Get current user info (auth required)",
)
def me(current_user: User = Depends(get_current_user)):
    """Return the currently authenticated user's information. Useful for token validation."""
    return current_user
