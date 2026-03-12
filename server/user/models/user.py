import logging
from datetime import datetime
import uuid
from typing import Optional

import sqlalchemy as sa
from sqlalchemy import UUID, false, func
from sqlalchemy.orm import column_property, relationship

from server.core.postgres.models.base_model import BaseTimeStampedModel, BaseTimeStampedUUIDModel
from server.user.enums.user_enums import UserTypeEnum
from server.book.models.book import Question, Message, MessageFile, ChapterProgress, Book, Chapter, Verse
from server.user.enums.user_enums import MentorRequestStatusEnum, MentoringRequestStatusEnum, QuestionTypeEnum, BugReportStatusEnum, BugReportSeverityEnum
from sqlalchemy.orm import (Mapped, mapped_column,)

logger = logging.getLogger(__name__)


class Test(BaseTimeStampedModel):
    __tablename__ = "test"
    id = sa.Column(sa.Integer, primary_key=True)
    uid = sa.Column(UUID(as_uuid=True), default=uuid.uuid4, nullable=True)


class ReaderSettings(BaseTimeStampedModel):
    __tablename__ = "reader_settings"
    id = sa.Column(sa.Integer, primary_key=True)
    
    # Foreign key to user
    user_id = sa.Column(sa.Integer, sa.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, unique=True)
    
    # Reader display settings
    font_size = sa.Column(sa.Integer, nullable=False, default=16)  # Font size in pixels
    font_weight = sa.Column(sa.String(length=20), nullable=False, default="normal")  # normal, bold, 100-900
    
    # Relationship to user
    user = relationship("User", back_populates="reader_settings")
    
    def __str__(self):
        return f"ReaderSettings(user_id={self.user_id}, font_size={self.font_size}, font_weight={self.font_weight})"


