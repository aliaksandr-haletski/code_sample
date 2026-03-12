from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import date, datetime


class UserActivityBase(BaseModel):
    """Base schema for UserActivity"""
    is_active: bool = Field(..., description="Whether the user was active on this date")
    activity_date: date = Field(..., description="Date of the activity record", alias="date")
    last_activity_at: Optional[datetime] = Field(None, description="Last activity timestamp for this date")


class UserActivityCreate(UserActivityBase):
    """Schema for creating UserActivity"""
    user_id: int = Field(..., description="ID of the user")


class UserActivityUpdate(BaseModel):
    """Schema for updating UserActivity"""
    is_active: Optional[bool] = Field(None, description="Whether the user was active on this date")
    last_activity_at: Optional[datetime] = Field(None, description="Last activity timestamp for this date")


class UserActivityRead(UserActivityBase):
    """Schema for reading UserActivity"""
    id: int = Field(..., description="Unique identifier")
    user_id: int = Field(..., description="ID of the user")
    created_at: datetime = Field(..., description="Record creation timestamp")
    updated_on: datetime = Field(..., description="Record last update timestamp")

    model_config = ConfigDict(from_attributes=True)


class UserActivityWithUserRead(UserActivityRead):
    """Schema for reading UserActivity with user information"""
    user: Optional[dict] = Field(None, description="User information")

    model_config = ConfigDict(from_attributes=True)
