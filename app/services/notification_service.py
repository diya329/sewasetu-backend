"""
Notification service for push notifications via Firebase Cloud Messaging.
"""

from typing import Dict, List, Optional
from uuid import UUID

import firebase_admin
from firebase_admin import credentials, messaging

from app.config import settings
from app.models.notification import NotificationType


# Initialize Firebase Admin SDK
try:
    cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
    firebase_admin.initialize_app(cred)
except Exception:
    # Firebase not configured - notifications will be disabled
    pass


class NotificationService:
    """Service for sending push notifications."""
    
    NOTIFICATION_TEMPLATES = {
        NotificationType.COMPLAINT_UPDATE: {
            "title": "Complaint Update",
            "body": "Your complaint #{complaint_number} has been updated to: {status}"
        },
        NotificationType.COMPLAINT_RESOLVED: {
            "title": "🎉 Complaint Resolved!",
            "body": "Great news! Your complaint #{complaint_number} has been resolved."
        },
        NotificationType.BADGE_EARNED: {
            "title": "🏆 New Badge Earned!",
            "body": "Congratulations! You've earned the {badge_name} badge."
        },
        NotificationType.LEVEL_UP: {
            "title": "⬆️ Level Up!",
            "body": "You've reached {level} level! Keep up the great work."
        },
        NotificationType.NEARBY_HAZARD: {
            "title": "⚠️ Nearby Hazard Alert",
            "body": "A {category} issue has been reported near your location."
        },
    }
    
    @classmethod
    async def send_to_user(
        cls,
        fcm_token: str,
        notification_type: NotificationType,
        data: Dict[str, str],
        image_url: Optional[str] = None
    ) -> bool:
        """Send a notification to a single user."""
        template = cls.NOTIFICATION_TEMPLATES.get(notification_type)
        if not template:
            return False
        
        try:
            title = template["title"].format(**data)
            body = template["body"].format(**data)
        except KeyError:
            return False
        
        message = messaging.Message(
            notification=messaging.Notification(
                title=title,
                body=body,
                image=image_url
            ),
            data={
                "type": notification_type.value,
                **{k: str(v) for k, v in data.items()}
            },
            token=fcm_token,
            android=messaging.AndroidConfig(
                priority="high",
                notification=messaging.AndroidNotification(
                    icon="ic_notification",
                    color="#1565C0"
                )
            ),
            apns=messaging.APNSConfig(
                payload=messaging.APNSPayload(
                    aps=messaging.Aps(
                        badge=1,
                        sound="default"
                    )
                )
            )
        )
        
        try:
            messaging.send(message)
            return True
        except Exception:
            return False
    
    @classmethod
    async def send_to_topic(
        cls,
        topic: str,
        title: str,
        body: str,
        data: Optional[Dict[str, str]] = None
    ) -> bool:
        """Send a notification to all subscribers of a topic."""
        message = messaging.Message(
            notification=messaging.Notification(
                title=title,
                body=body
            ),
            data=data or {},
            topic=topic
        )
        
        try:
            messaging.send(message)
            return True
        except Exception:
            return False
    
    @classmethod
    async def send_to_nearby_users(
        cls,
        fcm_tokens: List[str],
        notification_type: NotificationType,
        data: Dict[str, str]
    ) -> int:
        """Send notifications to multiple users."""
        success_count = 0
        
        for token in fcm_tokens:
            if await cls.send_to_user(token, notification_type, data):
                success_count += 1
        
        return success_count