class User(BaseTimeStampedModel):
    __tablename__ = "user"
    id = sa.Column(sa.Integer, primary_key=True)
    uid = sa.Column(UUID(as_uuid=True), default=uuid.uuid4, nullable=True)
    first_name = sa.Column(sa.String(length=100), nullable=False)  # TODO req
    last_name = sa.Column(sa.String(length=100), nullable=False)  # TODO req
    password = sa.Column(sa.String(length=100), nullable=True)  # TODO req
    email = sa.Column(sa.String(length=254), unique=True, nullable=True)  # TODO req
    phone = sa.Column(sa.String(length=17), unique=True, nullable=True)

    active = sa.Column(
        sa.Boolean(), nullable=False, default=False, server_default=false()
    )

    type_ = sa.Column(
        sa.Enum(UserTypeEnum),
        nullable=False,
        default=UserTypeEnum.user.value,
        server_default=UserTypeEnum.user.value,
    )

    otp_code = sa.Column(sa.String)
    otp_code_created = sa.Column(sa.DateTime())

    recovery_code = sa.Column(sa.String)
    recovery_code_created = sa.Column(sa.DateTime())

    change_data_opt_code = sa.Column(sa.String)
    change_data_opt_code_created = sa.Column(sa.DateTime())

    # Email change fields
    email_change_otp = sa.Column(sa.String)
    email_change_otp_created = sa.Column(sa.DateTime())
    new_email = sa.Column(sa.String(length=254))

    is_email_verified = sa.Column(sa.Boolean, nullable=False, default=False, server_default=false())

    # Mentor program participation
    is_open_to_mentorship = sa.Column(sa.Boolean, nullable=False, default=False, server_default=false())
    is_open_to_be_mentor = sa.Column(sa.Boolean, nullable=False, default=False, server_default=false())

    # TODO uncomment this if use stripe/other_payments
    # stripe_id = sa.Column(sa.String(), unique=True)

    # firebase_notifications = relationship(
    #     "PushNotificationFirebaseSQL", back_populates="user", cascade="all, delete-orphan"
    # )
    
    # Reader settings
    reader_settings = relationship("ReaderSettings", back_populates="user", uselist=False, cascade="all, delete-orphan")

    full_name = column_property(func.concat(first_name, " ", last_name))
    full_name_reversed = column_property(func.concat(last_name, " ", first_name))
    
    # Computed property to show mentor request message
    @property
    def show_mentor_request_message(self) -> bool:
        """
        Check if user should see mentor request message.
        Returns True if user wants mentorship but has no active mentor and no pending request.
        """
        # Check if user wants to be a student
        if not self.is_open_to_mentorship:
            return False
        
        # Check if user has active mentor relationship
        # Only check if relationships are eagerly loaded
        if hasattr(self, '_mentor_relationships_loaded') and hasattr(self, 'mentor_relationships'):
            try:
                if any(rel.is_active for rel in self.mentor_relationships):
                    return False
            except Exception:
                # If there's any error accessing relationships, assume no active relationships
                pass
        
        # Check if user has pending mentor request
        # Only check if requests are eagerly loaded
        if hasattr(self, '_mentor_requests_loaded') and hasattr(self, 'mentor_requests'):
            try:
                if any(req.status == MentorRequestStatusEnum.pending for req in self.mentor_requests):
                    return False
            except Exception:
                # If there's any error accessing requests, assume no pending requests
                pass
        
        # If we can't determine (relationships not loaded), return True
        # This is the default case when user wants mentorship but we can't check relationships
        return True

    # If you don't need notifications you can delete this
    firebase_notification_token = sa.Column(sa.String)
    apns_notification_token = sa.Column(sa.String)



    # Relationships
    book_marks = relationship("BookMark", back_populates="user", cascade="all, delete-orphan")
    
    # Questions asked by this user (as student)
    questions_asked = relationship("Question", back_populates="student", cascade="all, delete-orphan", foreign_keys="Question.student_id")
    
    # Questions assigned to this user (as mentor)
    questions_to_answer = relationship("Question", back_populates="mentor", cascade="all, delete-orphan", foreign_keys="Question.mentor_id")
    
    # Messages sent by this user
    messages_sent = relationship("Message", back_populates="from_user", cascade="all, delete-orphan", foreign_keys="Message.from_user_id")
    
    # Messages received by this user
    messages_received = relationship("Message", back_populates="to_user", cascade="all, delete-orphan", foreign_keys="Message.to_user_id")
    
    # Mentor requests created by this user (as student)
    mentor_requests = relationship("MentorRequest", back_populates="student", cascade="all, delete-orphan", foreign_keys="MentorRequest.student_id")
    
    # Mentor requests accepted by this user (as mentor)
    accepted_mentor_requests = relationship("MentorRequest", back_populates="mentor", cascade="all, delete-orphan", foreign_keys="MentorRequest.mentor_id")
    
    # Mentoring requests created by this user
    mentoring_requests = relationship("MentoringRequest", back_populates="user", cascade="all, delete-orphan", foreign_keys="MentoringRequest.user_id")
    
    # Student-mentor relationships where this user is a student
    mentor_relationships = relationship("StudentMentor", back_populates="student", cascade="all, delete-orphan", foreign_keys="StudentMentor.student_id")
    
    # Student-mentor relationships where this user is a mentor
    student_relationships = relationship("StudentMentor", back_populates="mentor", cascade="all, delete-orphan", foreign_keys="StudentMentor.mentor_id")
    
    # Homeworks assigned to this user (as student)
    assigned_homeworks = relationship("Homework", back_populates="student", cascade="all, delete-orphan", foreign_keys="Homework.student_id")
    
    # Homeworks assigned by this user (as mentor)
    assigned_homeworks_as_mentor = relationship("Homework", back_populates="mentor", cascade="all, delete-orphan", foreign_keys="Homework.mentor_id")
    
    # Homework files uploaded by this user
    uploaded_homework_files = relationship("HomeworkFile", back_populates="uploaded_by", cascade="all, delete-orphan", foreign_keys="HomeworkFile.uploaded_by_id")
    
    # Message files uploaded by this user
    uploaded_message_files = relationship("MessageFile", back_populates="uploaded_by", cascade="all, delete-orphan", foreign_keys="MessageFile.uploaded_by_id")
    
    # User activity history
    activity_history = relationship("UserActivity", back_populates="user", cascade="all, delete-orphan", foreign_keys="UserActivity.user_id")
    
    # User sessions
    sessions = relationship("UserSession", back_populates="user", cascade="all, delete-orphan")
    
    # Reading progress for this user
    reading_progress = relationship("ReadingProgress", back_populates="user", cascade="all, delete-orphan")
    
    # Chapter progress for this user
    chapter_progress = relationship("ChapterProgress", back_populates="user", cascade="all, delete-orphan")
    
    # Daily survey responses
    daily_responses = relationship("DailySurvey", back_populates="user", cascade="all, delete-orphan")
    
    # Weekly survey responses
    weekly_responses = relationship("WeeklySurvey", back_populates="user", cascade="all, delete-orphan")
    
    # Survey responses
    survey_responses = relationship("SurveyResponse", back_populates="student", cascade="all, delete-orphan")
    
    # Notifications
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")
    
    # Bug reports created by this user
    bug_reports = relationship("BugReport", back_populates="user", cascade="all, delete-orphan", foreign_keys="BugReport.user_id")

    @property
    def is_student(self) -> bool:
        """Check if user is a student (has active mentor relationships)"""
        # Avoid SQL queries during serialization by checking if relationships are loaded
        if not hasattr(self, '_mentor_relationships_loaded'):
            raise ValueError("Mentor relationships not loaded")

        return any(rel.is_active for rel in self.mentor_relationships)
    
    @property
    def is_mentor(self) -> bool:
        """Check if user is a mentor (has active student relationships)"""
        # Avoid SQL queries during serialization by checking if relationships are loaded
        if not hasattr(self, '_student_relationships_loaded'):
            raise ValueError("Student relationships not loaded")

        return any(rel.is_active for rel in self.student_relationships)

    @property
    def is_admin(self) -> bool:
        """Check if user is an admin"""
        return self.type_.value == UserTypeEnum.admin.value

    @property
    def active_mentors(self) -> list:
        """Get list of active mentors for this user"""
        # Avoid SQL queries during serialization by checking if relationships are loaded
        if not hasattr(self, '_mentor_relationships_loaded'):
            return []
        return [rel.mentor for rel in self.mentor_relationships if rel.is_active]
    
    @property
    def active_students(self) -> list:
        """Get list of active students for this user"""
        # Avoid SQL queries during serialization by checking if relationships are loaded
        if not hasattr(self, '_student_relationships_loaded'):
            return []
        return [rel.student for rel in self.student_relationships if rel.is_active]

    def __str__(self):
        return f"[{self.id}] {self.first_name} {self.last_name} ({self.email})"


