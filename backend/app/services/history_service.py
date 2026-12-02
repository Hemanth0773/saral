"""
History service for document processing history.
Provides CRUD operations for DocumentHistory records scoped to users.
"""

import uuid
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
from sqlalchemy import func, or_

from app.core.logging import get_logger
from app.db.models import DocumentHistory

logger = get_logger(__name__)


class HistoryServiceError(Exception):
    """Base exception for history service errors"""
    pass


class DatabaseError(HistoryServiceError):
    """Exception raised when database operations fail"""
    pass


def generate_history_id() -> str:
    """Generate a unique UUID for history records."""
    return uuid.uuid4().hex


def record_history(
    db: Session,
    user_id: str,
    document_id: str,
    filename: Optional[str] = None,
    processing_status: str = "completed",
    original_language: str = "en",
    selected_language: Optional[str] = None,
    readability_original_grade: Optional[float] = None,
    readability_simplified_grade: Optional[float] = None,
    readability_target_grade: Optional[float] = None,
    readability_target_achieved: Optional[bool] = None,
    simplified_text: Optional[str] = None,
    original_text: Optional[str] = None,
    instant_summary: Optional[List[Dict[str, Any]]] = None,
    important_facts: Optional[List[Dict[str, Any]]] = None,
    validation_status: Optional[str] = None,
    validation_warnings: Optional[List[Dict[str, Any]]] = None,
    processing_time_ms: Optional[int] = None,
    text_length: Optional[int] = None,
    word_count: Optional[int] = None,
    source_type: Optional[str] = None,
    audio_url: Optional[str] = None,
    audio_language: Optional[str] = None,
    audio_duration_seconds: Optional[float] = None,
) -> DocumentHistory:
    """
    Create a new document history record for a user.

    Args:
        db: SQLAlchemy session
        user_id: Owner user ID
        document_id: Application document ID (doc_xxx format)
        filename: Original uploaded filename
        processing_status: completed, failed, partial
        original_language: Detected original language
        selected_language: Language used for output
        readability_original_grade: FK grade of original text (M8)
        readability_simplified_grade: FK grade of simplified text (M8)
        readability_target_grade: Target grade level (M8)
        readability_target_achieved: Whether target was achieved (M8)
        simplified_text: Simplified text output (M5)
        original_text: Original extracted text
        instant_summary: Structured instant summary items (M6)
        important_facts: Key extracted facts (M7)
        validation_status: PASS, FAIL, WARNING, INCONCLUSIVE (M7)
        validation_warnings: Structured validation warnings (M7)
        processing_time_ms: Total processing time
        text_length: Character length of original text
        word_count: Word count of original text
        source_type: Source type: pdf, image, text, url
        audio_url: Generated audio file URL (M10)
        audio_language: Audio language
        audio_duration_seconds: Audio duration in seconds

    Returns:
        Created DocumentHistory record

    Raises:
        DatabaseError: If database operation fails
    """
    try:
        history_id = generate_history_id()
        now = datetime.now(timezone.utc)

        # Serialize Pydantic model instances to dicts for JSON storage
        def serialize_field(value):
            if value is None:
                return None
            if hasattr(value, 'model_dump'):
                return value.model_dump()
            if hasattr(value, 'dict'):  # Pydantic v1 fallback
                return value.dict()
            if isinstance(value, list):
                return [serialize_field(item) for item in value]
            if isinstance(value, dict):
                return {k: serialize_field(v) for k, v in value.items()}
            return value

        instant_summary = serialize_field(instant_summary)
        important_facts = serialize_field(important_facts)
        validation_warnings = serialize_field(validation_warnings)

        record = DocumentHistory(
            id=history_id,
            user_id=user_id,
            document_id=document_id,
            filename=filename,
            processing_status=processing_status,
            original_language=original_language,
            selected_language=selected_language,
            readability_original_grade=readability_original_grade,
            readability_simplified_grade=readability_simplified_grade,
            readability_target_grade=readability_target_grade,
            readability_target_achieved=readability_target_achieved,
            simplified_text=simplified_text,
            original_text=original_text,
            instant_summary=instant_summary,
            important_facts=important_facts,
            validation_status=validation_status,
            validation_warnings=validation_warnings,
            processing_time_ms=processing_time_ms,
            text_length=text_length,
            word_count=word_count,
            source_type=source_type,
            audio_url=audio_url,
            audio_language=audio_language,
            audio_duration_seconds=audio_duration_seconds,
            created_at=now,
            updated_at=now,
        )

        db.add(record)
        db.commit()
        db.refresh(record)

        logger.info(f"History record created: id={history_id}, user_id={user_id}, document_id={document_id}")
        return record

    except Exception as e:
        db.rollback()
        logger.error(f"Failed to create history record for user_id={user_id}, document_id={document_id}: {str(e)}")
        raise DatabaseError(f"Failed to create history record: {str(e)}")


