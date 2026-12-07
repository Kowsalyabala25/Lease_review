import re
from datetime import datetime, timedelta
from typing import Optional
from fastapi import Depends, HTTPException, Header, status
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from config import settings
from database import get_db
from models.database_models import User

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(user: User, expires_delta: Optional[timedelta] = None) -> str:
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    payload = {
        "sub": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "company_id": user.company_id,
        "role": user.role,
        "exp": expire,
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def get_optional_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db)
) -> Optional[User]:
    """
    Validate Bearer JWT if provided. Invalid/expired tokens always return 401.
    Unauthenticated requests return None and are scoped strictly to 'default_org'.
    """
    if not authorization:
        return None
    if not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header format. Expected 'Bearer <token>'."
        )
    token = authorization.split(" ", 1)[1].strip()
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        user_id: Optional[str] = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token payload.")
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired authentication token.")

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authenticated user not found.")
    return user


def get_active_company_id(user: Optional[User] = Depends(get_optional_user)) -> str:
    """Resolve the active tenant/company namespace for strict data isolation."""
    return user.company_id if user else settings.DEFAULT_COMPANY_ID


def require_authenticated_user(user: Optional[User] = Depends(get_optional_user)) -> User:
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")
    return user


def require_reviewer_role(user: Optional[User] = Depends(get_optional_user)) -> Optional[User]:
    """Ensure VIEWER role cannot mutate reviews or policies when logged in."""
    if user and user.role == "VIEWER":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions: VIEWER role is read-only."
        )
    return user


def mask_sensitive_log_text(text: str) -> str:
    """Redact SSN/EIN/account numbers before writing debug logs."""
    masked = re.sub(r"\b\d{3}-\d{2}-\d{4}\b", "***-**-****", text)
    masked = re.sub(r"\b\d{9,16}\b", "[REDACTED_NUMBER]", masked)
    return masked
