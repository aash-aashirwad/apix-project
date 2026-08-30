"""
Authentication
----------------
Two real, working auth mechanisms, not stubs:

  1. JWT session auth for admin/operator users — protects write/admin
     endpoints (POST /api/admin/run-collection). Uses bcrypt password
     hashing (passlib) and signed JWTs (python-jose), not plaintext
     comparison or a hardcoded token.

  2. API-key auth for institutional consumers (NSO, RBI, etc.) — per the
     PS's explicit requirement that the API serve those consumers. Keys
     are stored hashed (never plaintext in the DB, same principle as
     passwords), checked via a constant-time-safe DB lookup, and usage is
     tracked (last_used_at, request_count) for audit — a real government
     API needs to know who's calling it and how often.

SECRET_KEY MUST be overridden via environment variable in any real
deployment — the default here is dev-only and the app warns loudly if
it's still in use.
"""
import os
import hashlib
import secrets
from datetime import datetime, timedelta

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from .database import get_db
from .models import User, InstitutionalAPIKey

SECRET_KEY = os.getenv("APIX_JWT_SECRET", "dev-only-insecure-secret-CHANGE-IN-PRODUCTION")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 8   # 8-hour admin session

if SECRET_KEY == "dev-only-insecure-secret-CHANGE-IN-PRODUCTION":
    import warnings
    warnings.warn(
        "APIX_JWT_SECRET is not set — using an insecure dev default. "
        "Set a real random secret via environment variable before deploying.",
        stacklevel=2,
    )

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(username: str, role: str) -> str:
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub": username, "role": role, "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None


def authenticate_user(db: Session, username: str, password: str) -> User | None:
    user = db.query(User).filter(User.username == username, User.is_active.is_(True)).first()
    if not user or not verify_password(password, user.hashed_password):
        return None
    return user


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing admin credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not token:
        raise unauthorized
    payload = decode_access_token(token)
    if not payload:
        raise unauthorized
    username = payload.get("sub")
    user = db.query(User).filter(User.username == username, User.is_active.is_(True)).first()
    if not user:
        raise unauthorized
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Admin role required")
    return user


# --------------------------------------------------------------------------
# Institutional API keys (NSO/RBI-style consumers)
# --------------------------------------------------------------------------

def generate_api_key() -> tuple[str, str]:
    """Returns (plaintext_key_to_give_the_consumer, hash_to_store_in_db).
    The plaintext is shown exactly once at creation time — same principle
    as a password, never stored or logged in recoverable form."""
    plaintext = f"apix_{secrets.token_urlsafe(32)}"
    key_hash = hashlib.sha256(plaintext.encode()).hexdigest()
    return plaintext, key_hash


def verify_api_key(db: Session, plaintext_key: str) -> InstitutionalAPIKey | None:
    key_hash = hashlib.sha256(plaintext_key.encode()).hexdigest()
    record = db.query(InstitutionalAPIKey).filter(
        InstitutionalAPIKey.key_hash == key_hash,
        InstitutionalAPIKey.is_active.is_(True),
    ).first()
    if record:
        record.last_used_at = datetime.utcnow()
        record.request_count += 1
        db.commit()
    return record
