"""
Complaint management routes.
"""

from datetime import datetime, timezone
from math import radians, cos, sin, asin, sqrt
from typing import List, Optional
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import settings
from app.database import get_db
from app.dependencies import get_current_user, get_current_government_user
from app.models.user import User
from app.models.complaint import (
    Complaint,
    ComplaintCategory,
    ComplaintImage,
    ComplaintStatus,
    ComplaintStatusHistory,
    Comment,
    Severity,
    Vote,
)
from app.schemas.complaint import (
    AIAnalysisResponse,
    CitizenVerificationRequest,
    CommentCreate,
    CommentResponse,
    ComplaintCreate,
    ComplaintFilterParams,
    ComplaintListResponse,
    ComplaintResponse,
    ComplaintStatusUpdate,
    ComplaintUpdate,
    NearbyComplaintResponse,
)
from app.schemas.common import MessageResponse, PaginatedResponse, PaginationParams
from app.services.ai_analyzer import AIAnalyzerService
from app.services.cloudinary_service import CloudinaryService
from app.services.department_router import DepartmentRouter
from app.services.gamification import GamificationService
from app.models.reward import TransactionType


router = APIRouter(prefix="/complaints", tags=["Complaints"])


def generate_complaint_number() -> str:
    """Generate a unique complaint number."""
    import random
    import string
    prefix = "SS"
    timestamp = datetime.now().strftime("%y%m%d")
    random_suffix = "".join(random.choices(string.ascii_uppercase + string.digits, k=4))
    return f"{prefix}{timestamp}{random_suffix}"


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance between two points in km."""
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a))
    return 6371 * c


@router.post("", response_model=ComplaintResponse, status_code=status.HTTP_201_CREATED)
async def create_complaint(
    complaint_data: ComplaintCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Create a new complaint.
    Automatically routes to the appropriate department.
    """
    # Get department for this complaint
    department = await DepartmentRouter.get_department_for_complaint(
        db,
        complaint_data.category,
        complaint_data.location.city,
        complaint_data.location.state,
        complaint_data.location.ward
    )
    
    # Create complaint
    complaint = Complaint(
        complaint_number=generate_complaint_number(),
        user_id=current_user.id,
        category=complaint_data.category,
        title=complaint_data.title,
        description=complaint_data.description,
        latitude=complaint_data.location.latitude,
        longitude=complaint_data.location.longitude,
        address=complaint_data.location.address,
        landmark=complaint_data.location.landmark,
        ward=complaint_data.location.ward,
        municipality=complaint_data.location.municipality,
        city=complaint_data.location.city,
        district=complaint_data.location.district,
        state=complaint_data.location.state,
        pincode=complaint_data.location.pincode,
        is_emergency=complaint_data.is_emergency,
        voice_note_url=complaint_data.voice_note_url,
        department_id=department.id if department else None,
        severity=Severity.HIGH if complaint_data.is_emergency else Severity.MEDIUM,
    )
    
    db.add(complaint)
    
    # Create initial status history
    status_history = ComplaintStatusHistory(
        complaint_id=complaint.id,
        to_status=ComplaintStatus.SUBMITTED,
        notes="Complaint submitted by citizen"
    )
    db.add(status_history)
    
    # Update user stats
    current_user.complaints_filed += 1
    
    # Award points
    await GamificationService.award_points(
        db,
        current_user,
        settings.POINTS_PER_COMPLAINT,
        TransactionType.EARNED_COMPLAINT,
        complaint.id,
        f"Filed complaint #{complaint.complaint_number}"
    )
    complaint.points_awarded = settings.POINTS_PER_COMPLAINT
    
    await db.flush()
    await db.refresh(complaint, ["images", "status_history"])
    
    return ComplaintResponse.model_validate(complaint)


