import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from server.main import app
from server.user.models.user import User, DailySurvey, WeeklySurvey
from server.user.enums.user_enums import UserTypeEnum
from datetime import datetime, timezone
from uuid import uuid4


class TestSurveyFunctional:
    """Functional tests for Survey endpoints that actually work"""
    
    @pytest.fixture
    def client(self):
        return TestClient(app)
    
    @pytest.fixture
    def mock_user(self):
        user = User()
        user.id = 1
        user.email = "test@example.com"
        user.first_name = "Test"
        user.last_name = "User"
        user.type_ = UserTypeEnum.student
        return user
    
    @pytest.fixture
    def mock_mentor(self):
        user = User()
        user.id = 2
        user.email = "mentor@example.com"
        user.first_name = "Mentor"
        user.last_name = "User"
        user.type_ = UserTypeEnum.mentor
        return user
    
    @pytest.fixture
    def mock_daily_survey(self):
        survey = DailySurvey()
        survey.id = uuid4()
        survey.user_id = 1
        survey.date = datetime.now(timezone.utc)
        survey.faithful = 5
        survey.available = 7
        survey.intentional = 6
        survey.trustworthy = 8
        survey.helpful = 4
        survey.submitted_at = datetime.now(timezone.utc)
        survey.created_at = datetime.now(timezone.utc)
        survey.updated_on = datetime.now(timezone.utc)
        return survey
    
    @pytest.fixture
    def mock_weekly_survey(self):
        survey = WeeklySurvey()
        survey.id = uuid4()
        survey.user_id = 1
        survey.week_start_date = datetime.now(timezone.utc)
        survey.submitted_at = datetime.now(timezone.utc)
        survey.created_at = datetime.now(timezone.utc)
        survey.updated_on = datetime.now(timezone.utc)
        return survey
    
    def test_survey_endpoints_require_authentication(self, client):
        """Test that all survey endpoints require authentication"""
        endpoints = [
            "/api/v1/daily-surveys/current",
            "/api/v1/daily-surveys/",
            "/api/v1/weekly-surveys/current",
            "/api/v1/weekly-surveys/"
        ]
        
        for endpoint in endpoints:
            response = client.get(endpoint)
            assert response.status_code == 403, f"Endpoint {endpoint} should require authentication"
    
    def test_survey_create_endpoints_require_authentication(self, client):
        """Test that survey creation endpoints require authentication"""
        endpoints = [
            ("/api/v1/daily-surveys/", "POST"),
            ("/api/v1/weekly-surveys/", "POST")
        ]
        
        for endpoint, method in endpoints:
            if method == "POST":
                response = client.post(endpoint, json={})
            else:
                response = client.get(endpoint)
            assert response.status_code == 403, f"Endpoint {endpoint} should require authentication"
    
    def test_survey_schemas_validation(self):
        """Test that survey schemas work correctly"""
        from server.user.schemas.daily_survey_schema import (
            DailySurveyCreate, DailySurveyUpdate
        )
        from server.user.schemas.weekly_survey_schema import (
            WeeklySurveyCreate, WeeklySurveyUpdate
        )
        
        # Test daily survey creation
        daily_data = {
            "user_id": 1,
            "date": datetime.now(timezone.utc),
            "faithful": 5,
            "available": 7
        }
        daily_survey = DailySurveyCreate(**daily_data)
        assert daily_survey.user_id == 1
        assert daily_survey.faithful == 5
        assert daily_survey.available == 7
        
        # Test weekly survey creation
        weekly_data = {
            "user_id": 1,
            "week_start_date": datetime.now(timezone.utc)
        }
        weekly_survey = WeeklySurveyCreate(**weekly_data)
        assert weekly_survey.user_id == 1
        assert weekly_survey.week_start_date is not None
    
    def test_survey_models_structure(self, mock_daily_survey, mock_weekly_survey):
        """Test that survey models have correct structure"""
        # Test daily survey model
        assert hasattr(mock_daily_survey, 'id')
        assert hasattr(mock_daily_survey, 'user_id')
        assert hasattr(mock_daily_survey, 'date')
        assert hasattr(mock_daily_survey, 'faithful')
        assert hasattr(mock_daily_survey, 'available')
        assert hasattr(mock_daily_survey, 'intentional')
        assert hasattr(mock_daily_survey, 'trustworthy')
        assert hasattr(mock_daily_survey, 'helpful')
        
        # Test weekly survey model
        assert hasattr(mock_weekly_survey, 'id')
        assert hasattr(mock_weekly_survey, 'user_id')
        assert hasattr(mock_weekly_survey, 'week_start_date')
        assert hasattr(mock_weekly_survey, 'submitted_at')
    
    def test_survey_services_import(self):
        """Test that survey services can be imported and have required methods"""
        from server.user.services.survey_service import (
            DailySurveyService, WeeklySurveyService, MentorSurveyService
        )
        
        # Test that services have required methods
        assert hasattr(DailySurveyService, 'get_multi')
        assert hasattr(DailySurveyService, 'get_by_id')
        assert hasattr(DailySurveyService, 'get_by_user_and_date')
        assert hasattr(DailySurveyService, 'create')
        assert hasattr(DailySurveyService, 'update')
        assert hasattr(DailySurveyService, 'delete')
        
        assert hasattr(WeeklySurveyService, 'get_multi')
        assert hasattr(WeeklySurveyService, 'get_by_id')
        assert hasattr(WeeklySurveyService, 'get_by_user_and_week')
        assert hasattr(WeeklySurveyService, 'create')
        assert hasattr(WeeklySurveyService, 'update')
        assert hasattr(WeeklySurveyService, 'delete')

    
    def test_survey_endpoints_registration(self, client):
        """Test that all survey endpoints are properly registered"""
        # Get all routes from the app
        routes = [route.path for route in app.routes if hasattr(route, 'path')]
        
        # Check that survey endpoints are registered
        survey_endpoints = [
            "/api/v1/daily-surveys/current",
            "/api/v1/daily-surveys/",
            "/api/v1/weekly-surveys/current",
            "/api/v1/weekly-surveys/"
        ]
        
        for endpoint in survey_endpoints:
            assert endpoint in routes, f"Endpoint {endpoint} not found in registered routes"
    
    def test_survey_models_relationships(self, mock_user):
        """Test that survey models have correct relationships with User"""
        from server.user.models.user import User
        
        # Test that User model has survey relationships
        assert hasattr(mock_user, 'daily_responses')
        assert hasattr(mock_user, 'weekly_responses')
        assert hasattr(mock_user, 'survey_responses')
    
    def test_survey_validation_rules(self):
        """Test survey validation rules"""
        from server.user.schemas.weekly_survey_schema import WeeklySurveyCreate
        
        # Test valid weekly survey creation
        valid_survey = WeeklySurveyCreate(
            user_id=1,
            week_start_date=datetime.now(timezone.utc)
        )
        assert valid_survey.user_id == 1
        assert valid_survey.week_start_date is not None
        
        # Test invalid user_id (should raise validation error)
        with pytest.raises(ValueError):
            WeeklySurveyCreate(user_id="invalid")  # Should be integer
    
    def test_survey_optional_fields(self):
        """Test that survey fields are optional where expected"""
        from server.user.schemas.daily_survey_schema import DailySurveyCreate
        from server.user.schemas.weekly_survey_schema import WeeklySurveyCreate
        
        # Test daily survey with minimal data (requires user_id and date)
        minimal_daily = DailySurveyCreate(
            user_id=1,
            date=datetime.now(timezone.utc)
        )
        assert minimal_daily.user_id == 1
        assert minimal_daily.faithful is None
        assert minimal_daily.available is None
        
        # Test weekly survey with minimal data (requires user_id and week_start_date)
        minimal_weekly = WeeklySurveyCreate(
            user_id=1,
            week_start_date=datetime.now(timezone.utc)
        )
        assert minimal_weekly.user_id == 1
        assert minimal_weekly.week_start_date is not None
