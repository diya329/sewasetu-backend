"""
Gamification and rewards models.
"""

import enum
from datetime import datetime
from typing import Optional
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class BadgeType(str, enum.Enum):
    """Types of badges users can earn."""
    FIRST_COMPLAINT = "first_complaint"
    HUNDRED_POINTS = "hundred_points"
    CLEAN_INDIA_HERO = "clean_india_hero"
    PLASTIC_WARRIOR = "plastic_warrior"
    WEEKLY_CHAMPION = "weekly_champion"
    MONTHLY_CHAMPION = "monthly_champion"
    COMMUNITY_LEADER = "community_leader"
    VERIFICATION_MASTER = "verification_master"
    EARLY_ADOPTER = "early_adopter"
    STREAK_7_DAYS = "streak_7_days"
    STREAK_30_DAYS = "streak_30_days"


class RewardType(str, enum.Enum):
    """Types of rewards that can be redeemed."""
    METRO_COUPON = "metro_coupon"
    CERTIFICATE = "certificate"
    DIGITAL_BADGE = "digital_badge"
    DISCOUNT_COUPON = "discount_coupon"
    TREE_PLANTATION = "tree_plantation"
    GOVERNMENT_APPRECIATION = "government_appreciation"


class TransactionType(str, enum.Enum):
    """Types of point transactions."""
    EARNED_COMPLAINT = "earned_complaint"
    EARNED_VERIFICATION = "earned_verification"
    EARNED_RESOLUTION = "earned_resolution"
    EARNED_REFERRAL = "earned_referral"
    EARNED_BADGE = "earned_badge"
    EARNED_STREAK = "earned_streak"
    REDEEMED = "redeemed"
    EXPIRED = "expired"
    BONUS = "bonus"


class Badge(Base):
    """Badge definitions."""
    
    __tablename__ = "badges"
    
    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4
    )
    badge_type: Mapped[BadgeType] = mapped_column(
        Enum(BadgeType),
        unique=True
    )
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(Text)
    icon_url: Mapped[str] = mapped_column(String(500))
    points_required: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class UserBadge(Base):
    """Badges earned by users."""
    
    __tablename__ = "user_badges"
    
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
    badge_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("badges.id"),
        index=True
    )
    earned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    
    user: Mapped["User"] = relationship(back_populates="badges")
    badge: Mapped["Badge"] = relationship()


class Reward(Base):
    """Available rewards for redemption."""
    
    __tablename__ = "rewards"
    
    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4
    )
    reward_type: Mapped[RewardType] = mapped_column(Enum(RewardType))
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    points_required: Mapped[int] = mapped_column(Integer)
    quantity_available: Mapped[int] = mapped_column(Integer, default=-1)  # -1 = unlimited
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    valid_until: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )


class RewardRedemption(Base):
    """Record of reward redemptions."""
    
    __tablename__ = "reward_redemptions"
    
    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4
    )
    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        index=True
    )
    reward_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("rewards.id"),
        index=True
    )
    points_spent: Mapped[int] = mapped_column(Integer)
    redemption_code: Mapped[str] = mapped_column(String(50), unique=True)
    redeemed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    used_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    
    user: Mapped["User"] = relationship()
    reward: Mapped["Reward"] = relationship()


class PointTransaction(Base):
    """Point earning and spending history."""
    
    __tablename__ = "point_transactions"
    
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
    transaction_type: Mapped[TransactionType] = mapped_column(
        Enum(TransactionType)
    )
    points: Mapped[int] = mapped_column(Integer)  # Positive for earned, negative for spent
    balance_after: Mapped[int] = mapped_column(Integer)
    reference_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        nullable=True
    )  # complaint_id, reward_id, etc.
    description: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    
    user: Mapped["User"] = relationship(back_populates="point_transactions")
