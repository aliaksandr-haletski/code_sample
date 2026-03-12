import sqlalchemy as sa
from sqlalchemy.orm import relationship
from datetime import datetime

from server.core.postgres.models.base_model import BaseTimeStampedUUIDModel
from server.book.enums.book_enums import HomeworkStatusEnum


class Homework(BaseTimeStampedUUIDModel):
    __tablename__ = "homework"
    
    id = sa.Column(sa.Integer, primary_key=True)
    
    # Basic homework information
    title = sa.Column(sa.String(length=200), nullable=False)
    description = sa.Column(sa.Text, nullable=True)
    
    # Due date for the homework
    due_date = sa.Column(sa.DateTime, nullable=True)
    
    # Relationships
    book_id = sa.Column(sa.ForeignKey("book.id", ondelete="CASCADE"), nullable=True)
    book = relationship("Book", back_populates="homeworks")
    
    # Student assigned to this homework
    student_id = sa.Column(sa.ForeignKey("user.id", ondelete="SET NULL"), nullable=True)
    student = relationship("User", back_populates="assigned_homeworks", foreign_keys=[student_id])
    
    # Mentor who assigned this homework
    mentor_id = sa.Column(sa.ForeignKey("user.id", ondelete="SET NULL"), nullable=True)
    mentor = relationship("User", back_populates="assigned_homeworks_as_mentor", foreign_keys=[mentor_id])
    
    # Homework status
    status = sa.Column(
        sa.Enum(HomeworkStatusEnum),
        nullable=False,
        default=HomeworkStatusEnum.assigned,
        server_default=HomeworkStatusEnum.assigned.value
    )
    
    # Completion date - set when status changes to completed
    completed_at = sa.Column(sa.DateTime, nullable=True)
    
    # Archive status
    is_archived = sa.Column(sa.Boolean, nullable=False, default=False, server_default=sa.false())
    
    # Files attached to this homework
    files = relationship("HomeworkFile", back_populates="homework", cascade="all, delete-orphan")
    
    # Messages in this homework
    messages = relationship("Message", back_populates="homework", cascade="all, delete-orphan")
    
    @property
    def unread_messages(self) -> int:
        """Calculate number of unread messages for the current user"""
        if not hasattr(self, '_unread_messages_count'):
            return 0
        return self._unread_messages_count
    
    def __str__(self):
        return f"[{self.id}] {self.title} (Student: {self.student_id}, Mentor: {self.mentor_id})"


class HomeworkFile(BaseTimeStampedUUIDModel):
    __tablename__ = "homework_file"
    
    id = sa.Column(sa.Integer, primary_key=True)
    
    # File information
    filename = sa.Column(sa.String(length=255), nullable=False)
    original_filename = sa.Column(sa.String(length=255), nullable=False)  # Original filename from user
    file_size = sa.Column(sa.Integer, nullable=True)  # Size in bytes
    mime_type = sa.Column(sa.String(length=100), nullable=True)
    
    # S3 storage information
    s3_bucket = sa.Column(sa.String(length=100), nullable=False)
    s3_key = sa.Column(sa.String(length=500), nullable=False)  # S3 object key
    s3_url = sa.Column(sa.String(length=1000), nullable=True)  # Pre-signed URL or public URL
    
    @property
    def full_path(self) -> str:
        """Get full path to file in S3"""
        return f"{self.s3_bucket}/{self.s3_key}"
    
    # Relationship to homework
    homework_id = sa.Column(sa.ForeignKey("homework.id", ondelete="CASCADE"), nullable=False)
    homework = relationship("Homework", back_populates="files")
    
    # User who uploaded the file
    uploaded_by_id = sa.Column(sa.ForeignKey("user.id", ondelete="SET NULL"), nullable=True)
    uploaded_by = relationship("User", back_populates="uploaded_homework_files")
    
    def __str__(self):
        return f"[{self.id}] {self.original_filename} (Homework: {self.homework_id}, S3: {self.s3_bucket}/{self.s3_key})"
