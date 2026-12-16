"""Password hashing, JWT creation and the current-user dependency."""

import os
from datetime import datetime, timedelta, timezone

import jwt
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import models
from db import get_db

load_dotenv()

# The secret key signs every token. It must stay private, so it lives in .env
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY is not set. Check your .env file.")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

# Argon2 password hasher: passwords are never stored in plain text
password_hash = PasswordHash.recommended()

# Tells FastAPI (and Swagger's "Authorize" button) where to get a token
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def hash_password(password: str) -> str:
    """Return a secure hash of the given plain-text password.

    This is CPU-heavy, so async code calls it through asyncio.to_thread.
    """
    return password_hash.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Check a plain-text password against its stored hash (CPU-heavy as well)."""
    return password_hash.verify(plain_password, hashed_password)


def create_access_token(username: str) -> str:
    """Create a signed JWT that identifies the user and expires automatically."""
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub": username, "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


async def get_current_user(
    token: str = Depends(oauth2_scheme), db: AsyncSession = Depends(get_db)
) -> models.User:
    """FastAPI dependency: return the logged-in user or raise 401.

    A missing token is rejected by oauth2_scheme itself (401). Here we handle
    tokens that are invalid, expired, or belong to a user that no longer exists.
    """
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except InvalidTokenError:  # bad signature, malformed or expired token
        raise credentials_error

    username = payload.get("sub")
    if username is None:
        raise credentials_error

    user = await db.scalar(select(models.User).where(models.User.username == username))
    if user is None:
        raise credentials_error
    return user