class MentorRequest(BaseTimeStampedUUIDModel):
    __tablename__ = "mentor_request"
    
    id = sa.Column(sa.Integer, primary_key=True)
    # Student who created the request
    student_id = sa.Column(sa.ForeignKey("user.id", ondelete="CASCADE"), nullable=False)
    student = relationship("User", back_populates="mentor_requests", foreign_keys=[student_id])
    
    # Mentor who accepted the request (can be null if pending)
    mentor_id = sa.Column(sa.ForeignKey("user.id", ondelete="SET NULL"), nullable=True)
    mentor = relationship("User", back_populates="accepted_mentor_requests", foreign_keys=[mentor_id])
    
    # Request details
    title = sa.Column(sa.String(length=200), nullable=True)
    description = sa.Column(sa.Text, nullable=True)
    
    # Request status
    status: Mapped[MentorRequestStatusEnum] = mapped_column(default=MentorRequestStatusEnum.pending)
    def __str__(self):
        return f"[{self.id}] {self.title} (Student: {self.student_id}, Status: {self.status})"


class MentoringRequest(BaseTimeStampedUUIDModel):
    __tablename__ = "mentoring_request"
    
    id = sa.Column(sa.Integer, primary_key=True)
    # User who applied to become a mentor
    user_id = sa.Column(sa.ForeignKey("user.id", ondelete="CASCADE"), nullable=False)
    user = relationship("User", back_populates="mentoring_requests", foreign_keys=[user_id])
    
    # Request details
    title = sa.Column(sa.String(length=200), nullable=True)
    description = sa.Column(sa.Text, nullable=True)
    church_link = sa.Column(sa.String(length=500), nullable=True)
    biography = sa.Column(sa.Text, nullable=True)
    
    # Request status
    status: Mapped[MentoringRequestStatusEnum] = mapped_column(default=MentoringRequestStatusEnum.pending)
    
    # Admin notes (for approval/rejection reasons)
    admin_notes = sa.Column(sa.Text, nullable=True)
    
    def __str__(self):
        return f"[{self.id}] {self.title} (User: {self.user_id}, Status: {self.status})"


