"""
User-related Pydantic schemas for request/response validation.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.user import AuthProvider, UserLevel, UserRole


class UserBase(BaseModel):
    """Base user schema with common fields."""
    
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, pattern=r"^\+?[1-9]\d{9,14}$")
    full_name: str = Field(..., min_length=2, max_length=100)


class UserCreate(UserBase):
    """Schema for user registration."""
    
    password: Optional[str] = Field(None, min_length=8)
    auth_provider: AuthProvider = AuthProvider.EMAIL
    google_id: Optional[str] = None
    
    @field_validator("password")
    @classmethod
    def validate_password(cls, v, info):
        if info.data.get("auth_provider") == AuthProvider.EMAIL and not v:
            raise ValueError("Password required for email registration")
        return v


class UserUpdate(BaseModel):
    """Schema for updating user profile."""
    
    full_name: Optional[str] = Field(None, min_length=2, max_length=100)
    bio: Optional[str] = Field(None, max_length=500)
    avatar_url: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = Field(None, pattern=r"^\d{6}$")
    language: Optional[str] = Field(None, pattern=r"^(en|hi)$")
    dark_mode: Optional[bool] = None
    notifications_enabled: Optional[bool] = None
    fcm_token: Optional[str] = None


class UserResponse(UserBase):
    """Schema for user response."""
    
    id: UUID
    avatar_url: Optional[str] = None
    bio: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    role: UserRole
    total_points: int
    level: UserLevel
    complaints_filed: int
    complaints_resolved: int
    is_verified: bool
    language: str
    dark_mode: bool
    notifications_enabled: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class UserPublicResponse(BaseModel):
    """Public user profile (for leaderboards, etc.)."""
    
    id: UUID
    full_name: str
    avatar_url: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    level: UserLevel
    total_points: int
    complaints_filed: int
    
    class Config:
        from_attributes = True


# Authentication Schemas

class LoginRequest(BaseModel):
    """Email/phone login request."""
    
    identifier: str  # email or phone
    password: str


class OTPRequest(BaseModel):
    """Request OTP for phone verification."""
    
    phone: str = Field(..., pattern=r"^\+?[1-9]\d{9,14}$")
    purpose: str = Field(default="login", pattern=r"^(login|register|reset)$")


class OTPVerifyRequest(BaseModel):
    """Verify OTP."""
    
    phone: str = Field(..., pattern=r"^\+?[1-9]\d{9,14}$")
    otp: str = Field(..., min_length=6, max_length=6)


class GoogleAuthRequest(BaseModel):
    """Google OAuth login request."""
    
    id_token: str


class TokenResponse(BaseModel):
    """JWT token response."""
    
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class RefreshTokenRequest(BaseModel):
    """Refresh token request."""
    
    refresh_token: str
