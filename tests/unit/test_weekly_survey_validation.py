"""
Tests for WeeklySurvey validation
"""
import pytest
from pydantic import ValidationError
from datetime import datetime, timezone
from server.user.schemas.weekly_survey_schema import WeeklySurveyCreate, WeeklySurveyUpdate


class TestWeeklySurveyValidation:
    """Test WeeklySurvey field validation"""
    
    def test_valid_weekly_survey_creation(self):
        """Test valid weekly survey creation"""
        now = datetime.now(timezone.utc)
        valid_data = {
            "user_id": 1,
            "week_start_date": now
        }
        
        # Test create schema
        create_survey = WeeklySurveyCreate(**valid_data)
        assert create_survey.user_id == 1
        assert create_survey.week_start_date == now
    
    def test_weekly_survey_update(self):
        """Test weekly survey update"""
        now = datetime.now(timezone.utc)
        valid_data = {
            "user_id": 1,
            "week_start_date": now
        }
        
        # Test update schema
        update_survey = WeeklySurveyUpdate(**valid_data)
        assert update_survey.user_id == 1
        assert update_survey.week_start_date == now
        
        # Test with optional fields
        update_survey_optional = WeeklySurveyUpdate()
        assert update_survey_optional.user_id is None
        assert update_survey_optional.week_start_date is None
    
    def test_invalid_datetime_type(self):
        """Test invalid datetime type is rejected"""
        invalid_data = {
            "user_id": 1,
            "week_start_date": "not_a_datetime"
        }
        
        with pytest.raises(ValidationError) as exc_info:
            WeeklySurveyCreate(**invalid_data)
        
        errors = exc_info.value.errors()
        assert len(errors) > 0
        assert any("datetime" in str(error) for error in errors)
    
    def test_none_values_allowed(self):
        """Test None values are allowed for optional fields"""
        # Test update schema with None (create requires user_id and week_start_date)
        update_survey = WeeklySurveyUpdate()
        assert update_survey.user_id is None
        assert update_survey.week_start_date is None
    
    def test_valid_datetime_values(self):
        """Test valid datetime values pass validation"""
        now = datetime.now(timezone.utc)
        past_date = datetime(2024, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        future_date = datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        
        # Test create schema with different datetime values
        create_survey_now = WeeklySurveyCreate(user_id=1, week_start_date=now)
        assert create_survey_now.week_start_date == now
        
        create_survey_past = WeeklySurveyCreate(user_id=2, week_start_date=past_date)
        assert create_survey_past.week_start_date == past_date
        
        create_survey_future = WeeklySurveyCreate(user_id=3, week_start_date=future_date)
        assert create_survey_future.week_start_date == future_date
    
    def test_update_schema_validation(self):
        """Test WeeklySurveyUpdate validation works the same as create"""
        now = datetime.now(timezone.utc)
        valid_data = {
            "user_id": 1,
            "week_start_date": now
        }
        
        # Test update schema
        update_survey = WeeklySurveyUpdate(**valid_data)
        assert update_survey.user_id == 1
        assert update_survey.week_start_date == now


class TestWeeklySurveyServiceValidation:
    """Test WeeklySurvey service validation"""
    
    def test_weekly_survey_schema_imports(self):
        """Test that weekly survey schemas can be imported correctly"""
        from server.user.schemas.weekly_survey_schema import (
            WeeklySurveyCreate, 
            WeeklySurveyUpdate, 
            WeeklySurveyRead,
            WeeklySurveyWithDetails,
            WeeklySurveyList
        )
        
        # Test that schemas are importable
        assert WeeklySurveyCreate is not None
        assert WeeklySurveyUpdate is not None
        assert WeeklySurveyRead is not None
        assert WeeklySurveyWithDetails is not None
        assert WeeklySurveyList is not None
    
    def test_weekly_survey_service_imports(self):
        """Test that weekly survey service can be imported correctly"""
        from server.user.services.weekly_survey_service import WeeklySurveyService
        
        # Test that service is importable
        assert WeeklySurveyService is not None
        assert hasattr(WeeklySurveyService, 'create_weekly_survey')
        assert hasattr(WeeklySurveyService, 'get_current_week_survey')
        assert hasattr(WeeklySurveyService, 'get_last_survey_for_user')