class StudentMentor(BaseTimeStampedModel):
    __tablename__ = "student_mentor"
    
    id = sa.Column(sa.Integer, primary_key=True)
    # Student in the relationship
    student_id = sa.Column(sa.ForeignKey("user.id", ondelete="CASCADE"), nullable=False)
    student = relationship("User", back_populates="mentor_relationships", foreign_keys=[student_id])
    
    # Mentor in the relationship
    mentor_id = sa.Column(sa.ForeignKey("user.id", ondelete="CASCADE"), nullable=False)
    mentor = relationship("User", back_populates="student_relationships", foreign_keys=[mentor_id])
    
    # Relationship status
    is_active = sa.Column(sa.Boolean, nullable=False, default=True, server_default=sa.true())
    
    # Additional notes
    notes = sa.Column(sa.Text, nullable=True)
    
    def __str__(self):
        status = "Active" if self.is_active else "Inactive"
        return f"[{self.id}] Student {self.student_id} - Mentor {self.mentor_id} ({status})"


class UserActivity(BaseTimeStampedModel):
    __tablename__ = "user_activity"
    
    id = sa.Column(sa.Integer, primary_key=True)
    # User for whom this activity record is created
    user_id = sa.Column(sa.ForeignKey("user.id", ondelete="CASCADE"), nullable=False)
    user = relationship("User", back_populates="activity_history", foreign_keys=[user_id])
    
    # Activity status for this day
    is_active = sa.Column(sa.Boolean, nullable=False, default=True, server_default=sa.true())
    
    # Date for this activity record (YYYY-MM-DD)
    date = sa.Column(sa.Date, nullable=False)
    
    # Last activity timestamp for this day
    last_activity_at = sa.Column(sa.DateTime, nullable=True)
    
    # Unique constraint to ensure one record per user per day
    __table_args__ = (
        sa.UniqueConstraint('user_id', 'date', name='uq_user_activity_user_date'),
    )
    
    def __str__(self):
        status = "Active" if self.is_active else "Inactive"
        return f"[{self.id}] User {self.user_id} - {self.date} ({status})"


class UserSession(BaseTimeStampedModel):
    """Model for storing user session timing information"""
    __tablename__ = "user_session"

    id = sa.Column(sa.Integer, primary_key=True)
    user_id = sa.Column(sa.ForeignKey("user.id", ondelete="CASCADE"), nullable=False)
    user = relationship("User", back_populates="sessions")

    # Session timing fields
    session_start = sa.Column(sa.DateTime, nullable=False)  # When the session started
    last_activity = sa.Column(sa.DateTime, nullable=False)  # Last activity/update time
    session_end = sa.Column(sa.DateTime, nullable=True)  # When the session ended (null = active session)
    
    def __str__(self):
        status = "Active" if self.session_end is None else "Ended"
        return f"UserSession(user_id={self.user_id}, start={self.session_start}, last_activity={self.last_activity}, status={status})"

    @property
    def is_active(self) -> bool:
        return self.session_end is None

    @property
    def session_duration_seconds(self) -> Optional[int]:
        """Calculate session duration in seconds"""
        if self.session_end is None:
            return None
        duration = self.session_end - self.session_start
        return int(duration.total_seconds())


