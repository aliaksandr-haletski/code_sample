from pydantic import BaseModel, ConfigDict
from typing import Optional, TYPE_CHECKING
from datetime import datetime

if TYPE_CHECKING:
    from server.user.schemas.student_mentor_schema import StudentMentorRead


class MentorSummary(BaseModel):
    """Summary of mentor information"""
    id: int
    first_name: str
    last_name: str
    active: bool

    model_config = ConfigDict(from_attributes=True)


class StudentSummary(BaseModel):
    """Summary of student information"""
    id: int
    first_name: str
    last_name: str
    active: bool

    model_config = ConfigDict(from_attributes=True)


class StudentMentorBase(BaseModel):
    student_id: Optional[int] = None
    mentor_id: Optional[int] = None
    is_active: Optional[bool] = True
    notes: Optional[str] = None


class StudentMentorCreate(StudentMentorBase):
    pass


class StudentMentorUpdate(StudentMentorBase):
    pass


class StudentMentorRead(StudentMentorBase):
    id: int
    created_at: datetime
    updated_on: datetime

    model_config = ConfigDict(from_attributes=True)


class StudentMentorWithMentorSummary(StudentMentorBase):
    """StudentMentor with mentor summary instead of just mentor_id"""
    id: int
    created_at: datetime
    updated_on: datetime
    mentor: MentorSummary

    model_config = ConfigDict(from_attributes=True)


class StudentMentorWithStudentSummary(StudentMentorBase):
    """StudentMentor with student summary instead of just student_id"""
    id: int
    created_at: datetime
    updated_on: datetime
    student: StudentSummary

    model_config = ConfigDict(from_attributes=True)
