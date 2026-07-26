"""
Gamification service for points, badges, and levels.
"""

from typing import List, Optional, Tuple
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.user import User, UserLevel
from app.models.reward import (
    Badge,
    BadgeType,
    UserBadge,
    PointTransaction,
    TransactionType,
)


# Level thresholds
LEVEL_THRESHOLDS = {
    UserLevel.CITIZEN: 0,
    UserLevel.VOLUNTEER: 100,
    UserLevel.GUARDIAN: 500,
    UserLevel.CHAMPION: 1000,
    UserLevel.AMBASSADOR: 2500,
    UserLevel.NATIONAL_HERO: 5000,
}


class GamificationService:
    """Service for managing user points, badges, and levels."""
    
    @classmethod
    async def award_points(
        cls,
        db: AsyncSession,
        user: User,
        points: int,
        transaction_type: TransactionType,
        reference_id: Optional[UUID] = None,
        description: str = ""
    ) -> PointTransaction:
        """
        Award points to a user and record the transaction.
        Also checks for level ups and badge eligibility.
        """
        # Update user points
        user.total_points += points
        
        # Create transaction record
        transaction = PointTransaction(
            user_id=user.id,
            transaction_type=transaction_type,
            points=points,
            balance_after=user.total_points,
            reference_id=reference_id,
            description=description
        )
        db.add(transaction)
        
        # Check for level up
        new_level = cls._calculate_level(user.total_points)
        if new_level != user.level:
            user.level = new_level
        
        # Check for badge eligibility
        await cls._check_badge_eligibility(db, user)
        
        await db.flush()
        return transaction
    
    @classmethod
    def _calculate_level(cls, total_points: int) -> UserLevel:
        """Calculate user level based on total points."""
        current_level = UserLevel.CITIZEN
        
        for level, threshold in sorted(
            LEVEL_THRESHOLDS.items(),
            key=lambda x: x[1],
            reverse=True
        ):
            if total_points >= threshold:
                current_level = level
                break
        
        return current_level
    
    @classmethod
    async def _check_badge_eligibility(
        cls,
        db: AsyncSession,
        user: User
    ) -> List[Badge]:
        """Check and award any eligible badges."""
        awarded_badges = []
        
        # Get user's existing badges
        existing_query = select(UserBadge.badge_id).where(
            UserBadge.user_id == user.id
        )
        result = await db.execute(existing_query)
        existing_badge_ids = {row[0] for row in result.fetchall()}
        
        # Get all active badges
        badges_query = select(Badge).where(Badge.is_active == True)
        result = await db.execute(badges_query)
        all_badges = result.scalars().all()
        
        for badge in all_badges:
            if badge.id in existing_badge_ids:
                continue
            
            eligible = await cls._check_badge_criteria(db, user, badge)
            if eligible:
                user_badge = UserBadge(
                    user_id=user.id,
                    badge_id=badge.id
                )
                db.add(user_badge)
                awarded_badges.append(badge)
        
        return awarded_badges
    
    @classmethod
    async def _check_badge_criteria(
        cls,
        db: AsyncSession,
        user: User,
        badge: Badge
    ) -> bool:
        """Check if user meets criteria for a specific badge."""
        if badge.badge_type == BadgeType.FIRST_COMPLAINT:
            return user.complaints_filed >= 1
        
        elif badge.badge_type == BadgeType.HUNDRED_POINTS:
            return user.total_points >= 100
        
        elif badge.badge_type == BadgeType.CLEAN_INDIA_HERO:
            return user.complaints_resolved >= 10
        
        elif badge.badge_type == BadgeType.COMMUNITY_LEADER:
            return user.total_points >= 1000
        
        # Points threshold badges
        elif badge.points_required > 0:
            return user.total_points >= badge.points_required
        
        return False
    
    @classmethod
    async def get_leaderboard(
        cls,
        db: AsyncSession,
        city: Optional[str] = None,
        state: Optional[str] = None,
        limit: int = 10
    ) -> List[Tuple[User, int]]:
        """
        Get leaderboard of top users.
        Can be filtered by city or state.
        """
        query = select(User).where(User.is_active == True)
        
        if city:
            query = query.where(User.city == city)
        elif state:
            query = query.where(User.state == state)
        
        query = query.order_by(User.total_points.desc()).limit(limit)
        
        result = await db.execute(query)
        users = result.scalars().all()
        
        return [(user, idx + 1) for idx, user in enumerate(users)]
