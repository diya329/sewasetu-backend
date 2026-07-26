"""
User-related database models including authentication and profiles.
"""

import enum
from datetime import datetime
from typing import List, Optional
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class UserRole(str, enum.Enum):
    """User roles for access control."""
    CITIZEN = "citizen"
    VOLUNTEER = "volunteer"
    GOVERNMENT = "government"
    ADMIN = "admin"


class UserLevel(str, enum.Enum):
    """Gamification levels based on points."""
    CITIZEN = "citizen"
    VOLUNTEER = "volunteer"
    GUARDIAN = "guardian"
    CHAMPION = "champion"
    AMBASSADOR = "ambassador"
    NATIONAL_HERO = "national_hero"


class AuthProvider(str, enum.Enum):
    """Authentication providers."""
    EMAIL = "email"
    PHONE = "phone"
    GOOGLE = "google"


class User(Base):
    """Main user model for citizens and government officials."""
    
    __tablename__ = "users"
    
    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4
    )
    
    # Authentication
    email: Mapped[Optional[str]] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=True
    )
    phone: Mapped[Optional[str]] = mapped_column(
        String(15),
        unique=True,
        index=True,
        nullable=True
    )
    password_hash: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    auth_provider: Mapped[AuthProvider] = mapped_column(
        Enum(AuthProvider),
        default=AuthProvider.EMAIL
    )
    google_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    # Profile
    full_name: Mapped[str] = mapped_column(String(100))
    avatar_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    bio: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Location
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    state: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    pincode: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    
    # Role & Permissions
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole),
        default=UserRole.CITIZEN
    )
    department_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("departments.id"),
        nullable=True
    )
    
    # Gamification
    total_points: Mapped[int] = mapped_column(Integer, default=0)
    level: Mapped[UserLevel] = mapped_column(
        Enum(UserLevel),
        default=UserLevel.CITIZEN
    )
    complaints_filed: Mapped[int] = mapped_column(Integer, default=0)
    complaints_resolved: Mapped[int] = mapped_column(Integer, default=0)
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    is_premium: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # FCM Token for notifications
    fcm_token: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    
    # Preferences
    language: Mapped[str] = mapped_column(String(10), default="en")
    dark_mode: Mapped[bool] = mapped_column(Boolean, default=False)
    notifications_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )
    last_login_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    
    # Relationships
    complaints: Mapped[List["Complaint"]] = relationship(
        back_populates="user",
        foreign_keys="Complaint.user_id"
    )
    badges: Mapped[List["UserBadge"]] = relationship(back_populates="user")
    notifications: Mapped[List["Notification"]] = relationship(back_populates="user")
    point_transactions: Mapped[List["PointTransaction"]] = relationship(
        back_populates="user"
    )


class OTPVerification(Base):
    """OTP storage for phone/email verification."""
    
    __tablename__ = "otp_verifications"
    
    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4
    )
    identifier: Mapped[str] = mapped_column(String(255), index=True)  # email or phone
    otp_hash: Mapped[str] = mapped_column(String(255))
    purpose: Mapped[str] = mapped_column(String(50))  # login, register, reset
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )


class RefreshToken(Base):
    """Store refresh tokens for JWT authentication."""
    
    __tablename__ = "refresh_tokens"
    
    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4
    )
    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True
    )
    token_hash: Mapped[str] = mapped_column(String(255), unique=True)
    device_info: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