def get_history_by_id(
    db: Session,
    history_id: str,
    user_id: Optional[str] = None
) -> Optional[DocumentHistory]:
    """
    Retrieve a single history record by its UUID, optionally scoped to a user.

    Args:
        db: SQLAlchemy session
        history_id: History record UUID
        user_id: Optional user ID to scope the query

    Returns:
        DocumentHistory record or None if not found

    Raises:
        DatabaseError: If database operation fails
    """
    try:
        query = db.query(DocumentHistory).filter(DocumentHistory.id == history_id)
        if user_id:
            query = query.filter(DocumentHistory.user_id == user_id)
        record = query.first()
        return record
    except Exception as e:
        logger.error(f"Failed to retrieve history record id={history_id}: {str(e)}")
        raise DatabaseError(f"Failed to retrieve history record: {str(e)}")


def get_history_by_document_id(
    db: Session,
    document_id: str,
    user_id: Optional[str] = None
) -> List[DocumentHistory]:
    """
    Retrieve history records for a specific document_id, optionally scoped to a user.

    Since a document can be processed multiple times, this returns
    all matching records ordered by created_at DESC.

    Args:
        db: SQLAlchemy session
        document_id: Application document ID
        user_id: Optional user ID to scope the query

    Returns:
        List of matching DocumentHistory records (newest first)

    Raises:
        DatabaseError: If database operation fails
    """
    try:
        query = db.query(DocumentHistory).filter(DocumentHistory.document_id == document_id)
        if user_id:
            query = query.filter(DocumentHistory.user_id == user_id)
        records = query.order_by(DocumentHistory.created_at.desc()).all()
        return records
    except Exception as e:
        logger.error(f"Failed to retrieve history for document_id={document_id}: {str(e)}")
        raise DatabaseError(f"Failed to retrieve history: {str(e)}")


def list_history(
    db: Session,
    user_id: str,
    page: int = 1,
    limit: int = 10,
    search: Optional[str] = None,
    sort: str = "newest",
    filter_category: Optional[str] = None,
) -> Dict[str, Any]:
    """
    List history records for a user with pagination, search, sort, and filter.

    Args:
        db: SQLAlchemy session
        user_id: Owner user ID (required)
        page: Page number (1-based), >= 1
        limit: Items per page, clamped to 1-50
        search: Search query for document title/filename
        sort: Sort order: newest, oldest, alpha, grade
        filter_category: Filter by category/status

    Returns:
        Dictionary with items list and pagination metadata

    Raises:
        DatabaseError: If database operation fails
    """
    try:
        # Clamp pagination values
        page = max(1, page)
        limit = max(1, min(50, limit))
        offset = (page - 1) * limit

        # Base query scoped to user
        query = db.query(DocumentHistory).filter(DocumentHistory.user_id == user_id)

        # Apply search filter
        if search:
            search_term = f"%{search.lower()}%"
            query = query.filter(
                or_(
                    DocumentHistory.filename.ilike(search_term),
                    DocumentHistory.document_id.ilike(search_term),
                )
            )

        # Apply category filter
        if filter_category and filter_category != "all":
            if filter_category == "recent":
                # Last 7 days
                from datetime import timedelta
                cutoff = datetime.now(timezone.utc) - timedelta(days=7)
                query = query.filter(DocumentHistory.created_at >= cutoff)
            elif filter_category in ["gazette", "pension", "legal", "scheme", "tax"]:
                # Filter by filename/category keywords
                query = query.filter(DocumentHistory.filename.ilike(f"%{filter_category}%"))

        # Apply sorting
        if sort == "oldest":
            query = query.order_by(DocumentHistory.created_at.asc())
        elif sort == "alpha":
            query = query.order_by(DocumentHistory.filename.asc().nullslast())
        elif sort == "grade":
            query = query.order_by(DocumentHistory.readability_simplified_grade.asc().nullslast())
        else:  # newest (default)
            query = query.order_by(DocumentHistory.created_at.desc())

        # Get total count (without ORDER BY)
        count_query = db.query(func.count(DocumentHistory.id)).filter(DocumentHistory.user_id == user_id)
        
        # Apply same filters to count query
        if search:
            search_term = f"%{search.lower()}%"
            count_query = count_query.filter(
                or_(
                    DocumentHistory.filename.ilike(search_term),
                    DocumentHistory.document_id.ilike(search_term),
                )
            )
        
        if filter_category and filter_category != "all":
            if filter_category == "recent":
                from datetime import timedelta
                cutoff = datetime.now(timezone.utc) - timedelta(days=7)
                count_query = count_query.filter(DocumentHistory.created_at >= cutoff)
            elif filter_category in ["gazette", "pension", "legal", "scheme", "tax"]:
                count_query = count_query.filter(DocumentHistory.filename.ilike(f"%{filter_category}%"))

        total = count_query.scalar()

        # Get paginated records
        records = query.offset(offset).limit(limit).all()

        total_pages = (total + limit - 1) // limit if limit > 0 else 0

        return {
            "items": records,
            "page": page,
            "limit": limit,
            "total": total,
            "total_pages": total_pages,
        }
    except Exception as e:
        logger.error(f"Failed to list history records for user_id={user_id}: {str(e)}")
        raise DatabaseError(f"Failed to list history: {str(e)}")


