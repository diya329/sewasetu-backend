"""
Analytics routes for dashboard and reporting.
"""

from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user, get_current_government_user
from app.models.user import User
from app.models.complaint import Complaint, ComplaintCategory, ComplaintStatus, Severity
from app.schemas.common import AnalyticsSummary, HeatmapPoint


router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/summary", response_model=AnalyticsSummary)
async def get_analytics_summary(
    city: Optional[str] = None,
    state: Optional[str] = None,
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db)
):
    """
    Get analytics summary for complaints.
    """
    since = datetime.now(timezone.utc) - timedelta(days=days)
    
    # Base query with filters
    base_filter = [Complaint.created_at >= since]
    if city:
        base_filter.append(Complaint.city == city)
    if state:
        base_filter.append(Complaint.state == state)
    
    # Total complaints
    total_query = select(func.count()).select_from(Complaint).where(*base_filter)
    total_result = await db.execute(total_query)
    total = total_result.scalar()
    
    # Resolved complaints
    resolved_filter = base_filter + [Complaint.status.in_([
        ComplaintStatus.COMPLETED,
        ComplaintStatus.CITIZEN_VERIFIED,
        ComplaintStatus.CLOSED
    ])]
    resolved_query = select(func.count()).select_from(Complaint).where(*resolved_filter)
    resolved_result = await db.execute(resolved_query)
    resolved = resolved_result.scalar()
    
    # Pending complaints
    pending_filter = base_filter + [Complaint.status.not_in([
        ComplaintStatus.COMPLETED,
        ComplaintStatus.CITIZEN_VERIFIED,
        ComplaintStatus.CLOSED,
        ComplaintStatus.REJECTED
    ])]
    pending_query = select(func.count()).select_from(Complaint).where(*pending_filter)
    pending_result = await db.execute(pending_query)
    pending = pending_result.scalar()
    
    # Average resolution time
    avg_time_query = select(
        func.avg(
            func.extract('epoch', Complaint.resolved_at - Complaint.created_at) / 3600
        )
    ).where(
        Complaint.resolved_at.isnot(None),
        *base_filter
    )
    avg_time_result = await db.execute(avg_time_query)
    avg_hours = avg_time_result.scalar() or 0
    
    # Average satisfaction (citizen ratings)
    avg_rating_query = select(func.avg(Complaint.citizen_rating)).where(
        Complaint.citizen_rating.isnot(None),
        *base_filter
    )
    avg_rating_result = await db.execute(avg_rating_query)
    satisfaction = (avg_rating_result.scalar() or 0) / 5 * 100
    
    # Most common category
    category_query = select(
        Complaint.category,
        func.count().label('count')
    ).where(*base_filter).group_by(
        Complaint.category
    ).order_by(func.count().desc()).limit(1)
    
    category_result = await db.execute(category_query)
    category_row = category_result.first()
    most_common = category_row[0].value if category_row else "unknown"
    
    # Hotspot areas (top 5 cities/wards with most complaints)
    hotspot_query = select(
        Complaint.city,
        func.count().label('count')
    ).where(*base_filter).group_by(
        Complaint.city
    ).order_by(func.count().desc()).limit(5)
    
    hotspot_result = await db.execute(hotspot_query)
    hotspots = [row[0] for row in hotspot_result.fetchall()]
    
    return AnalyticsSummary(
        total_complaints=total,
        resolved_complaints=resolved,
        pending_complaints=pending,
        average_resolution_hours=round(avg_hours, 1),
        citizen_satisfaction=round(satisfaction, 1),
        most_common_category=most_common,
        hotspot_areas=hotspots
    )


@router.get("/heatmap", response_model=List[HeatmapPoint])
async def get_complaint_heatmap(
    city: Optional[str] = None,
    state: Optional[str] = None,
    category: Optional[ComplaintCategory] = None,
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db)
):
    """
    Get complaint heatmap data for visualization.
    """
    since = datetime.now(timezone.utc) - timedelta(days=days)
    
    # Build query
    query = select(
        Complaint.latitude,
        Complaint.longitude,
        Complaint.severity
    ).where(Complaint.created_at >= since)
    
    if city:
        query = query.where(Complaint.city == city)
    if state:
        query = query.where(Complaint.state == state)
    if category:
        query = query.where(Complaint.category == category)
    
    result = await db.execute(query)
    complaints = result.fetchall()
    
    # Weight by severity
    severity_weights = {
        Severity.LOW: 0.25,
        Severity.MEDIUM: 0.5,
        Severity.HIGH: 0.75,
        Severity.CRITICAL: 1.0
    }
    
    return [
        HeatmapPoint(
            latitude=row[0],
            longitude=row[1],
            weight=severity_weights.get(row[2], 0.5)
        )
        for row in complaints
    ]


@router.get("/trends")
async def get_complaint_trends(
    city: Optional[str] = None,
    state: Optional[str] = None,
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db)
):
    """
    Get complaint trends over time.
    """
    since = datetime.now(timezone.utc) - timedelta(days=days)
    
    # Daily complaint counts
    query = select(
        func.date_trunc('day', Complaint.created_at).label('date'),
        func.count().label('count')
    ).where(Complaint.created_at >= since)
    
    if city:
        query = query.where(Complaint.city == city)
    if state:
        query = query.where(Complaint.state == state)
    
    query = query.group_by(
        func.date_trunc('day', Complaint.created_at)
    ).order_by('date')
    
    result = await db.execute(query)
    daily_counts = result.fetchall()
    
    # Category breakdown
    category_query = select(
        Complaint.category,
        func.count().label('count')
    ).where(Complaint.created_at >= since)
    
    if city:
        category_query = category_query.where(Complaint.city == city)
    if state:
        category_query = category_query.where(Complaint.state == state)
    
    category_query = category_query.group_by(Complaint.category)
    
    category_result = await db.execute(category_query)
    category_breakdown = category_result.fetchall()
    
    return {
        "daily_counts": [
            {"date": str(row[0].date()), "count": row[1]}
            for row in daily_counts
        ],
        "category_breakdown": [
            {"category": row[0].value, "count": row[1]}
            for row in category_breakdown
        ]
    }
