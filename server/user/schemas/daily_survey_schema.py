from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime
from uuid import UUID


class DailySurveyBase(BaseModel):
    user_id: int = Field(..., description="ID of the user who submitted the survey")
    date: datetime = Field(..., description="Date of the survey")
    submitted_at: Optional[datetime] = Field(None, description="When the survey was submitted")
    
    # F.A.I.T.H. method fields
    faithful: Optional[int] = Field(None, description="F - Faithful Follower")
    available: Optional[int] = Field(None, description="A - Available Servant")
    intentional: Optional[int] = Field(None, description="I - Intentional Learner")
    trustworthy: Optional[int] = Field(None, description="T - Trustworthy Friend")
    helpful: Optional[int] = Field(None, description="H - Helpful Guide")


class DailySurveyCreate(DailySurveyBase):
    pass


class DailySurveyUpdate(BaseModel):
    user_id: Optional[int] = Field(None, description="ID of the user who submitted the survey")
    date: Optional[datetime] = Field(None, description="Date of the survey")
    submitted_at: Optional[datetime] = Field(None, description="When the survey was submitted")
    faithful: Optional[int] = Field(None, description="F - Faithful Follower")
    available: Optional[int] = Field(None, description="A - Available Servant")
    intentional: Optional[int] = Field(None, description="I - Intentional Learner")
    trustworthy: Optional[int] = Field(None, description="T - Trustworthy Friend")
    helpful: Optional[int] = Field(None, description="H - Helpful Guide")


class DailySurveyRead(DailySurveyBase):
    id: int = Field(..., description="Unique identifier of the daily survey")
    uid: Optional[UUID] = Field(None, description="UUID of the daily survey")
    created_at: datetime = Field(..., description="Timestamp of creation")
    updated_on: datetime = Field(..., description="Timestamp of last update")
    
    # Computed properties
    date_str: Optional[str] = Field(None, description="Date as string (YYYY-MM-DD)")
    is_complete: Optional[bool] = Field(None, description="Whether all F.A.I.T.H. fields are filled")
    is_submitted: bool = Field(..., description="Whether thяe survey has been submitted")
    previous_day_survey_submitted_at: Optional[datetime] = Field(None, description="Timestamp when the previous day's survey was submitted")

    model_config = ConfigDict(from_attributes=True)


class DailySurveyStats(BaseModel):
    """Schema for DailySurvey statistics"""
    start_date: datetime = Field(..., description="Start date of the statistics period")
    end_date: datetime = Field(..., description="End date of the statistics period")
    total_surveys: int = Field(..., description="Total number of surveys in the period")
    submitted_surveys: int = Field(..., description="Number of submitted surveys")
    
    # Average ratings (rounded to 1 decimal place)
    avg_faithful: Optional[float] = Field(None, description="Average Faithful Follower rating")
    avg_available: Optional[float] = Field(None, description="Average Available Servant rating")
    avg_intentional: Optional[float] = Field(None, description="Average Intentional Learner rating")
    avg_trustworthy: Optional[float] = Field(None, description="Average Trustworthy Friend rating")
    avg_helpful: Optional[float] = Field(None, description="Average Helpful Guide rating")
    
    # Overall average
    avg_overall: Optional[float] = Field(None, description="Overall average of all FAITH ratings")


class DailySurveyList(BaseModel):
    items: List[DailySurveyRead]
    total: int
    page: int
    size: int
    pages: int
