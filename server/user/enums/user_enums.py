from enum import auto

from server.core.enums.base_enum import BaseEnum


class UserTypeEnum(str, BaseEnum):
    user = auto()
    admin = auto()
    mentor = auto()
    student = auto()
    manager = auto()


class MentorRequestStatusEnum(BaseEnum):
    """Enum for mentor request statuses"""
    pending = auto()
    accepted = auto()
    rejected = auto()
    completed = auto()


class MentoringRequestStatusEnum(BaseEnum):
    """Enum for mentoring request statuses"""
    pending = auto()
    approved = auto()
    rejected = auto()
    withdrawn = auto()


class QuestionTypeEnum(BaseEnum):
    """Enum for survey question types"""
    text = auto()           # Free text input
    number = auto()         # Numeric input
    boolean = auto()        # Yes/No question
    multiple_choice = auto() # Single choice from options
    multiple_select = auto() # Multiple choices from options
    rating_scale = auto()   # Rating scale (1-10, 1-5, etc.)
    date = auto()          # Date input
    email = auto()         # Email input
    url = auto()           # URL input


class BugReportStatusEnum(BaseEnum):
    """Enum for bug report statuses"""
    created = auto()    # Report created
    ready = auto()      # Report ready (processed)


class BugReportSeverityEnum(BaseEnum):
    """Enum for bug report severity levels"""
    low = auto()        # Low severity
    medium = auto()     # Medium severity
    high = auto()       # High severity
    critical = auto()   # Critical severity
