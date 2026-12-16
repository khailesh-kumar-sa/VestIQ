"""Authentication endpoints: register, login, logout."""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import CustomerProfile, RevokedToken, Role, User
from backend.schemas import (
    AuthTokenResponse,
    CustomerProfileOut,
    UserLoginRequest,
    UserOut,
    UserRegisterRequest,
)
from backend.security import (
    bearer_scheme,
    create_access_token,
    decode_access_token,
    get_current_user,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def serialize_user(user: User) -> UserOut:
    prof = user.profile
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role.name if user.role else "customer",
        is_active=user.is_active,
        created_at=user.created_at,
        profile=CustomerProfileOut(
            preferred_size=prof.preferred_size,
            preferred_style=prof.preferred_style,
            preferred_colors=prof.preferred_colors or [],
            skin_tone_category=prof.skin_tone_category,
            budget_min=prof.budget_min,
            budget_max=prof.budget_max,
            updated_at=prof.updated_at,
        )
        if prof
        else None,
    )


@router.post("/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
def register_customer(payload: UserRegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    customer_role = db.query(Role).filter(Role.name == "customer").first()
    if not customer_role:
        customer_role = Role(name="customer", description="Standard VESTIQ customer")
        db.add(customer_role)
        db.flush()

    user = User(
        email=payload.email,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        role_id=customer_role.id,
        is_active=True,
    )
    db.add(user)
    db.flush()

    profile = CustomerProfile(
        user_id=user.id,
        preferred_size="M",
        preferred_style="Modern Minimalist",
        preferred_colors=[],
    )
    db.add(profile)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.email, customer_role.name)
    return AuthTokenResponse(access_token=token, user=serialize_user(user))


@router.post("/login", response_model=AuthTokenResponse)
def login(payload: UserLoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated.",
        )

    role_name = user.role.name if user.role else "customer"
    token = create_access_token(user.id, user.email, role_name)
    return AuthTokenResponse(access_token=token, user=serialize_user(user))


@router.post("/logout")
def logout(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if credentials and credentials.credentials:
        payload = decode_access_token(credentials.credentials)
        jti = payload.get("jti")
        if jti and not db.query(RevokedToken).filter(RevokedToken.jti == jti).first():
            db.add(RevokedToken(jti=jti))
            db.commit()
    return {"message": f"Logged out {current_user.email} successfully."}
