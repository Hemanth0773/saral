"""
Dashboard and User Profile API routes.
Handles dashboard statistics, profile picture upload, and user preferences.
"""

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import Optional

from app.core.config import settings
from app.core.logging import get_logger
from app.schemas.document import ErrorResponse
from app.services import auth_service, history_service
from app.db.database import get_db

logger = get_logger(__name__)

router = APIRouter(prefix="/user", tags=["user"])


async def get_current_user_id(
    request: Request,
    db: Session = Depends(get_db),
) -> str:
    """
    Dependency to get the current authenticated user's ID.
    """
    token = request.cookies.get("access_token")
    if not token:
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header[7:]

    if not token:
        raise HTTPException(
            status_code=401,
            detail={
                "success": False,
                "error": {
                    "code": "UNAUTHORIZED",
                    "message": "Authentication required"
                }
            }
        )

    try:
        payload = auth_service.verify_access_token(token)
        user_id = payload["sub"]
    except auth_service.TokenError as e:
        raise HTTPException(
            status_code=401,
            detail={
                "success": False,
                "error": {
                    "code": "INVALID_TOKEN",
                    "message": str(e)
                }
            }
        )

    user = auth_service.get_user_by_id(db, user_id)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=401,
            detail={
                "success": False,
                "error": {
                    "code": "USER_NOT_FOUND",
                    "message": "User not found or deactivated"
                }
            }
        )

    return user_id


@router.get(
    "/dashboard/stats",
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        500: {"model": ErrorResponse, "description": "Server error"},
    },
    summary="Get dashboard statistics for the authenticated user",
    description="Returns document counts, reading time saved, and other dashboard metrics.",
)
async def get_dashboard_stats(
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """
    Get dashboard statistics for the authenticated user.
    """
    try:
        # Get total document count
        total_documents = db.query(history_service.DocumentHistory).filter(
            history_service.DocumentHistory.user_id == user_id
        ).count()

        # Get saved in history count (completed status)
        saved_in_history = db.query(history_service.DocumentHistory).filter(
            history_service.DocumentHistory.user_id == user_id,
            history_service.DocumentHistory.processing_status == "completed"
        ).count()

        # Calculate reading time saved (simplified estimation)
        # Average document takes 150 words/min to read original, 250 words/min simplified
        docs = db.query(history_service.DocumentHistory).filter(
            history_service.DocumentHistory.user_id == user_id,
            history_service.DocumentHistory.processing_status == "completed"
        ).all()
        
        reading_time_saved = sum(
            (d.word_count or 0) / 150 - (d.word_count or 0) / 250
            for d in docs
        )
        reading_time_saved = round(max(0, reading_time_saved), 1)

        return {
            "success": True,
            "stats": {
                "total_documents": total_documents,
                "saved_in_history": saved_in_history,
                "reading_time_saved": reading_time_saved,
            }
        }

    except Exception as e:
        logger.error(f"Dashboard stats error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": {
                    "code": "STATS_FAILED",
                    "message": "Failed to fetch dashboard statistics"
                }
            }
        )


@router.post(
    "/profile/picture",
    responses={
        400: {"model": ErrorResponse, "description": "Invalid file type or size"},
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        500: {"model": ErrorResponse, "description": "Server error"},
    },
    summary="Upload profile picture",
    description="Upload a profile picture (JPG, PNG, WebP, max 4MB).",
)
async def upload_profile_picture(
    file: UploadFile = File(...),
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """
    Upload a profile picture for the authenticated user.
    """
    # Validate file type
    allowed_types = ["image/jpeg", "image/png", "image/webp"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": {
                    "code": "INVALID_FILE_TYPE",
                    "message": "Only JPG, PNG, or WebP files are allowed"
                }
            }
        )

    # Validate file size (4MB)
    content = await file.read()
    if len(content) > 4 * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": {
                    "code": "FILE_TOO_LARGE",
                    "message": "File size must be less than 4MB"
                }
            }
        )

    # For now, store as base64 or return a placeholder URL
    # In production, you'd upload to S3 or similar
    import base64
    encoded = base64.b64encode(content).decode('utf-8')
    picture_url = f"data:{file.content_type};base64,{encoded}"

    # Update user profile
    user = auth_service.update_user_profile(
        db=db,
        user_id=user_id,
        profile_picture_url=picture_url,
    )

    return {
        "success": True,
        "message": "Profile picture uploaded successfully",
        "profile_picture_url": picture_url,
    }


@router.delete(
    "/profile/picture",
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        500: {"model": ErrorResponse, "description": "Server error"},
    },
    summary="Remove profile picture",
    description="Remove the user's profile picture.",
)
async def remove_profile_picture(
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """
    Remove the user's profile picture.
    """
    try:
        user = auth_service.update_user_profile(
            db=db,
            user_id=user_id,
            profile_picture_url=None,
        )

        return {
            "success": True,
            "message": "Profile picture removed successfully",
        }
    except Exception as e:
        logger.error(f"Remove profile picture error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": {
                    "code": "REMOVE_PICTURE_FAILED",
                    "message": "Failed to remove profile picture"
                }
            }
        )


@router.get(
    "/preferences",
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        500: {"model": ErrorResponse, "description": "Server error"},
    },
    summary="Get user preferences",
    description="Returns the user's reading and audio preferences.",
)
async def get_preferences(
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """
    Get user preferences (reading level, speech speed, high contrast).
    Currently returns defaults - in future, store in database.
    """
    # For now, return defaults - preferences are stored in localStorage on frontend
    return {
        "success": True,
        "preferences": {
            "reading_level": "standard",
            "speech_speed": 1.0,
            "high_contrast": False,
        }
    }


@router.patch(
    "/preferences",
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        500: {"model": ErrorResponse, "description": "Server error"},
    },
    summary="Update user preferences",
    description="Updates the user's reading and audio preferences.",
)
async def update_preferences(
    reading_level: Optional[str] = Form(None),
    speech_speed: Optional[float] = Form(None),
    high_contrast: Optional[bool] = Form(None),
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """
    Update user preferences.
    Currently stores in localStorage on frontend - this endpoint is a placeholder for future backend storage.
    """
    # Validate reading_level
    if reading_level and reading_level not in ["standard", "ultra-simple"]:
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": {
                    "code": "INVALID_READING_LEVEL",
                    "message": "Reading level must be 'standard' or 'ultra-simple'"
                }
            }
        )

    # Validate speech_speed
    if speech_speed is not None and (speech_speed < 0.8 or speech_speed > 1.5):
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "error": {
                    "code": "INVALID_SPEECH_SPEED",
                    "message": "Speech speed must be between 0.8 and 1.5"
                }
            }
        )

    # In future, store in database
    # For now, just return success
    return {
        "success": True,
        "message": "Preferences updated successfully",
        "preferences": {
            "reading_level": reading_level or "standard",
            "speech_speed": speech_speed or 1.0,
            "high_contrast": high_contrast or False,
        }
    }