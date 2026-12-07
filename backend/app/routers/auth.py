from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.rate_limit import limiter
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import CandidateProfile, User
from app.schemas.auth import (
    AuthTokenResponse,
    LoginRequest,
    ProfileSchema,
    ProfileUpdateRequest,
    RegisterRequest,
    UserResponse,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _serialize_user(user: User) -> UserResponse:
    profile = user.profile
    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        created_at=user.created_at,
        profile=ProfileSchema(
            headline=profile.headline if profile else None,
            current_role_title=profile.current_role_title if profile else None,
            target_role=profile.target_role if profile else None,
            years_of_experience=float(profile.years_of_experience) if profile else 0.0,
            preferred_difficulty=profile.preferred_difficulty if profile else "Medium",
            skills=list(profile.skills_json or []) if profile else [],
            bio=profile.bio if profile else None,
        ),
    )


@router.post("/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")
def register_candidate(
    request: Request,
    payload: RegisterRequest,
    db: Session = Depends(get_db),
):
    normalized_email = payload.email.strip().lower()
    existing = db.query(User).filter(User.email == normalized_email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=normalized_email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        is_active=True,
    )
    db.add(user)
    db.flush()

    profile = CandidateProfile(
        user_id=user.id,
        target_role=payload.target_role,
        years_of_experience=payload.years_of_experience,
        preferred_difficulty="Medium",
        skills_json=[],
    )
    db.add(profile)
    db.commit()
    db.refresh(user)

    token = create_access_token(subject=str(user.id), extra_claims={"email": user.email})
    return AuthTokenResponse(access_token=token, user=_serialize_user(user))


@router.post("/login", response_model=AuthTokenResponse)
@limiter.limit("15/minute")
def login_candidate(
    request: Request,
    payload: LoginRequest,
    db: Session = Depends(get_db),
):
    normalized_email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == normalized_email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated.",
        )

    token = create_access_token(subject=str(user.id), extra_claims={"email": user.email})
    return AuthTokenResponse(access_token=token, user=_serialize_user(user))


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return _serialize_user(current_user)


@router.put("/me", response_model=UserResponse)
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()

    profile = current_user.profile
    if not profile:
        profile = CandidateProfile(user_id=current_user.id, skills_json=[])
        db.add(profile)

    if payload.headline is not None:
        profile.headline = payload.headline.strip() or None
    if payload.current_role_title is not None:
        profile.current_role_title = payload.current_role_title.strip() or None
    if payload.target_role is not None:
        profile.target_role = payload.target_role.strip() or None
    if payload.years_of_experience is not None:
        profile.years_of_experience = payload.years_of_experience
    if payload.preferred_difficulty is not None:
        profile.preferred_difficulty = payload.preferred_difficulty
    if payload.skills is not None:
        profile.skills_json = [s.strip() for s in payload.skills if s.strip()]
    if payload.bio is not None:
        profile.bio = payload.bio.strip() or None

    db.commit()
    db.refresh(current_user)
    return _serialize_user(current_user)
