from uuid import UUID
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime
from server.user.schemas.survey_question_schema import SurveyQuestionRead
from server.user.schemas.survey_response_schema import SurveyResponseRead


class WeeklySurveyBase(BaseModel):
    user_id: int = Field(..., description="ID of the user who submitted the survey")
    week_start_date: datetime = Field(..., description="Start date of the week (Monday)")
    submitted_at: Optional[datetime] = Field(None, description="When the survey was submitted")


class WeeklySurveyCreate(WeeklySurveyBase):
    pass


class WeeklySurveyUpdate(BaseModel):
    user_id: Optional[int] = Field(None, description="ID of the user who submitted the survey")
    week_start_date: Optional[datetime] = Field(None, description="Start date of the week (Monday)")
    submitted_at: Optional[datetime] = Field(None, description="When the survey was submitted")


class WeeklySurveyRead(WeeklySurveyBase):
    id: int = Field(..., description="Unique identifier of the weekly survey")
    uid: Optional[UUID] = Field(None, description="UUID of the weekly survey")
    created_at: datetime = Field(..., description="Timestamp of creation")
    updated_on: datetime = Field(..., description="Timestamp of last update")
    
    # Computed properties
    is_submitted: bool = Field(False, description="Whether the survey has been submitted")
    week_start: Optional[datetime] = Field(None, description="Week start date ")
    week_end: Optional[datetime] = Field(None, description="Week end date")
    previous_week_survey_submitted_at: Optional[datetime] = Field(None, description="Timestamp when the previous week's survey was submitted")

    model_config = ConfigDict(from_attributes=True)


class WeeklySurveyWithDetails(WeeklySurveyRead):
    """Weekly survey with related questions and responses"""
    questions: Optional[List[SurveyQuestionRead]] = Field(None, description="Questions in this survey")
    responses: Optional[List[SurveyResponseRead]] = Field(None, description="Responses to this survey")
    questions_count: Optional[int] = Field(None, description="Number of questions in this survey")
    responses_count: Optional[int] = Field(None, description="Number of responses to this survey")

    model_config = ConfigDict(from_attributes=True)


class WeeklySurveyList(BaseModel):
    items: List[WeeklySurveyRead]
    total: int
    page: int
    size: int
    pages: int