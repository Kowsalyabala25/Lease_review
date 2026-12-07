import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import get_db
from models.database_models import User
from schemas.auth_schemas import UserRegisterRequest, UserLoginRequest, UserResponse, TokenResponse
from services.security import hash_password, verify_password, create_access_token, require_authenticated_user
from api.policies import init_default_policies_if_empty

router = APIRouter(prefix="/auth", tags=["Authentication & Isolation"])


@router.post("/register", response_model=TokenResponse)
def register_user(payload: UserRegisterRequest, db: Session = Depends(get_db)):
    email_clean = payload.email.strip().lower()
    if db.query(User).filter(User.email == email_clean).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email is already registered.")

    allowed_roles = {"ADMIN", "LEGAL_REVIEWER", "VIEWER"}
    role = payload.role.upper() if payload.role.upper() in allowed_roles else "LEGAL_REVIEWER"
    company_clean = payload.company_id.strip().lower().replace(" ", "_") or "default_org"

    user = User(
        id=str(uuid.uuid4()),
        email=email_clean,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        company_id=company_clean,
        role=role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # Seed isolated company standards for this company workspace
    init_default_policies_if_empty(db, company_id=company_clean)

    token = create_access_token(user)
    return TokenResponse(access_token=token, user=UserResponse.model_validate(user))


@router.post("/login", response_model=TokenResponse)
def login_user(payload: UserLoginRequest, db: Session = Depends(get_db)):
    email_clean = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email_clean).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

    init_default_policies_if_empty(db, company_id=user.company_id)
    token = create_access_token(user)
    return TokenResponse(access_token=token, user=UserResponse.model_validate(user))


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(require_authenticated_user)):
    return current_user
