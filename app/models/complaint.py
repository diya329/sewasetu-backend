"""
Complaint-related database models for civic issue reporting.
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
    Index,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ComplaintCategory(str, enum.Enum):
    """Categories of civic complaints."""
    GARBAGE = "garbage"
    OVERFLOWING_DUSTBIN = "overflowing_dustbin"
    ILLEGAL_DUMPING = "illegal_dumping"
    BROKEN_ROAD = "broken_road"
    POTHOLE = "pothole"
    WATER_LEAKAGE = "water_leakage"
    SEWAGE_PROBLEM = "sewage_problem"
    STREET_LIGHT = "street_light"
    OPEN_MANHOLE = "open_manhole"
    FALLEN_TREE = "fallen_tree"
    DEAD_ANIMAL = "dead_animal"
    PUBLIC_TOILET = "public_toilet"
    CONSTRUCTION_WASTE = "construction_waste"
    E_WASTE = "e_waste"
    HAZARDOUS_WASTE = "hazardous_waste"
    OTHER = "other"


class WasteType(str, enum.Enum):
    """Types of waste detected by AI."""
    PLASTIC = "plastic"
    ORGANIC = "organic"
    CONSTRUCTION = "construction"
    E_WASTE = "e_waste"
    MEDICAL = "medical"
    HAZARDOUS = "hazardous"
    MIXED = "mixed"


class Severity(str, enum.Enum):
    """Severity levels for complaints."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ComplaintStatus(str, enum.Enum):
    """Status progression for complaints."""
    SUBMITTED = "submitted"
    VERIFIED = "verified"
    ASSIGNED = "assigned"
    TEAM_DISPATCHED = "team_dispatched"
    WORK_STARTED = "work_started"
    COMPLETED = "completed"
    CITIZEN_VERIFIED = "citizen_verified"
    CLOSED = "closed"
    REJECTED = "rejected"
    DUPLICATE = "duplicate"


class GarbageSize(str, enum.Enum):
    """Estimated garbage size."""
    SMALL = "small"
    MEDIUM = "medium"
    LARGE = "large"


class Complaint(Base):
    """Main complaint model for civic issues."""
    
    __tablename__ = "complaints"
    
    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4
    )
    
    # Reference
    complaint_number: Mapped[str] = mapped_column(
        String(20),
        unique=True,
        index=True
    )
    
    # User
    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        index=True
    )
    
    # Category & Classification
    category: Mapped[ComplaintCategory] = mapped_column(
        Enum(ComplaintCategory),
        index=True
    )
    waste_type: Mapped[Optional[WasteType]] = mapped_column(
        Enum(WasteType),
        nullable=True
    )
    severity: Mapped[Severity] = mapped_column(
        Enum(Severity),
        default=Severity.MEDIUM
    )
    garbage_size: Mapped[Optional[GarbageSize]] = mapped_column(
        Enum(GarbageSize),
        nullable=True
    )
    is_emergency: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Location
    latitude: Mapped[float] = mapped_column(Float, index=True)
    longitude: Mapped[float] = mapped_column(Float, index=True)
    address: Mapped[str] = mapped_column(Text)
    landmark: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    ward: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    municipality: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    city: Mapped[str] = mapped_column(String(100), index=True)
    district: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    state: Mapped[str] = mapped_column(String(100), index=True)
    pincode: Mapped[str] = mapped_column(String(10), index=True)
    
    # Description
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    voice_note_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    
    # AI Analysis
    ai_confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    ai_analysis: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    urgency_score: Mapped[int] = mapped_column(Integer, default=50)  # 0-100
    
    # Status & Assignment
    status: Mapped[ComplaintStatus] = mapped_column(
        Enum(ComplaintStatus),
        default=ComplaintStatus.SUBMITTED,
        index=True
    )
    department_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("departments.id"),
        nullable=True,
        index=True
    )
    assigned_worker_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=True
    )
    
    # Resolution
    resolution_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    citizen_feedback: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    citizen_rating: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    # Duplicate Detection
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False)
    parent_complaint_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("complaints.id"),
        nullable=True
    )
    duplicate_count: Mapped[int] = mapped_column(Integer, default=0)
    
    # Community Engagement
    upvotes: Mapped[int] = mapped_column(Integer, default=0)
    views: Mapped[int] = mapped_column(Integer, default=0)
    
    # Points
    points_awarded: Mapped[int] = mapped_column(Integer, default=0)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )
    verified_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    assigned_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    resolved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    closed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    
    # Relationships
    user: Mapped["User"] = relationship(
        back_populates="complaints",
        foreign_keys=[user_id]
    )
    images: Mapped[List["ComplaintImage"]] = relationship(
        back_populates="complaint",
        cascade="all, delete-orphan"
    )
    status_history: Mapped[List["ComplaintStatusHistory"]] = relationship(
        back_populates="complaint",
        cascade="all, delete-orphan"
    )
    comments: Mapped[List["Comment"]] = relationship(
        back_populates="complaint",
        cascade="all, delete-orphan"
    )
    votes: Mapped[List["Vote"]] = relationship(
        back_populates="complaint",
        cascade="all, delete-orphan"
    )
    
    # Spatial index for location-based queries
    __table_args__ = (
        Index('ix_complaints_location', 'latitude', 'longitude'),
        Index('ix_complaints_status_city', 'status', 'city'),
    )


class ComplaintImage(Base):
    """Images associated with complaints."""
    
    __tablename__ = "complaint_images"
    
    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4
    )
    complaint_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("complaints.id", ondelete="CASCADE"),
        index=True
    )
    image_url: Mapped[str] = mapped_column(String(500))
    thumbnail_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    image_type: Mapped[str] = mapped_column(
        String(20),
        default="before"
    )  # before, after, progress
    ai_tags: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    
    complaint: Mapped["Complaint"] = relationship(back_populates="images")


class ComplaintStatusHistory(Base):
    """Track status changes for complaints."""
    
    __tablename__ = "complaint_status_history"
    
    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4
    )
    complaint_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("complaints.id", ondelete="CASCADE"),
        index=True
    )
    from_status: Mapped[Optional[ComplaintStatus]] = mapped_column(
        Enum(ComplaintStatus),
        nullable=True
    )
    to_status: Mapped[ComplaintStatus] = mapped_column(Enum(ComplaintStatus))
    changed_by_id: Mapped[Optional[UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=True
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    
    complaint: Mapped["Complaint"] = relationship(back_populates="status_history")


class Comment(Base):
    """Comments on complaints for community engagement."""
    
    __tablename__ = "comments"
    
    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4
    )
    complaint_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("complaints.id", ondelete="CASCADE"),
        index=True
    )
    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        index=True
    )
    content: Mapped[str] = mapped_column(Text)
    is_official: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )
    
    complaint: Mapped["Complaint"] = relationship(back_populates="comments")
    user: Mapped["User"] = relationship()


class Vote(Base):
    """Upvotes/support for complaints."""
    
    __tablename__ = "votes"
    
    id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid4
    )
    complaint_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("complaints.id", ondelete="CASCADE"),
        index=True
    )
    user_id: Mapped[UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    
    complaint: Mapped["Complaint"] = relationship(back_populates="votes")
    
    __table_args__ = (
        Index('ix_votes_unique', 'complaint_id', 'user_id', unique=True),
    )
