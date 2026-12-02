"""
SQLAlchemy database models for users and document processing history.
"""

from sqlalchemy import Column, String, Text, Boolean, Float, DateTime, JSON, Index, ForeignKey, Integer
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.db.database import Base


class User(Base):
    """
    User account model for authentication and profile management.
    """
    __tablename__ = "users"

    # Primary key
    id = Column(String(36), primary_key=True, comment="UUID primary key")

    # Personal information
    full_name = Column(String(255), nullable=False, comment="User's full legal name")
    email = Column(String(255), nullable=False, unique=True, index=True, comment="User's email address (unique)")
    password_hash = Column(String(255), nullable=False, comment="Argon2/bcrypt password hash")

    # Profile information
    preferred_language = Column(String(10), nullable=True, default="en", comment="Preferred UI language")
    profile_picture_url = Column(String(500), nullable=True, comment="URL to profile picture")

    # Account status
    is_active = Column(Boolean, default=True, nullable=False, comment="Whether account is active")
    is_verified = Column(Boolean, default=False, nullable=False, comment="Whether email is verified")
    email_verified_at = Column(DateTime(timezone=True), nullable=True, comment="Email verification timestamp")

    # Security
    failed_login_attempts = Column(Integer, default=0, nullable=False, comment="Consecutive failed login attempts")
    locked_until = Column(DateTime(timezone=True), nullable=True, comment="Account lock expiry timestamp")
    last_login_at = Column(DateTime(timezone=True), nullable=True, comment="Last successful login timestamp")
    refresh_token_hash = Column(String(255), nullable=True, comment="Hash of current refresh token for rotation")

    # Timestamps
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), comment="Account creation timestamp")
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), comment="Last profile update timestamp")

    # Relationships
    document_history = relationship("DocumentHistory", back_populates="user", cascade="all, delete-orphan")

    # Indexes
    __table_args__ = (
        Index("idx_users_email", "email"),
        Index("idx_users_created_at", "created_at"),
    )


class DocumentHistory(Base):
    """
    Document processing history record.

    Stores metadata from the document simplification pipeline
    (Milestones 5-10) for retrieval via the History API.

    A document_id is NOT unique — the same document can be
    processed multiple times with different settings, each
    generating a separate history record.

    Each record is now associated with a user.
    """
    __tablename__ = "document_history"

    # Primary key
    id = Column(String(36), primary_key=True, comment="UUID primary key")

    # User association
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True, comment="Owner user ID (nullable for legacy/anonymous records)")

    # Document identifiers
    document_id = Column(String(64), nullable=False, index=True, comment="Application document ID (doc_xxx format)")
    filename = Column(String(255), nullable=True, comment="Original uploaded filename if applicable")

    # Processing status
    processing_status = Column(String(50), nullable=False, default="completed", comment="Processing status: completed, failed, partial")

    # Language settings
    original_language = Column(String(10), nullable=True, default="en", comment="Detected original language")
    selected_language = Column(String(10), nullable=True, comment="Language used for output (translation/simplification)")

    # Readability information (from M8)
    readability_original_grade = Column(Float, nullable=True, comment="Flesch-Kincaid grade level of original text")
    readability_simplified_grade = Column(Float, nullable=True, comment="Flesch-Kincaid grade level of simplified text")
    readability_target_grade = Column(Float, nullable=True, comment="Target grade level requested")
    readability_target_achieved = Column(Boolean, default=False, comment="Whether simplified text meets target grade level")

    # Simplified output (from M5)
    simplified_text = Column(Text, nullable=True, comment="Simplified text output")

    # Original extracted text (for history detail)
    original_text = Column(Text, nullable=True, comment="Original extracted text")

    # Instant Summary (from M6)
    instant_summary = Column(JSON, nullable=True, comment="Structured instant summary items")

    # Important extracted facts (from M7)
    important_facts = Column(JSON, nullable=True, comment="Key extracted facts")

    # Validation result (from M7)
    validation_status = Column(String(50), nullable=True, comment="PASS, FAIL, WARNING, or INCONCLUSIVE")
    validation_warnings = Column(JSON, nullable=True, comment="Structured validation warnings/contradictions")

    # Processing metadata
    processing_time_ms = Column(Float, nullable=True, comment="Total processing time in milliseconds")
    text_length = Column(Float, nullable=True, comment="Character length of original text")
    word_count = Column(Float, nullable=True, comment="Word count of original text")

    # Source information
    source_type = Column(String(20), nullable=True, comment="Source type: pdf, image, text, url")

    # Audio information (from M10)
    audio_url = Column(String(500), nullable=True, comment="Generated audio file URL")
    audio_language = Column(String(10), nullable=True, comment="Audio language")
    audio_duration_seconds = Column(Float, nullable=True, comment="Audio duration in seconds")

    # Timestamps
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), comment="Record creation timestamp")
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), comment="Last update timestamp")

    # Relationships
    user = relationship("User", back_populates="document_history")

    # Indexes for efficient querying
    __table_args__ = (
        Index("idx_document_history_user_id", "user_id"),
        Index("idx_document_history_document_id", "document_id"),
        Index("idx_document_history_created_at", "created_at"),
        Index("idx_document_history_processing_status", "processing_status"),
        Index("idx_document_history_original_language", "original_language"),
        Index("idx_document_history_user_created", "user_id", "created_at"),
    )