@router.post("/{complaint_id}/images", response_model=MessageResponse)
async def upload_complaint_images(
    complaint_id: UUID,
    images: List[UploadFile] = File(..., max_length=5),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Upload images for a complaint.
    Maximum 5 images per complaint.
    """
    # Verify complaint exists and belongs to user
    query = select(Complaint).where(
        Complaint.id == complaint_id,
        Complaint.user_id == current_user.id
    )
    result = await db.execute(query)
    complaint = result.scalar_one_or_none()
    
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Complaint not found"
        )
    
    # Check existing image count
    existing_count = await db.execute(
        select(func.count(ComplaintImage.id)).where(
            ComplaintImage.complaint_id == complaint_id
        )
    )
    count = existing_count.scalar()
    
    if count + len(images) > 5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Maximum 5 images allowed. You can upload {5 - count} more."
        )
    
    # Upload images
    for image in images:
        try:
            image_url, thumbnail_url = await CloudinaryService.upload_complaint_image(
                image,
                str(complaint_id)
            )
            
            complaint_image = ComplaintImage(
                complaint_id=complaint_id,
                image_url=image_url,
                thumbnail_url=thumbnail_url,
                image_type="before"
            )
            db.add(complaint_image)
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
    
    return MessageResponse(message=f"Successfully uploaded {len(images)} image(s)")


@router.post("/analyze-image", response_model=AIAnalysisResponse)
async def analyze_image(
    image: UploadFile = File(...),
    description: Optional[str] = None,
    current_user: User = Depends(get_current_user)
):
    """
    Analyze an image using AI to detect waste type, severity, and category.
    """
    # Upload image temporarily for analysis
    try:
        image_url, _ = await CloudinaryService.upload_complaint_image(
            image,
            f"temp/{uuid4()}"
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    
    # Analyze image
    result = await AIAnalyzerService.analyze_image(image_url, description)
    
    return AIAnalysisResponse(
        detected_category=result.detected_category,
        waste_type=result.waste_type,
        severity=result.severity,
        garbage_size=result.garbage_size,
        confidence=result.confidence,
        is_emergency=result.is_emergency,
        urgency_score=result.urgency_score,
        tags=result.tags,
        duplicate_nearby=False,
        similar_complaint_id=None
    )


@router.get("", response_model=PaginatedResponse[ComplaintListResponse])
async def list_complaints(
    category: Optional[ComplaintCategory] = None,
    status: Optional[ComplaintStatus] = None,
    severity: Optional[Severity] = None,
    city: Optional[str] = None,
    state: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user)
):
    """
    List complaints with filtering and pagination.
    """
    query = select(Complaint).options(
        selectinload(Complaint.images)
    )
    
    # Apply filters
    if category:
        query = query.where(Complaint.category == category)
    if status:
        query = query.where(Complaint.status == status)
    if severity:
        query = query.where(Complaint.severity == severity)
    if city:
        query = query.where(Complaint.city == city)
    if state:
        query = query.where(Complaint.state == state)
    
    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    
    # Apply pagination
    offset = (page - 1) * page_size
    query = query.order_by(Complaint.created_at.desc()).offset(offset).limit(page_size)
    
    result = await db.execute(query)
    complaints = result.scalars().all()
    
    # Build response
    items = []
    for complaint in complaints:
        thumbnail = None
        if complaint.images:
            thumbnail = complaint.images[0].thumbnail_url
        
        items.append(ComplaintListResponse(
            id=complaint.id,
            complaint_number=complaint.complaint_number,
            category=complaint.category,
            severity=complaint.severity,
            status=complaint.status,
            title=complaint.title,
            city=complaint.city,
            latitude=complaint.latitude,
            longitude=complaint.longitude,
            upvotes=complaint.upvotes,
            created_at=complaint.created_at,
            thumbnail_url=thumbnail
        ))
    
    total_pages = (total + page_size - 1) // page_size
    
    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        has_next=page < total_pages,
        has_prev=page > 1
    )


@router.get("/nearby", response_model=List[NearbyComplaintResponse])
async def get_nearby_complaints(
    latitude: float = Query(..., ge=-90, le=90),
    longitude: float = Query(..., ge=-180, le=180),
    radius_km: float = Query(5, ge=0.1, le=50),
    category: Optional[ComplaintCategory] = None,
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    """
    Get complaints near a location.
    Uses Haversine formula for distance calculation.
    """
    # Calculate bounding box for initial filtering
    lat_delta = radius_km / 111.0
    lon_delta = radius_km / (111.0 * cos(radians(latitude)))
    
    query = select(Complaint).options(
        selectinload(Complaint.images)
    ).where(
        Complaint.latitude.between(latitude - lat_delta, latitude + lat_delta),
        Complaint.longitude.between(longitude - lon_delta, longitude + lon_delta),
        Complaint.status != ComplaintStatus.CLOSED
    )
    
    if category:
        query = query.where(Complaint.category == category)
    
    result = await db.execute(query)
    complaints = result.scalars().all()
    
    # Calculate actual distances and filter
    nearby = []
    for complaint in complaints:
        distance = haversine_distance(
            latitude, longitude,
            complaint.latitude, complaint.longitude
        )
        if distance <= radius_km:
            thumbnail = None
            if complaint.images:
                thumbnail = complaint.images[0].thumbnail_url
            
            nearby.append(NearbyComplaintResponse(
                complaint=ComplaintListResponse(
                    id=complaint.id,
                    complaint_number=complaint.complaint_number,
                    category=complaint.category,
                    severity=complaint.severity,
                    status=complaint.status,
                    title=complaint.title,
                    city=complaint.city,
                    latitude=complaint.latitude,
                    longitude=complaint.longitude,
                    upvotes=complaint.upvotes,
                    created_at=complaint.created_at,
                    thumbnail_url=thumbnail
                ),
                distance_km=round(distance, 2)
            ))
    
    # Sort by distance and limit
    nearby.sort(key=lambda x: x.distance_km)
    return nearby[:limit]


@router.get("/my", response_model=PaginatedResponse[ComplaintListResponse])
async def get_my_complaints(
    status: Optional[ComplaintStatus] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get current user's complaints.
    """
    query = select(Complaint).options(
        selectinload(Complaint.images)
    ).where(Complaint.user_id == current_user.id)
    
    if status:
        query = query.where(Complaint.status == status)
    
    # Count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    
    # Paginate
    offset = (page - 1) * page_size
    query = query.order_by(Complaint.created_at.desc()).offset(offset).limit(page_size)
    
    result = await db.execute(query)
    complaints = result.scalars().all()
    
    items = []
    for complaint in complaints:
        thumbnail = None
        if complaint.images:
            thumbnail = complaint.images[0].thumbnail_url
        
        items.append(ComplaintListResponse(
            id=complaint.id,
            complaint_number=complaint.complaint_number,
            category=complaint.category,
            severity=complaint.severity,
            status=complaint.status,
            title=complaint.title,
            city=complaint.city,
            latitude=complaint.latitude,
            longitude=complaint.longitude,
            upvotes=complaint.upvotes,
            created_at=complaint.created_at,
            thumbnail_url=thumbnail
        ))
    
    total_pages = (total + page_size - 1) // page_size
    
    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        has_next=page < total_pages,
        has_prev=page > 1
    )


