"""
Export all models for easy importing.
"""

from app.models.user import (
    User,
    UserRole,
    UserLevel,
    AuthProvider,
    OTPVerification,
    RefreshToken,
)
from app.models.complaint import (
    Complaint,
    ComplaintCategory,
    WasteType,
    Severity,
    ComplaintStatus,
    GarbageSize,
    ComplaintImage,
    ComplaintStatusHistory,
    Comment,
    Vote,
)
from app.models.department import Department
from app.models.reward import (
    Badge,
    BadgeType,
    UserBadge,
    Reward,
    RewardType,
    RewardRedemption,
    PointTransaction,
    TransactionType,
)
from app.models.notification import Notification, NotificationType

__all__ = [
    # User
    "User",
    "UserRole",
    "UserLevel",
    "AuthProvider",
    "OTPVerification",
    "RefreshToken",
    # Complaint
    "Complaint",
    "ComplaintCategory",
    "WasteType",
    "Severity",
    "ComplaintStatus",
    "GarbageSize",
    "ComplaintImage",
    "ComplaintStatusHistory",
    "Comment",
    "Vote",
    # Department
    "Department",
    # Reward
    "Badge",
    "BadgeType",
    "UserBadge",
    "Reward",
    "RewardType",
    "RewardRedemption",
    "PointTransaction",
    "TransactionType",
    # Notification
    "Notification",
    "NotificationType",
]
