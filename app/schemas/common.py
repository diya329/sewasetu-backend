"""
Common schemas used across the application.
"""

from typing import Generic, List, Optional, TypeVar
from uuid import UUID

from pydantic import BaseModel, Field

T = TypeVar("T")


class PaginationParams(BaseModel):
    """Pagination query parameters."""
    
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    
    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


class PaginatedResponse(BaseModel, Generic[T]):
    """Generic paginated response."""
    
    items: List[T]
    total: int
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_prev: bool


class MessageResponse(BaseModel):
    """Simple message response."""
    
    message: str
    success: bool = True


class ErrorResponse(BaseModel):
    """Error response schema."""
    
    error: str
    detail: Optional[str] = None
    code: Optional[str] = None


class HealthResponse(BaseModel):
    """Health check response."""
    
    status: str
    version: str
    database: str
    redis: str


class GeoPoint(BaseModel):
    """Geographic point."""
    
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)


class HeatmapPoint(BaseModel):
    """Point for heatmap visualization."""
    
    latitude: float
    longitude: float
    weight: float = 1.0


class MapCluster(BaseModel):
    """Cluster of complaints for map."""
    
    latitude: float
    longitude: float
    count: int
    severity_breakdown: dict


class AnalyticsSummary(BaseModel):
    """Analytics summary data."""
    
    total_complaints: int
    resolved_complaints: int
    pending_complaints: int
    average_resolution_hours: float
    citizen_satisfaction: float
    most_common_category: str
    hotspot_areas: List[str]