@router.get("/{complaint_id}", response_model=ComplaintResponse)
async def get_complaint(
    complaint_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """
    Get a single complaint by ID.
    """
    query = select(Complaint).options(
        selectinload(Complaint.images),
        selectinload(Complaint.status_history)
    ).where(Complaint.id == complaint_id)
    
    result = await db.execute(query)
    complaint = result.scalar_one_or_none()
    
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Complaint not found"
        )
    
    # Increment view count
    complaint.views += 1
    
    return ComplaintResponse.model_validate(complaint)


@router.patch("/{complaint_id}/status", response_model=ComplaintResponse)
async def update_complaint_status(
    complaint_id: UUID,
    status_update: ComplaintStatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_government_user)
):
    """
    Update complaint status (government officials only).
    """
    query = select(Complaint).options(
        selectinload(Complaint.images),
        selectinload(Complaint.status_history)
    ).where(Complaint.id == complaint_id)
    
    result = await db.execute(query)
    complaint = result.scalar_one_or_none()
    
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Complaint not found"
        )
    
    # Create status history entry
    history = ComplaintStatusHistory(
        complaint_id=complaint_id,
        from_status=complaint.status,
        to_status=status_update.status,
        changed_by_id=current_user.id,
        notes=status_update.notes
    )
    db.add(history)
    
    # Update complaint
    old_status = complaint.status
    complaint.status = status_update.status
    
    if status_update.assigned_worker_id:
        complaint.assigned_worker_id = status_update.assigned_worker_id
        complaint.assigned_at = datetime.now(timezone.utc)
    
    # Update timestamps based on status
    if status_update.status == ComplaintStatus.VERIFIED:
        complaint.verified_at = datetime.now(timezone.utc)
    elif status_update.status == ComplaintStatus.COMPLETED:
        complaint.resolved_at = datetime.now(timezone.utc)
    elif status_update.status == ComplaintStatus.CLOSED:
        complaint.closed_at = datetime.now(timezone.utc)
    
    await db.flush()
    await db.refresh(complaint, ["images", "status_history"])
    
    return ComplaintResponse.model_validate(complaint)


