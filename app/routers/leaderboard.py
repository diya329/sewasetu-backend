"""
Leaderboard and gamification routes.
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User, UserLevel
from app.models.reward import Badge, UserBadge, Reward, RewardRedemption, PointTransaction
from app.schemas.user import UserPublicResponse
from app.services.gamification import GamificationService


router = APIRouter(prefix="/leaderboard", tags=["Leaderboard"])


@router.get("/top", response_model=List[dict])
async def get_leaderboard(
    scope: str = Query("india", pattern="^(india|state|city)$"),
    city: Optional[str] = None,
    state: Optional[str] = None,
    limit: int = Query(10, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    """
    Get top users leaderboard.
    Scope can be: india, state, city
    """
    leaders = await GamificationService.get_leaderboard(
        db,
        city=city if scope == "city" else None,
        state=state if scope == "state" else None,
        limit=limit
    )
    
    return [
        {
            "rank": rank,
            "user": UserPublicResponse.model_validate(user),
        }
        for user, rank in leaders
    ]


@router.get("/my-rank")
async def get_my_rank(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get current user's rank and statistics.
    """
    # Count users with more points
    query = select(func.count()).select_from(User).where(
        User.total_points > current_user.total_points,
        User.is_active == True
    )
    result = await db.execute(query)
    users_above = result.scalar()
    
    rank = users_above + 1
    
    # Get user's badges
    badges_query = select(Badge).join(UserBadge).where(
        UserBadge.user_id == current_user.id
    )
    badges_result = await db.execute(badges_query)
    badges = badges_result.scalars().all()
    
    # Calculate next level progress
    from app.services.gamification import LEVEL_THRESHOLDS
    
    current_threshold = LEVEL_THRESHOLDS[current_user.level]
    next_level = None
    next_threshold = None
    
    levels = list(LEVEL_THRESHOLDS.keys())
    current_index = levels.index(current_user.level)
    
    if current_index < len(levels) - 1:
        next_level = levels[current_index + 1]
        next_threshold = LEVEL_THRESHOLDS[next_level]
    
    progress = 100 if not next_threshold else (
        (current_user.total_points - current_threshold) /
        (next_threshold - current_threshold) * 100
    )
    
    return {
        "rank": rank,
        "total_points": current_user.total_points,
        "level": current_user.level,
        "complaints_filed": current_user.complaints_filed,
        "complaints_resolved": current_user.complaints_resolved,
        "badges": [
            {
                "type": b.badge_type,
                "name": b.name,
                "icon_url": b.icon_url
            }
            for b in badges
        ],
        "next_level": next_level,
        "progress_to_next": round(progress, 1)
    }
