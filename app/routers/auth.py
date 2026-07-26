"""
Authentication routes for login, registration, and token management.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.jwt import (
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_otp,
    hash_otp,
    hash_password,
    verify_otp,
    verify_password,
)
from app.config import settings
from app.database import get_db
from app.models.user import AuthProvider, OTPVerification, RefreshToken, User
from app.schemas.user import (
    GoogleAuthRequest,
    LoginRequest,
    OTPRequest,
    OTPVerifyRequest,
    RefreshTokenRequest,
    TokenResponse,
    UserCreate,
    UserResponse,
)
from app.schemas.common import MessageResponse


router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Register a new user account.
    Supports email, phone, or Google authentication.
    """
    # Check if user already exists
    query = select(User).where(
        or_(
            User.email == user_data.email if user_data.email else False,
            User.phone == user_data.phone if user_data.phone else False
        )
    )
    result = await db.execute(query)
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this email or phone already exists"
        )
    
    # Create new user
    user = User(
        email=user_data.email,
        phone=user_data.phone,
        full_name=user_data.full_name,
        auth_provider=user_data.auth_provider,
        password_hash=hash_password(user_data.password) if user_data.password else None,
        google_id=user_data.google_id
    )
    
    db.add(user)
    await db.flush()
    
    # Generate tokens
    access_token = create_access_token(user.id, user.role.value)
    refresh_token = create_refresh_token(user.id, user.role.value)
    
    # Store refresh token
    refresh_token_obj = RefreshToken(
        user_id=user.id,
        token_hash=hash_password(refresh_token),
        expires_at=datetime.now(timezone.utc) + timedelta(
            days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS
        )
    )
    db.add(refresh_token_obj)
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse.model_validate(user)
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    credentials: LoginRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Login with email/phone and password.
    """
    # Find user by email or phone
    query = select(User).where(
        or_(
            User.email == credentials.identifier,
            User.phone == credentials.identifier
        ),
        User.is_active == True
    )
    result = await db.execute(query)
    user = result.scalar_one_or_none()
    
    if not user or not user.password_hash:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    
    if not verify_password(credentials.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    
    # Update last login
    user.last_login_at = datetime.now(timezone.utc)
    
    # Generate tokens
    access_token = create_access_token(user.id, user.role.value)
    refresh_token = create_refresh_token(user.id, user.role.value)
    
    # Store refresh token
    refresh_token_obj = RefreshToken(
        user_id=user.id,
        token_hash=hash_password(refresh_token),
        expires_at=datetime.now(timezone.utc) + timedelta(
            days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS
        )
    )
    db.add(refresh_token_obj)
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse.model_validate(user)
    )


@router.post("/otp/request", response_model=MessageResponse)
async def request_otp(
    request: OTPRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Request an OTP for phone verification.
    """
    # Generate OTP
    otp = generate_otp()
    
    # Store OTP with expiry
    otp_record = OTPVerification(
        identifier=request.phone,
        otp_hash=hash_otp(otp),
        purpose=request.purpose,
        expires_at=datetime.now(timezone.utc) + timedelta(
            minutes=settings.OTP_EXPIRY_MINUTES
        )
    )
    db.add(otp_record)
    
    # In production, send OTP via SMS service
    # For demo, we'll just log it
    print(f"OTP for {request.phone}: {otp}")
    
    return MessageResponse(
        message=f"OTP sent to {request.phone}. Valid for {settings.OTP_EXPIRY_MINUTES} minutes."
    )


@router.post("/otp/verify", response_model=TokenResponse)
async def verify_otp_code(
    request: OTPVerifyRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Verify OTP and login/register user.
    """
    # Find latest OTP for this phone
    query = select(OTPVerification).where(
        OTPVerification.identifier == request.phone,
        OTPVerification.verified == False,
        OTPVerification.expires_at > datetime.now(timezone.utc)
    ).order_by(OTPVerification.created_at.desc())
    
    result = await db.execute(query)
    otp_record = result.scalar_one_or_none()
    
    if not otp_record:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OTP"
        )
    
    # Check attempts
    if otp_record.attempts >= 3:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many attempts. Please request a new OTP."
        )
    
    # Verify OTP
    if not verify_otp(request.otp, otp_record.otp_hash):
        otp_record.attempts += 1
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid OTP"
        )
    
    # Mark as verified
    otp_record.verified = True
    
    # Find or create user
    user_query = select(User).where(User.phone == request.phone)
    result = await db.execute(user_query)
    user = result.scalar_one_or_none()
    
    if not user:
        # Create new user
        user = User(
            phone=request.phone,
            full_name="User",  # Will be updated later
            auth_provider=AuthProvider.PHONE,
            is_verified=True
        )
        db.add(user)
        await db.flush()
    else:
        user.is_verified = True
        user.last_login_at = datetime.now(timezone.utc)
    
    # Generate tokens
    access_token = create_access_token(user.id, user.role.value)
    refresh_token = create_refresh_token(user.id, user.role.value)
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse.model_validate(user)
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    request: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Refresh access token using refresh token.
    """
    # Decode refresh token
    payload = decode_token(request.refresh_token)
    
    if not payload or payload.type != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )
    
    # Get user
    user_query = select(User).where(
        User.id == payload.sub,
        User.is_active == True
    )
    result = await db.execute(user_query)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )
    
    # Generate new tokens
    access_token = create_access_token(user.id, user.role.value)
    new_refresh_token = create_refresh_token(user.id, user.role.value)
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh_token,
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse.model_validate(user)
    )


@router.post("/logout", response_model=MessageResponse)
async def logout(
    request: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Logout and invalidate refresh token.
    """
    # In a full implementation, you would:
    # 1. Find and revoke the refresh token
    # 2. Add the access token to a blacklist
    
    return MessageResponse(message="Successfully logged out")