@router.post("/{complaint_id}/verify", response_model=ComplaintResponse)
async def citizen_verify_complaint(
    complaint_id: UUID,
    verification: CitizenVerificationRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Citizen verification of a resolved complaint.
    """
    query = select(Complaint).options(
        selectinload(Complaint.images),
        selectinload(Complaint.status_history)
    ).where(
        Complaint.id == complaint_id,
        Complaint.user_id == current_user.id,
        Complaint.status == ComplaintStatus.COMPLETED
    )
    
    result = await db.execute(query)
    complaint = result.scalar_one_or_none()
    
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Complaint not found or not eligible for verification"
        )
    
    # Update complaint
    complaint.citizen_feedback = verification.feedback
    complaint.citizen_rating = verification.rating
    
    if verification.is_resolved:
        complaint.status = ComplaintStatus.CITIZEN_VERIFIED
        
        # Award bonus points for verification
        await GamificationService.award_points(
            db,
            current_user,
            settings.POINTS_PER_VERIFICATION,
            TransactionType.EARNED_VERIFICATION,
            complaint.id,
            f"Verified resolution of complaint #{complaint.complaint_number}"
        )
        
        # Update user stats
        current_user.complaints_resolved += 1
    
    # Create status history
    history = ComplaintStatusHistory(
        complaint_id=complaint_id,
        from_status=ComplaintStatus.COMPLETED,
        to_status=complaint.status,
        changed_by_id=current_user.id,
        notes=f"Citizen verification - Rating: {verification.rating}/5"
    )
    db.add(history)
    
    await db.flush()
    await db.refresh(complaint, ["images", "status_history"])
    
    return ComplaintResponse.model_validate(complaint)


@router.post("/{complaint_id}/upvote", response_model=MessageResponse)
async def upvote_complaint(
    complaint_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Upvote/support a complaint.
    """
    # Check if already voted
    vote_query = select(Vote).where(
        Vote.complaint_id == complaint_id,
        Vote.user_id == current_user.id
    )
    result = await db.execute(vote_query)
    existing_vote = result.scalar_one_or_none()
    
    if existing_vote:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Already upvoted this complaint"
        )
    
    # Get complaint
    complaint_query = select(Complaint).where(Complaint.id == complaint_id)
    result = await db.execute(complaint_query)
    complaint = result.scalar_one_or_none()
    
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Complaint not found"
        )
    
    # Create vote
    vote = Vote(
        complaint_id=complaint_id,
        user_id=current_user.id
    )
    db.add(vote)
    
    # Update complaint upvote count
    complaint.upvotes += 1
    
    return MessageResponse(message="Successfully upvoted complaint")


@router.post("/{complaint_id}/comments", response_model=CommentResponse)
async def add_comment(
    complaint_id: UUID,
    comment_data: CommentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Add a comment to a complaint.
    """
    # Verify complaint exists
    complaint_query = select(Complaint).where(Complaint.id == complaint_id)
    result = await db.execute(complaint_query)
    complaint = result.scalar_one_or_none()
    
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Complaint not found"
        )
    
    # Create comment
    comment = Comment(
        complaint_id=complaint_id,
        user_id=current_user.id,
        content=comment_data.content,
        is_official=current_user.role.value in ["government", "admin"]
    )
    db.add(comment)
    await db.flush()
    
    return CommentResponse(
        id=comment.id,
        user_id=current_user.id,
        user_name=current_user.full_name,
        user_avatar=current_user.avatar_url,
        content=comment.content,
        is_official=comment.is_official,
        created_at=comment.created_at
    )


@router.get("/{complaint_id}/comments", response_model=List[CommentResponse])
async def get_comments(
    complaint_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """
    Get comments for a complaint.
    """
    query = select(Comment, User).join(
        User, Comment.user_id == User.id
    ).where(
        Comment.complaint_id == complaint_id
    ).order_by(Comment.created_at.asc())
    
    result = await db.execute(query)
    rows = result.all()
    
    return [
        CommentResponse(
            id=comment.id,
            user_id=user.id,
            user_name=user.full_name,
            user_avatar=user.avatar_url,
            content=comment.content,
            is_official=comment.is_official,
            created_at=comment.created_at
        )
        for comment, user in rows
    ]
