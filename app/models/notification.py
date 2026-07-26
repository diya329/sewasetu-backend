"""
Notification models for push notifications and alerts.
"""

import enum
from datetime import datetime
from typing import Optional
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, String, Text, func
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class NotificationType(str, enum.Enum):
    """Types of notifications."""
    COMPLAINT_UPDATE = "complaint_update"
    COMPLAINT_RESOLVED = "complaint_resolved"
    NEARBY_HAZARD = "nearby_hazard"
    COMMUNITY_EVENT = "community_event"
    WEEKLY_REPORT = "weekly_report"
    REWARD_AVAILABLE = "reward_available"
    BADGE_EARNED = "badge_earned"
    LEVEL_UP = "level_up"
    SYSTEM = "system"


class Notification(Base):
    """User notifications."""
    
    __tablename__ = "notifications"
    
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
    notification_type: Mapped[NotificationType] = mapped_column(
        Enum(NotificationType)
    )
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)
    image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    data: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    sent_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    read_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    
    user: Mapped["User"] = relationship(back_populates="notifications")
