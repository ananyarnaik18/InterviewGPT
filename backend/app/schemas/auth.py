from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, EmailStr, Field


DifficultyType = Literal["Easy", "Medium", "Difficult"]


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    target_role: Optional[str] = Field(default="Software Engineer", max_length=150)
    years_of_experience: float = Field(default=0.0, ge=0.0, le=60.0)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ProfileSchema(BaseModel):
    headline: Optional[str] = None
    current_role_title: Optional[str] = None
    target_role: Optional[str] = None
    years_of_experience: float = 0.0
    preferred_difficulty: DifficultyType = "Medium"
    skills: List[str] = Field(default_factory=list)
    bio: Optional[str] = None


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    headline: Optional[str] = Field(default=None, max_length=255)
    current_role_title: Optional[str] = Field(default=None, max_length=150)
    target_role: Optional[str] = Field(default=None, max_length=150)
    years_of_experience: Optional[float] = Field(default=None, ge=0.0, le=60.0)
    preferred_difficulty: Optional[DifficultyType] = None
    skills: Optional[List[str]] = None
    bio: Optional[str] = Field(default=None, max_length=2000)


class UserResponse(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    is_active: bool
    created_at: datetime
    profile: ProfileSchema


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
