"""
Document processing history API routes.
Provides endpoints for retrieving previously processed document history scoped to authenticated users.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session
from typing import Optional

from app.core.logging import get_logger
from app.schemas.document import ErrorResponse
from app.services import history_service, auth_service
from app.db.database import get_db

logger = get_logger(__name__)

router = APIRouter()


async def get_current_user_id(
    request: Request,
    db: Session = Depends(get_db),
) -> str:
    """
    Dependency to get the current authenticated user's ID.
    """
    # Get token from cookie or header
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
    "/history",
    responses={
        400: {"model": ErrorResponse, "description": "Invalid pagination parameters"},
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        500: {"model": ErrorResponse, "description": "Internal server error"},
        503: {"model": ErrorResponse, "description": "Database unavailable"},
    },
    tags=["history"],
    summary="List authenticated user's document processing history",
    description="""Retrieve paginated list of the authenticated user's previously processed documents.

    Returns documents ordered by most recent processing time.
    Each record contains metadata from the processing pipeline including
    document ID, filename, language, readability scores, simplified text,
    and validation status.

    **Pagination**
    - `page`: Page number, minimum 1 (default: 1)
    - `limit`: Items per page, between 1 and 50 (default: 10)

    **Search & Filter**
    - `search`: Search by document title/filename
    - `sort`: Sort order: newest, oldest, alpha, grade (default: newest)
    - `filter`: Filter category: all, recent, gazette, pension, legal, scheme, tax (default: all)

    Requires authentication.
    """,
)
async def list_history(
    request: Request,
    page: int = Query(default=1, ge=1, description="Page number (minimum: 1)"),
    limit: int = Query(default=10, ge=1, le=50, description="Items per page (1-50)"),
    search: Optional[str] = Query(default=None, description="Search query for document title/filename"),
    sort: str = Query(default="newest", pattern="^(newest|oldest|alpha|grade)$", description="Sort order"),
    filter: Optional[str] = Query(default="all", description="Filter category"),
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """
    List authenticated user's document processing history with pagination, search, sort, and filter.
    """
    try:
        logger.info(f"History list request: user_id={user_id}, page={page}, limit={limit}, search={search}, sort={sort}, filter={filter}")

        result = history_service.list_history(
            db=db,
            user_id=user_id,
            page=page,
            limit=limit,
            search=search,
            sort=sort,
            filter_category=filter,
        )

        items = [history_service.serialize_history_record(record) for record in result["items"]]

        response_data = {
            "success": True,
            "items": items,
            "page": result["page"],
            "limit": result["limit"],
            "total": result["total"],
            "total_pages": result["total_pages"],
        }

        logger.info(f"History list returned {len(items)} records (total={result['total']}) for user_id={user_id}")
        return response_data

    except history_service.DatabaseError as e:
        logger.error(f"Database error in list_history: {str(e)}")
        raise HTTPException(
            status_code=503,
            detail={
                "success": False,
                "error": {
                    "code": "DATABASE_ERROR",
                    "message": "Unable to access document history."
                }
            }
        )
    except Exception as e:
        logger.error(f"Unexpected error in list_history: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": {
                    "code": "HISTORY_LIST_FAILED",
                    "message": "An unexpected error occurred while retrieving history."
                }
            }
        )


@router.get(
    "/history/{history_id}",
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        404: {"model": ErrorResponse, "description": "Document history not found"},
        503: {"model": ErrorResponse, "description": "Database unavailable"},
        500: {"model": ErrorResponse, "description": "Internal server error"},
    },
    tags=["history"],
    summary="Get document history detail by history ID",
    description="""Retrieve detailed processing history for a specific history record.

    Returns the full processing metadata including:
    - Document ID, filename, processing status
    - Original and target languages
    - Readability metrics (original and simplified grade levels)
    - Original extracted text
    - Simplified text output
    - Instant Summary
    - Important extracted facts
    - Validation results and warnings
    - Audio information if available
    - Timestamps

    The history record must belong to the authenticated user.
    Requires authentication.
    """,
)
async def get_history_detail(
    history_id: str,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """
    Retrieve detailed history for a specific history record ID.
    """
    try:
        logger.info(f"History detail request: user_id={user_id}, history_id={history_id}")

        record = history_service.get_history_by_id(db, history_id, user_id=user_id)

        if not record:
            logger.info(f"No history found for history_id: {history_id} (user: {user_id})")
            raise HTTPException(
                status_code=404,
                detail={
                    "success": False,
                    "error": {
                        "code": "HISTORY_NOT_FOUND",
                        "message": f"No history found for ID: {history_id}"
                    }
                }
            )

        serialized = history_service.serialize_history_record(record)

        response_data = {
            "success": True,
            "history": serialized,
        }

        logger.info(f"History detail returned for history_id={history_id}, user_id={user_id}")
        return response_data

    except HTTPException:
        raise
    except history_service.DatabaseError as e:
        logger.error(f"Database error in get_history_detail: {str(e)}")
        raise HTTPException(
            status_code=503,
            detail={
                "success": False,
                "error": {
                    "code": "DATABASE_ERROR",
                    "message": "Unable to access document history."
                }
            }
        )
    except Exception as e:
        logger.error(f"Unexpected error in get_history_detail: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": {
                    "code": "HISTORY_LOOKUP_FAILED",
                    "message": "An unexpected error occurred while retrieving document history."
                }
            }
        )


@router.delete(
    "/history/{history_id}",
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        404: {"model": ErrorResponse, "description": "Document history not found"},
        503: {"model": ErrorResponse, "description": "Database unavailable"},
        500: {"model": ErrorResponse, "description": "Internal server error"},
    },
    tags=["history"],
    summary="Delete a history record",
    description="""Delete a specific history record belonging to the authenticated user.

    This action is irreversible and will permanently remove the simplified text,
    validation results, and any associated audio from the user's history.

    Requires authentication.
    """,
)
async def delete_history(
    history_id: str,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """
    Delete a history record for the authenticated user.
    """
    try:
        logger.info(f"History delete request: user_id={user_id}, history_id={history_id}")

        deleted = history_service.delete_history_by_id(db, history_id, user_id)

        if not deleted:
            logger.info(f"History not found for deletion: history_id={history_id} (user: {user_id})")
            raise HTTPException(
                status_code=404,
                detail={
                    "success": False,
                    "error": {
                        "code": "HISTORY_NOT_FOUND",
                        "message": f"No history found for ID: {history_id}"
                    }
                }
            )

        response_data = {
            "success": True,
            "message": "History record deleted successfully",
        }

        logger.info(f"History deleted: history_id={history_id}, user_id={user_id}")
        return response_data

    except HTTPException:
        raise
    except history_service.DatabaseError as e:
        logger.error(f"Database error in delete_history: {str(e)}")
        raise HTTPException(
            status_code=503,
            detail={
                "success": False,
                "error": {
                    "code": "DATABASE_ERROR",
                    "message": "Unable to delete document history."
                }
            }
        )
    except Exception as e:
        logger.error(f"Unexpected error in delete_history: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": {
                    "code": "HISTORY_DELETE_FAILED",
                    "message": "An unexpected error occurred while deleting document history."
                }
            }
        )


@router.get(
    "/history/document/{document_id}",
    responses={
        401: {"model": ErrorResponse, "description": "Not authenticated"},
        404: {"model": ErrorResponse, "description": "Document history not found"},
        503: {"model": ErrorResponse, "description": "Database unavailable"},
        500: {"model": ErrorResponse, "description": "Internal server error"},
    },
    tags=["history"],
    summary="Get document history by document ID (legacy endpoint)",
    description="""Retrieve processing history for a specific document ID.

    Since a document may be processed multiple times, this endpoint returns all history
    records for the given document_id belonging to the authenticated user, ordered newest first.

    This is a legacy endpoint maintained for backward compatibility.
    Requires authentication.
    """,
)
async def get_history_by_document_id(
    document_id: str,
    user_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
):
    """
    Retrieve history for a specific document ID (legacy endpoint).
    """
    try:
        logger.info(f"History lookup by document_id: user_id={user_id}, document_id={document_id}")

        records = history_service.get_history_by_document_id(db, document_id, user_id=user_id)

        if not records:
            logger.info(f"No history found for document_id: {document_id} (user: {user_id})")
            raise HTTPException(
                status_code=404,
                detail={
                    "success": False,
                    "error": {
                        "code": "HISTORY_NOT_FOUND",
                        "message": f"No history found for document ID: {document_id}"
                    }
                }
            )

        # Return all records for this document_id (may be multiple if re-processed)
        items = [history_service.serialize_history_record(record) for record in records]

        # Primary response is the most recent record
        primary = items[0]

        response_data = {
            "success": True,
            "history": primary,
            "all_records": items if len(items) > 1 else None,
            "total_records": len(items),
        }

        logger.info(f"History lookup returned {len(items)} records for document_id={document_id}, user_id={user_id}")
        return response_data

    except HTTPException:
        raise
    except history_service.DatabaseError as e:
        logger.error(f"Database error in get_history_by_document_id: {str(e)}")
        raise HTTPException(
            status_code=503,
            detail={
                "success": False,
                "error": {
                    "code": "DATABASE_ERROR",
                    "message": "Unable to access document history."
                }
            }
        )
    except Exception as e:
        logger.error(f"Unexpected error in get_history_by_document_id: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "error": {
                    "code": "HISTORY_LOOKUP_FAILED",
                    "message": "An unexpected error occurred while retrieving document history."
                }
            }
        )