def update_processing_status(
    db: Session,
    document_id: str,
    status: str,
    user_id: Optional[str] = None,
    update_all: bool = False,
    history_id: Optional[str] = None
) -> Optional[DocumentHistory]:
    """
    Update processing status of a history record.

    Args:
        db: SQLAlchemy session
        document_id: Application document ID
        status: New processing status
        user_id: Optional user ID to scope the query
        update_all: If True, update all records with this document_id;
                    if False, update only the most recent (or specified by history_id)
        history_id: Specific history record ID to update (used when update_all=False)

    Returns:
        Updated record or None if not found

    Raises:
        DatabaseError: If database operation fails
    """
    try:
        query = db.query(DocumentHistory)
        if user_id:
            query = query.filter(DocumentHistory.user_id == user_id)

        if history_id:
            record = query.filter(DocumentHistory.id == history_id).first()
        elif update_all:
            records = query.filter(DocumentHistory.document_id == document_id).all()
            for record in records:
                record.processing_status = status
                record.updated_at = datetime.now(timezone.utc)
            db.commit()
            return records[0] if records else None
        else:
            record = (
                query.filter(DocumentHistory.document_id == document_id)
                .order_by(DocumentHistory.created_at.desc())
                .first()
            )

        if record is None:
            return None

        record.processing_status = status
        record.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(record)

        logger.info(f"Updated history record {record.id} status to: {status}")
        return record

    except Exception as e:
        db.rollback()
        logger.error(f"Failed to update processing status for document_id={document_id}: {str(e)}")
        raise DatabaseError(f"Failed to update processing status: {str(e)}")


def delete_history_by_id(
    db: Session,
    history_id: str,
    user_id: str
) -> bool:
    """
    Delete a specific history record for a user.

    Args:
        db: SQLAlchemy session
        history_id: History record UUID
        user_id: Owner user ID (required for security)

    Returns:
        True if deleted, False if not found

    Raises:
        DatabaseError: If database operation fails
    """
    try:
        deleted_count = (
            db.query(DocumentHistory)
            .filter(DocumentHistory.id == history_id, DocumentHistory.user_id == user_id)
            .delete(synchronize_session=False)
        )
        db.commit()
        logger.info(f"Deleted history record id={history_id} for user_id={user_id}: {deleted_count > 0}")
        return deleted_count > 0
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to delete history record id={history_id} for user_id={user_id}: {str(e)}")
        raise DatabaseError(f"Failed to delete history: {str(e)}")


def serialize_history_record(record: DocumentHistory) -> Dict[str, Any]:
    """
    Convert a DocumentHistory model instance to a serializable dictionary.

    Args:
        record: DocumentHistory model instance

    Returns:
        Serializable dictionary with nested readability and validation info
    """
    def convert_datetime(dt):
        if dt is None:
            return None
        if isinstance(dt, str):
            return dt
        return dt.isoformat()

    def serialize_field(value):
        """Convert Pydantic model instances to dicts for JSON serialization."""
        if value is None:
            return None
        if hasattr(value, 'model_dump'):
            return value.model_dump()
        if hasattr(value, 'dict'):  # Pydantic v1 fallback
            return value.dict()
        if isinstance(value, list):
            return [serialize_field(item) for item in value]
        if isinstance(value, dict):
            return {k: serialize_field(v) for k, v in value.items()}
        return value

    return {
        "id": record.id,
        "user_id": record.user_id,
        "document_id": record.document_id,
        "filename": record.filename,
        "processing_status": record.processing_status,
        "original_language": record.original_language,
        "selected_language": record.selected_language,
        "readability": {
            "original_grade": record.readability_original_grade,
            "simplified_grade": record.readability_simplified_grade,
            "target_grade": record.readability_target_grade,
            "target_achieved": record.readability_target_achieved,
        },
        "simplified_text": record.simplified_text,
        "original_text": record.original_text,
        "instant_summary": serialize_field(record.instant_summary),
        "important_facts": serialize_field(record.important_facts),
        "validation": {
            "status": record.validation_status,
            "warnings": serialize_field(record.validation_warnings),
        },
        "processing_time_ms": record.processing_time_ms,
        "text_length": record.text_length,
        "word_count": record.word_count,
        "source_type": record.source_type,
        "audio": {
            "url": record.audio_url,
            "language": record.audio_language,
            "duration_seconds": record.audio_duration_seconds,
        } if record.audio_url else None,
        "created_at": convert_datetime(record.created_at),
        "updated_at": convert_datetime(record.updated_at),
    }