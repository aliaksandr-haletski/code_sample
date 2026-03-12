from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Dict, Any, Union
from datetime import datetime


class SurveyResponseBase(BaseModel):
    """Base schema for SurveyResponse"""
    text_response: Optional[str] = Field(None, description="Text response")
    numeric_response: Optional[int] = Field(None, description="Numeric response")
    boolean_response: Optional[bool] = Field(None, description="Boolean response")
    json_response: Optional[Dict[str, Any]] = Field(None, description="Complex JSON response")


class SurveyResponseCreate(SurveyResponseBase):
    """Schema for creating SurveyResponse"""
    student_id: int = Field(..., description="ID of the student")
    weekly_survey_id: int = Field(..., description="ID of the weekly survey")
    question_id: int = Field(..., description="ID of the survey question")


class SurveyResponseUpdate(BaseModel):
    """Schema for updating SurveyResponse"""
    text_response: Optional[str] = Field(None, description="Text response")
    numeric_response: Optional[int] = Field(None, description="Numeric response")
    boolean_response: Optional[bool] = Field(None, description="Boolean response")
    json_response: Optional[Dict[str, Any]] = Field(None, description="Complex JSON response")


class SurveyResponseRead(SurveyResponseBase):
    """Schema for reading SurveyResponse"""
    id: int = Field(..., description="Unique identifier")
    student_id: int = Field(..., description="ID of the student")
    weekly_survey_id: int = Field(..., description="ID of the weekly survey")
    question_id: int = Field(..., description="ID of the survey question")
    created_at: datetime = Field(..., description="Record creation timestamp")
    updated_on: datetime = Field(..., description="Record last update timestamp")
    
    model_config = ConfigDict(from_attributes=True)


class SurveyResponseList(BaseModel):
    """Schema for listing SurveyResponse"""
    id: int = Field(..., description="Unique identifier")
    student_id: int = Field(..., description="ID of the student")
    question_id: int = Field(..., description="ID of the survey question")
    text_response: Optional[str] = Field(None, description="Text response")
    numeric_response: Optional[int] = Field(None, description="Numeric response")
    boolean_response: Optional[bool] = Field(None, description="Boolean response")
    
    model_config = ConfigDict(from_attributes=True)


class SurveyResponseWithQuestion(SurveyResponseRead):
    """Schema for SurveyResponse with question details"""
    question_title: Optional[str] = Field(None, description="Question title")
    question_type: Optional[str] = Field(None, description="Question type")
    
    model_config = ConfigDict(from_attributes=True)


class SurveyResponseSubmit(BaseModel):
    """Schema for submitting survey responses"""
    question_id: int = Field(..., description="ID of the survey question")
    text_response: Optional[str] = Field(None, description="Text response")
    numeric_response: Optional[int] = Field(None, description="Numeric response")
    boolean_response: Optional[bool] = Field(None, description="Boolean response")
    json_response: Optional[Dict[str, Any]] = Field(None, description="Complex JSON response")
