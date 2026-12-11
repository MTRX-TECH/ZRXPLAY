from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.auth.router import _serialize_user
from app.auth.schemas import UserOut
from app.database.models import User, UserProfile
from app.database.session import get_db
from app.security.dependencies import get_current_user

router = APIRouter(prefix="/users", tags=["Users"])


class UpdateProfileRequest(BaseModel):
    display_name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    organization: Optional[str] = Field(default=None, max_length=150)
    bio: Optional[str] = Field(default=None, max_length=1000)
    preferred_language: Optional[str] = Field(default=None, max_length=16)


@router.patch("/me/profile", response_model=UserOut)
def update_my_profile(
    payload: UpdateProfileRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOut:
    profile = user.profile
    if not profile:
        profile = UserProfile(user_id=user.id, display_name=payload.display_name or user.email)
        db.add(profile)
    if payload.display_name is not None:
        profile.display_name = payload.display_name.strip()
    if payload.organization is not None:
        profile.organization = payload.organization.strip()
    if payload.bio is not None:
        profile.bio = payload.bio.strip()
    if payload.preferred_language is not None:
        profile.preferred_language = payload.preferred_language.strip()
    db.commit()
    db.refresh(user)
    return _serialize_user(user)
