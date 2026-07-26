"""
Cloudinary service for image upload and management.
"""

import cloudinary
import cloudinary.uploader
from cloudinary.utils import cloudinary_url
from fastapi import UploadFile
from typing import Optional, Tuple

from app.config import settings


# Configure Cloudinary
cloudinary.config(
    cloud_name=settings.CLOUDINARY_CLOUD_NAME,
    api_key=settings.CLOUDINARY_API_KEY,
    api_secret=settings.CLOUDINARY_API_SECRET,
    secure=True
)


class CloudinaryService:
    """Service for handling image uploads to Cloudinary."""
    
    ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp", "image/heic"}
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
    
    @classmethod
    async def upload_complaint_image(
        cls,
        file: UploadFile,
        complaint_id: str
    ) -> Tuple[str, str]:
        """
        Upload a complaint image to Cloudinary.
        Returns tuple of (image_url, thumbnail_url).
        """
        # Validate file type
        if file.content_type not in cls.ALLOWED_TYPES:
            raise ValueError(f"Invalid file type: {file.content_type}")
        
        # Read file content
        content = await file.read()
        
        # Validate file size
        if len(content) > cls.MAX_FILE_SIZE:
            raise ValueError("File size exceeds 10MB limit")
        
        # Upload to Cloudinary
        result = cloudinary.uploader.upload(
            content,
            folder=f"sewasetu/complaints/{complaint_id}",
            resource_type="image",
            transformation=[
                {"width": 1920, "height": 1080, "crop": "limit"},
                {"quality": "auto:good"},
                {"fetch_format": "auto"}
            ],
            eager=[
                {"width": 400, "height": 300, "crop": "fill", "gravity": "auto"}
            ]
        )
        
        image_url = result["secure_url"]
        thumbnail_url = result["eager"][0]["secure_url"] if result.get("eager") else image_url
        
        return image_url, thumbnail_url
    
    @classmethod
    async def upload_avatar(
        cls,
        file: UploadFile,
        user_id: str
    ) -> str:
        """Upload a user avatar."""
        if file.content_type not in cls.ALLOWED_TYPES:
            raise ValueError(f"Invalid file type: {file.content_type}")
        
        content = await file.read()
        
        result = cloudinary.uploader.upload(
            content,
            folder="sewasetu/avatars",
            public_id=user_id,
            overwrite=True,
            resource_type="image",
            transformation=[
                {"width": 200, "height": 200, "crop": "fill", "gravity": "face"},
                {"quality": "auto:good"},
                {"fetch_format": "auto"}
            ]
        )
        
        return result["secure_url"]
    
    @classmethod
    async def delete_image(cls, public_id: str) -> bool:
        """Delete an image from Cloudinary."""
        try:
            result = cloudinary.uploader.destroy(public_id)
            return result.get("result") == "ok"
        except Exception:
            return False
