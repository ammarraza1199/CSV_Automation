"""
Source document models: SourceDocument, SourceDocumentVersion, SourceAnchor.
"""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, Boolean, ForeignKey, Index, Integer, String, Text, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.mixins import TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.project import Project
    from app.models.user import User

DOCUMENT_STATUSES = [
    "uploaded",
    "queued",
    "parsing",
    "parsed",
    "parse_failed",
    "duplicate",
]

DOCUMENT_TYPES = [
    "urs",
    "frs",
    "design_spec",
    "risk_assessment",
    "sop",
    "protocol",
    "evidence",
    "report",
    "other",
]


class SourceDocument(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "source_documents"
    __table_args__ = (
        Index("ix_doc_project_status", "project_id", "status"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    uploaded_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )

    original_filename: Mapped[str] = mapped_column(String(512), nullable=False)
    file_extension: Mapped[str] = mapped_column(String(16), nullable=False)
    content_type: Mapped[str] = mapped_column(String(128), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)

    # Storage location
    storage_key: Mapped[str] = mapped_column(String(1024), nullable=False)
    storage_backend: Mapped[str] = mapped_column(String(32), nullable=False, default="local")

    # Classification
    document_type: Mapped[str] = mapped_column(String(64), nullable=False, default="other")
    document_title: Mapped[str | None] = mapped_column(String(512), nullable=True)
    document_version_label: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # Parsing state
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="uploaded")
    parse_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    page_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    extracted_text_length: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Duplicate detection
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    duplicate_of_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("source_documents.id"), nullable=True
    )

    # Relationships
    project: Mapped["Project"] = relationship(back_populates="documents")
    uploaded_by: Mapped["User"] = relationship(foreign_keys=[uploaded_by_id])
    versions: Mapped[list["SourceDocumentVersion"]] = relationship(
        back_populates="document", cascade="all, delete-orphan"
    )
    anchors: Mapped[list["SourceAnchor"]] = relationship(
        back_populates="document", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<SourceDocument {self.original_filename}>"


class SourceDocumentVersion(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "source_document_versions"

    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("source_documents.id", ondelete="CASCADE"), nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    storage_key: Mapped[str] = mapped_column(String(1024), nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    change_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    uploaded_by_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )

    document: Mapped["SourceDocument"] = relationship(back_populates="versions")
    uploaded_by: Mapped["User"] = relationship(foreign_keys=[uploaded_by_id])

    def __repr__(self) -> str:
        return f"<DocVersion doc={self.document_id} v{self.version_number}>"


class SourceAnchor(Base, UUIDMixin, TimestampMixin):
    """
    A specific location within a parsed document — page, section, paragraph,
    table, row, cell. Used to link requirements, risks, and test cases back
    to the source document.
    """
    __tablename__ = "source_anchors"
    __table_args__ = (
        Index("ix_anchor_document", "document_id"),
    )

    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("source_documents.id", ondelete="CASCADE"), nullable=False
    )

    # Location within the document
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    section_label: Mapped[str | None] = mapped_column(String(256), nullable=True)
    paragraph_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    table_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    row_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cell_index: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # The actual text at this anchor
    excerpt: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Optional bounding box for PDF (x0, y0, x1, y1)
    bbox: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    document: Mapped["SourceDocument"] = relationship(back_populates="anchors")

    def __repr__(self) -> str:
        return f"<SourceAnchor doc={self.document_id} p{self.page_number}>"
