"""
Complaint-related Pydantic schemas.
"""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.complaint import (
    ComplaintCategory,
    ComplaintStatus,
    GarbageSize,
    Severity,
    WasteType,
)


class LocationData(BaseModel):
    """Location information for a complaint."""
    
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    address: str = Field(..., min_length=5)
    landmark: Optional[str] = None
    ward: Optional[str] = None
    municipality: Optional[str] = None
    city: str
    district: Optional[str] = None
    state: str
    pincode: str = Field(..., pattern=r"^\d{6}$")


class ComplaintCreate(BaseModel):
    """Schema for creating a new complaint."""
    
    category: ComplaintCategory
    title: str = Field(..., min_length=5, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    location: LocationData
    is_emergency: bool = False
    voice_note_url: Optional[str] = None


class ComplaintUpdate(BaseModel):
    """Schema for updating a complaint (citizen)."""
    
    title: Optional[str] = Field(None, min_length=5, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    location: Optional[LocationData] = None


class ComplaintStatusUpdate(BaseModel):
    """Schema for updating complaint status (government)."""
    
    status: ComplaintStatus
    notes: Optional[str] = None
    assigned_worker_id: Optional[UUID] = None


class ComplaintImageResponse(BaseModel):
    """Schema for complaint image."""
    
    id: UUID
    image_url: str
    thumbnail_url: Optional[str] = None
    image_type: str
    uploaded_at: datetime
    
    class Config:
        from_attributes = True


class ComplaintStatusHistoryResponse(BaseModel):
    """Schema for status history."""
    
    id: UUID
    from_status: Optional[ComplaintStatus]
    to_status: ComplaintStatus
    notes: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


class ComplaintResponse(BaseModel):
    """Full complaint response."""
    
    id: UUID
    complaint_number: str
    user_id: UUID
    
    # Category & Classification
    category: ComplaintCategory
    waste_type: Optional[WasteType]
    severity: Severity
    garbage_size: Optional[GarbageSize]
    is_emergency: bool
    
    # Location
    latitude: float
    longitude: float
    address: str
    landmark: Optional[str]
    ward: Optional[str]
    municipality: Optional[str]
    city: str
    district: Optional[str]
    state: str
    pincode: str
    
    # Description
    title: str
    description: Optional[str]
    voice_note_url: Optional[str]
    
    # AI Analysis
    ai_confidence: Optional[float]
    urgency_score: int
    
    # Status
    status: ComplaintStatus
    department_id: Optional[UUID]
    
    # Resolution
    resolution_notes: Optional[str]
    citizen_feedback: Optional[str]
    citizen_rating: Optional[int]
    
    # Community
    upvotes: int
    views: int
    duplicate_count: int
    
    # Points
    points_awarded: int
    
    # Timestamps
    created_at: datetime
    updated_at: datetime
    verified_at: Optional[datetime]
    resolved_at: Optional[datetime]
    
    # Related
    images: List[ComplaintImageResponse] = []
    status_history: List[ComplaintStatusHistoryResponse] = []
    
    class Config:
        from_attributes = True


class ComplaintListResponse(BaseModel):
    """Lightweight complaint for lists."""
    
    id: UUID
    complaint_number: str
    category: ComplaintCategory
    severity: Severity
    status: ComplaintStatus
    title: str
    city: str
    latitude: float
    longitude: float
    upvotes: int
    created_at: datetime
    thumbnail_url: Optional[str] = None
    
    class Config:
        from_attributes = True


class ComplaintFilterParams(BaseModel):
    """Query parameters for filtering complaints."""
    
    category: Optional[ComplaintCategory] = None
    status: Optional[ComplaintStatus] = None
    severity: Optional[Severity] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    radius_km: Optional[float] = Field(None, ge=0.1, le=50)
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    user_id: Optional[UUID] = None


class NearbyComplaintResponse(BaseModel):
    """Nearby complaint with distance."""
    
    complaint: ComplaintListResponse
    distance_km: float


class AIAnalysisResponse(BaseModel):
    """AI analysis result for an image."""
    
    detected_category: ComplaintCategory
    waste_type: Optional[WasteType]
    severity: Severity
    garbage_size: Optional[GarbageSize]
    confidence: float
    is_emergency: bool
    urgency_score: int
    tags: List[str]
    duplicate_nearby: bool
    similar_complaint_id: Optional[UUID] = None


class CitizenVerificationRequest(BaseModel):
    """Citizen verification of resolved complaint."""
    
    is_resolved: bool
    feedback: Optional[str] = Field(None, max_length=1000)
    rating: int = Field(..., ge=1, le=5)


# Comment schemas

class CommentCreate(BaseModel):
    """Create a comment on a complaint."""
    
    content: str = Field(..., min_length=1, max_length=1000)


class CommentResponse(BaseModel):
    """Comment response."""
    
    id: UUID
    user_id: UUID
    user_name: str
    user_avatar: Optional[str]
    content: str
    is_official: bool
    created_at: datetime
    
    class Config:
        from_attributes = True
