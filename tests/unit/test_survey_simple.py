import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from server.main import app
from server.user.models.user import User
from server.user.enums.user_enums import UserTypeEnum


class TestSurveyEndpoints:
    """Simple test cases for Survey endpoints"""
    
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
    
    def test_daily_surveys_current_endpoint_exists(self, client):
        """Test that daily surveys current endpoint exists"""
        # This test just checks that the endpoint is registered
        # We'll get 403 because we're not authenticated, but that's expected
        response = client.get("/api/v1/daily-surveys/current")
        assert response.status_code == 403  # Forbidden is expected without auth
    
    def test_weekly_surveys_current_endpoint_exists(self, client):
        """Test that weekly surveys current endpoint exists"""
        # This test just checks that the endpoint is registered
        # We'll get 401 because we're not authenticated, but that's expected
        response = client.get("/api/v1/weekly-surveys/current")
        assert response.status_code == 403  # Forbidden is expected without auth
    
    
    def test_daily_surveys_list_endpoint_exists(self, client):
        """Test that daily surveys list endpoint exists"""
        response = client.get("/api/v1/daily-surveys/")
        assert response.status_code == 403  # Forbidden is expected without auth
    
    def test_weekly_surveys_list_endpoint_exists(self, client):
        """Test that weekly surveys list endpoint exists"""
        response = client.get("/api/v1/weekly-surveys/")
        assert response.status_code == 403  # Forbidden is expected without auth
    
    def test_daily_surveys_create_endpoint_exists(self, client):
        """Test that daily surveys create endpoint exists"""
        response = client.post("/api/v1/daily-surveys/", json={})
        assert response.status_code == 403  # Forbidden is expected without auth
    
    def test_weekly_surveys_create_endpoint_exists(self, client):
        """Test that weekly surveys create endpoint exists"""
        response = client.post("/api/v1/weekly-surveys/", json={})
        assert response.status_code == 403  # Forbidden is expected without auth
    
    def test_survey_endpoints_are_registered(self, client):
        """Test that all survey endpoints are properly registered"""
        # Get all routes from the app
        routes = [route.path for route in app.routes if hasattr(route, 'path')]
        
        # Check that survey endpoints are registered
        survey_endpoints = [
            "/api/v1/daily-surveys/current",
            "/api/v1/weekly-surveys/current", 
            "/api/v1/daily-surveys/",
            "/api/v1/weekly-surveys/"
        ]
        
        for endpoint in survey_endpoints:
            assert endpoint in routes, f"Endpoint {endpoint} not found in registered routes"
    
    def test_survey_schemas_import(self):
        """Test that survey schemas can be imported"""
        from datetime import datetime
        from server.user.schemas.daily_survey_schema import (
            DailySurveyCreate, DailySurveyUpdate, DailySurveyRead
        )
        from server.user.schemas.weekly_survey_schema import (
            WeeklySurveyCreate, WeeklySurveyUpdate, WeeklySurveyRead
        )
        
        # Test that schemas can be instantiated with required fields
        daily_create = DailySurveyCreate(
            user_id=1,
            date=datetime.now()
        )
        weekly_create = WeeklySurveyCreate(
            user_id=1,
            week_start_date=datetime.now()
        )
        
        assert daily_create is not None
        assert weekly_create is not None
    
    def test_survey_services_import(self):
        """Test that survey services can be imported"""
        from server.user.services.survey_service import (
            DailySurveyService, WeeklySurveyService, MentorSurveyService
        )
        
        # Test that services exist
        assert DailySurveyService is not None
        assert WeeklySurveyService is not None
        assert MentorSurveyService is not None
    
    def test_survey_models_import(self):
        """Test that survey models can be imported"""
        from server.user.models.user import DailySurvey, WeeklySurvey
        
        # Test that models exist
        assert DailySurvey is not None
        assert WeeklySurvey is not None