class SessionDailyStats(BaseTimeStampedModel):
    """Daily statistics for user sessions"""
    __tablename__ = "session_daily_stats"

    id = sa.Column(sa.Integer, primary_key=True)
    
    # Date for which statistics are calculated
    date = sa.Column(sa.Date, nullable=False, unique=True, index=True)
    
    # Session statistics
    total_sessions = sa.Column(sa.Integer, nullable=False, default=0)
    active_sessions = sa.Column(sa.Integer, nullable=False, default=0)  # Sessions that ended on this date
    completed_sessions = sa.Column(sa.Integer, nullable=False, default=0)  # Sessions with session_end
    
    # Duration statistics (in seconds)
    avg_session_duration = sa.Column(sa.Float, nullable=True)  # Average session duration
    median_session_duration = sa.Column(sa.Float, nullable=True)  # Median session duration
    min_session_duration = sa.Column(sa.Integer, nullable=True)  # Minimum session duration
    max_session_duration = sa.Column(sa.Integer, nullable=True)  # Maximum session duration
    
    # User statistics
    unique_users = sa.Column(sa.Integer, nullable=False, default=0)  # Number of unique users with sessions
    
    def __str__(self):
        return f"SessionDailyStats(date={self.date}, sessions={self.total_sessions}, avg_duration={self.avg_session_duration}s)"


class UserRetentionStats(BaseTimeStampedModel):
    """User retention statistics by cohort"""
    __tablename__ = "user_retention_stats"

    id = sa.Column(sa.Integer, primary_key=True)
    
    # Cohort date (first activity date for users)
    cohort_date = sa.Column(sa.Date, nullable=False, unique=True, index=True)
    
    # Retention rates (as percentages)
    day1_retention_rate = sa.Column(sa.Float, nullable=True)  # % who returned on day 1
    day7_retention_rate = sa.Column(sa.Float, nullable=True)  # % who returned on day 7
    day30_retention_rate = sa.Column(sa.Float, nullable=True)  # % who returned on day 30
    
    def __str__(self):
        return f"UserRetentionStats(cohort={self.cohort_date}, size={self.cohort_size}, day1={self.day1_retention_rate}%)"


class DailySurvey(BaseTimeStampedUUIDModel):
    __tablename__ = "daily_surveys"

    id = sa.Column(sa.Integer, primary_key=True)
    user_id = sa.Column(sa.ForeignKey("user.id", ondelete="CASCADE"), nullable=False)
    date = sa.Column(sa.DateTime(timezone=True), nullable=False)
    submitted_at = sa.Column(sa.DateTime(timezone=True), nullable=True)

    # Questions — FAITH method fields
    faithful = sa.Column(sa.Integer, default=0, nullable=True)      # F - Faithful Follower
    available = sa.Column(sa.Integer, default=0, nullable=True)     # A - Available Servant
    intentional = sa.Column(sa.Integer, default=0, nullable=True)   # I - Intentional Learner
    trustworthy = sa.Column(sa.Integer, default=0, nullable=True)   # T - Trustworthy Friend
    helpful = sa.Column(sa.Integer, default=0, nullable=True)       # H - Helpful Guide

    user = relationship("User", back_populates="daily_responses")

    @property
    def is_submitted(self) -> bool:
        return self.submitted_at is not None

    def previous_day_survey(self) -> Optional["DailySurvey"]:
        return DailySurvey.query.filter(
            DailySurvey.user_id == self.user_id,
            DailySurvey.date < self.date
        ).order_by(DailySurvey.date.desc()).first()
    
    @property
    def previous_day_survey_submitted_at(self) -> Optional[datetime]:        
        # Check if we have a loaded previous survey
        if hasattr(self, '_previous_day_survey') and self._previous_day_survey:
            logger.info(f"DailySurvey {self.id}: Using loaded previous survey {self._previous_day_survey.id}, submitted_at: {self._previous_day_survey.submitted_at}")
            return self._previous_day_survey.submitted_at
        
        # Fallback to the original method (for backward compatibility)
        if hasattr(self, 'previous_day_survey') and self.previous_day_survey:
            logger.info(f"DailySurvey {self.id}: Using fallback previous survey, submitted_at: {self.previous_day_survey.submitted_at}")
            return self.previous_day_survey.submitted_at
        
        logger.info(f"DailySurvey {self.id}: No previous survey found")
        return None

    def __str__(self):
        return f"DailySurvey(user_id={self.user_id}, date={self.date}, submitted_at={self.submitted_at})"


