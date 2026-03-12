from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Dict, Any
from datetime import datetime
from server.user.enums.user_enums import QuestionTypeEnum


class SurveyQuestionBase(BaseModel):
    """Base schema for SurveyQuestion"""
    title: str = Field(..., min_length=1, max_length=255, description="Question title")
    description: Optional[str] = Field(None, description="Question description")
    question_type: QuestionTypeEnum = Field(..., description="Type of question")
    is_required: bool = Field(True, description="Whether the question is required")
    order: int = Field(0, ge=0, description="Display order")
    options: Optional[Dict[str, Any]] = Field(None, description="Question options (for multiple choice, rating scales, etc.)")


class SurveyQuestionCreate(SurveyQuestionBase):
    """Schema for creating SurveyQuestion"""
    weekly_survey_id: int = Field(..., description="ID of the weekly survey")
    template_id: int = Field(..., description="ID of the question template")


class SurveyQuestionUpdate(BaseModel):
    """Schema for updating SurveyQuestion"""
    title: Optional[str] = Field(None, min_length=1, max_length=255, description="Question title")
    description: Optional[str] = Field(None, description="Question description")
    question_type: Optional[QuestionTypeEnum] = Field(None, description="Type of question")
    is_required: Optional[bool] = Field(None, description="Whether the question is required")
    order: Optional[int] = Field(None, ge=0, description="Display order")
    options: Optional[Dict[str, Any]] = Field(None, description="Question options")


class SurveyQuestionRead(SurveyQuestionBase):
    """Schema for reading SurveyQuestion"""
    id: int = Field(..., description="Unique identifier")
    weekly_survey_id: int = Field(..., description="ID of the weekly survey")
    template_id: int = Field(..., description="ID of the question template")
    created_at: datetime = Field(..., description="Record creation timestamp")
    updated_on: datetime = Field(..., description="Record last update timestamp")
    
    model_config = ConfigDict(from_attributes=True)


class SurveyQuestionList(BaseModel):
    """Schema for listing SurveyQuestion"""
    id: int = Field(..., description="Unique identifier")
    title: str = Field(..., description="Question title")
    question_type: QuestionTypeEnum = Field(..., description="Type of question")
    is_required: bool = Field(..., description="Whether the question is required")
    order: int = Field(..., description="Display order")
    weekly_survey_id: int = Field(..., description="ID of the weekly survey")
    
    model_config = ConfigDict(from_attributes=True)
