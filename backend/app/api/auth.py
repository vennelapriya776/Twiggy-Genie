import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import (
    UserRegister,
    UserLogin,
    UserResponse,
    TokenResponse,
    EvalTokenRequest,
    EvalTokenResponse,
)
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)


router = APIRouter(prefix="/api", tags=["Authentication"])

# Test locations for evaluation users only (city centres)
EVAL_CITY_CENTRES = {
    "bengaluru": (12.9716, 77.5946),
    "hyderabad": (17.3850, 78.4867),
}

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_access_token(credentials.credentials)

    if not payload or not payload.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
        )

    try:
        user_id = int(payload["sub"])
    except (ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid access token subject",
        )

    user = db.query(User).filter(User.id == user_id).first()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account not found",
        )

    return user


@router.post(
    "/auth/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    data: UserRegister,
    db: Session = Depends(get_db),
):
    email = data.email.strip().lower()

    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    user = User(
        email=email,
        full_name=data.full_name.strip(),
        hashed_password=hash_password(data.password),
        city=data.city.strip(),
        address=data.address,
        latitude=data.latitude,
        longitude=data.longitude,
        diet=data.diet,
        allergens=data.allergens,
        default_budget=data.default_budget,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


@router.post("/auth/login", response_model=TokenResponse)
def login_user(
    data: UserLogin,
    db: Session = Depends(get_db),
):
    email = data.email.strip().lower()

    user = db.query(User).filter(
        User.email == email
    ).first()

    if not user or not verify_password(
        data.password,
        user.hashed_password,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )

    access_token = create_access_token({
        "sub": str(user.id)
    })

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }


@router.post("/eval/token", response_model=EvalTokenResponse)
def create_eval_token(
    data: EvalTokenRequest,
    db: Session = Depends(get_db),
):
    lat, lng = EVAL_CITY_CENTRES.get(
        data.city.strip().lower(), (None, None)
    )

    user = User(
        email=f"eval_{secrets.token_hex(12)}@twiggy.local",
        full_name="Evaluation User",
        hashed_password=hash_password(secrets.token_urlsafe(32)),
        city=data.city.strip(),
        address=data.address or f"Evaluation Address, {data.city.strip()}",
        latitude=data.latitude if data.latitude is not None else lat,
        longitude=data.longitude if data.longitude is not None else lng,
        diet=data.diet,
        allergens=data.allergens,
        default_budget=data.budget,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token({
        "sub": str(user.id),
        "type": "evaluation",
    })

    return {"token": token}