class WeeklySurvey(BaseTimeStampedUUIDModel):
    __tablename__ = "weekly_surveys"

    id = sa.Column(sa.Integer, primary_key=True)
    user_id = sa.Column(sa.ForeignKey("user.id", ondelete="CASCADE"), nullable=False)
    week_start_date = sa.Column(sa.DateTime(timezone=True), nullable=True)
    submitted_at = sa.Column(sa.DateTime(timezone=True), nullable=True)


    user = relationship("User", back_populates="weekly_responses")
    questions = relationship("SurveyQuestion", back_populates="weekly_survey", cascade="all, delete-orphan")
    responses = relationship("SurveyResponse", back_populates="weekly_survey", cascade="all, delete-orphan")

    @property
    def week_start(self) -> datetime:
        """Get week start date (Monday)"""
        return self.week_start_date.date()
    
    @property
    def week_end(self) -> datetime:
        """Get week end date (Sunday)"""
        from datetime import timedelta
        return self.week_start_date.date() + timedelta(days=6)
    
    @property
    def is_submitted(self) -> bool:
        return self.submitted_at is not None
    
    def previous_week_survey(self) -> Optional["WeeklySurvey"]:
        return WeeklySurvey.query.filter(
            WeeklySurvey.user_id == self.user_id,
            WeeklySurvey.week_start_date < self.week_start_date
        ).order_by(WeeklySurvey.week_start_date.desc()).first()

    @property
    def previous_week_survey_submitted_at(self) -> Optional[datetime]:
        # Check if we have a loaded previous survey
        if hasattr(self, '_previous_week_survey') and self._previous_week_survey:
            return self._previous_week_survey.submitted_at
        
        # Fallback to the original method (for backward compatibility)
        if self.previous_week_survey:
            return self.previous_week_survey.submitted_at
        
        return None


    def __str__(self):
        return f"WeeklySurvey(user_id={self.user_id}, week_start_date={self.week_start_date}, submitted_at={self.submitted_at})"


class SurveyQuestionTemplate(BaseTimeStampedUUIDModel):
    """Template for survey questions that can be reused across surveys"""
    __tablename__ = "survey_question_templates"
    
    id = sa.Column(sa.Integer, primary_key=True)
    title = sa.Column(sa.String(255), nullable=False)
    description = sa.Column(sa.Text, nullable=True)
    question_type = sa.Column(sa.Enum(QuestionTypeEnum), nullable=False)
    is_required = sa.Column(sa.Boolean, default=True, nullable=False)
    order = sa.Column(sa.Integer, nullable=False, default=0)
    options = sa.Column(sa.JSON, nullable=True)  # For multiple choice, rating scales, etc.
    is_active = sa.Column(sa.Boolean, default=True, nullable=False)
    
    # Relationships
    survey_questions = relationship("SurveyQuestion", back_populates="template")
    
    def __str__(self):
        return f"SurveyQuestionTemplate(id={self.id}, title='{self.title}', type={self.question_type})"


class SurveyQuestion(BaseTimeStampedUUIDModel):
    """Questions for specific surveys"""
    __tablename__ = "survey_questions"
    
    id = sa.Column(sa.Integer, primary_key=True)
    weekly_survey_id = sa.Column(sa.ForeignKey("weekly_surveys.id", ondelete="CASCADE"), nullable=False)
    template_id = sa.Column(sa.ForeignKey("survey_question_templates.id", ondelete="CASCADE"), nullable=False)
    title = sa.Column(sa.String(255), nullable=False)
    description = sa.Column(sa.Text, nullable=True)
    question_type = sa.Column(sa.Enum(QuestionTypeEnum), nullable=False)
    is_required = sa.Column(sa.Boolean, default=True, nullable=False)
    order = sa.Column(sa.Integer, nullable=False, default=0)
    options = sa.Column(sa.JSON, nullable=True)  # For multiple choice, rating scales, etc.
    
    # Relationships
    weekly_survey = relationship("WeeklySurvey", back_populates="questions")
    template = relationship("SurveyQuestionTemplate", back_populates="survey_questions")
    responses = relationship("SurveyResponse", back_populates="question")
    
    def __str__(self):
        return f"SurveyQuestion(id={self.id}, survey_id={self.weekly_survey_id}, title='{self.title}')"


class SurveyResponse(BaseTimeStampedUUIDModel):
    """Student responses to survey questions"""
    __tablename__ = "survey_responses"
    
    id = sa.Column(sa.Integer, primary_key=True)
    student_id = sa.Column(sa.ForeignKey("user.id", ondelete="CASCADE"), nullable=False)
    weekly_survey_id = sa.Column(sa.ForeignKey("weekly_surveys.id", ondelete="CASCADE"), nullable=False)
    question_id = sa.Column(sa.ForeignKey("survey_questions.id", ondelete="CASCADE"), nullable=False)
    
    # Response data - only one will be filled based on question type
    text_response = sa.Column(sa.Text, nullable=True)
    numeric_response = sa.Column(sa.Integer, nullable=True)
    boolean_response = sa.Column(sa.Boolean, nullable=True)
    json_response = sa.Column(sa.JSON, nullable=True)  # For complex responses
    
    # Relationships
    student = relationship("User", back_populates="survey_responses")
    weekly_survey = relationship("WeeklySurvey", back_populates="responses")
    question = relationship("SurveyQuestion", back_populates="responses")
    
    def __str__(self):
        return f"SurveyResponse(id={self.id}, student_id={self.student_id}, question_id={self.question_id})"


class Notification(BaseTimeStampedUUIDModel):
    __tablename__ = "notifications"

    id = sa.Column(sa.Integer, primary_key=True)
    user_id = sa.Column(sa.ForeignKey("user.id", ondelete="CASCADE"), nullable=False)
    user = relationship("User", back_populates="notifications")
    
    # Relationships to homework and question
    homework_id = sa.Column(sa.ForeignKey("homework.id", ondelete="CASCADE"), nullable=True, default=None)
    homework = relationship("Homework", foreign_keys=[homework_id])
    
    question_id = sa.Column(sa.ForeignKey("question.id", ondelete="CASCADE"), nullable=True, default=None)
    question = relationship("Question", foreign_keys=[question_id])
    
    title = sa.Column(sa.String(255), nullable=False)
    message = sa.Column(sa.Text, nullable=False)
    is_read = sa.Column(sa.Boolean, default=False, nullable=False)
    is_active = sa.Column(sa.Boolean, default=True, nullable=False)
    
    def __str__(self):
        return f"Notification(id={self.id}, user_id={self.user_id}, title='{self.title}')"


class BugReport(BaseTimeStampedModel):
    """
    Model for storing bug reports submitted by registered users.
    Users can report errors they found, optionally specifying book, chapter, and verse.
    """
    __tablename__ = "bug_report"
    
    id = sa.Column(sa.Integer, primary_key=True)
    
    # Description of the problem (required)
    description = sa.Column(sa.Text, nullable=False)
    
    # Optional references to book, chapter, and verse
    book_id = sa.Column(sa.ForeignKey("book.id", ondelete="SET NULL"), nullable=True)
    book = relationship("Book", foreign_keys=[book_id])
    
    chapter_id = sa.Column(sa.ForeignKey("chapter.id", ondelete="SET NULL"), nullable=True)
    chapter = relationship("Chapter", foreign_keys=[chapter_id])
    
    verse_id = sa.Column(sa.ForeignKey("verse.id", ondelete="SET NULL"), nullable=True)
    verse = relationship("Verse", foreign_keys=[verse_id])
    
    # User who created the report
    user_id = sa.Column(sa.ForeignKey("user.id", ondelete="CASCADE"), nullable=False)
    user = relationship("User", foreign_keys=[user_id])
    
    # Status of the report
    status = sa.Column(
        sa.Enum(BugReportStatusEnum),
        nullable=False,
        default=BugReportStatusEnum.created.value,
        server_default=BugReportStatusEnum.created.value,
    )
    
    # Severity level of the report
    severity = sa.Column(
        sa.Enum(BugReportSeverityEnum),
        nullable=False,
        default=BugReportSeverityEnum.medium.value,
        server_default=BugReportSeverityEnum.medium.value,
    )
    
    def __str__(self):
        book_info = f"Book {self.book_id}" if self.book_id else "No book"
        chapter_info = f", Chapter {self.chapter_id}" if self.chapter_id else ""
        verse_info = f", Verse {self.verse_id}" if self.verse_id else ""
        return f"BugReport(id={self.id}, user_id={self.user_id}, status={self.status.value}, {book_info}{chapter_info}{verse_info})"
