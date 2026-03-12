"""
Tests for WeeklySurvey computed properties
"""
import pytest
from datetime import datetime, date, timedelta
from server.user.models.user import WeeklySurvey


class TestWeeklySurveyProperties:
    """Test WeeklySurvey computed properties"""
    
    def test_week_start_property(self):
        """Test week_start property returns correct date"""
        # Create a WeeklySurvey with Monday as week_start_date
        monday = datetime(2024, 1, 15, 10, 0, 0)  # Monday, Jan 15, 2024
        survey = WeeklySurvey(
            user_id=1,
            week_start_date=monday
        )
        
        assert survey.week_start == date(2024, 1, 15)
        assert survey.week_start.weekday() == 0  # Monday
    
    def test_week_end_property(self):
        """Test week_end property returns correct date"""
        # Create a WeeklySurvey with Monday as week_start_date
        monday = datetime(2024, 1, 15, 10, 0, 0)  # Monday, Jan 15, 2024
        survey = WeeklySurvey(
            user_id=1,
            week_start_date=monday
        )
        
        expected_sunday = date(2024, 1, 21)  # Sunday, Jan 21, 2024
        assert survey.week_end == expected_sunday
        assert survey.week_end.weekday() == 6  # Sunday
    
    def test_week_range_consistency(self):
        """Test that week_start and week_end are consistent"""
        monday = datetime(2024, 1, 15, 10, 0, 0)  # Monday, Jan 15, 2024
        survey = WeeklySurvey(
            user_id=1,
            week_start_date=monday
        )
        
        # Week should be 7 days long
        week_duration = survey.week_end - survey.week_start
        assert week_duration.days == 6  # Monday to Sunday is 6 days difference
        
        # Week end should be 6 days after week start
        expected_end = survey.week_start + timedelta(days=6)
        assert survey.week_end == expected_end
    
    def test_different_weeks(self):
        """Test properties work for different weeks"""
        # Test week starting January 8, 2024 (Monday)
        week1_monday = datetime(2024, 1, 8, 10, 0, 0)
        survey1 = WeeklySurvey(
            user_id=1,
            week_start_date=week1_monday
        )
        
        assert survey1.week_start == date(2024, 1, 8)
        assert survey1.week_end == date(2024, 1, 14)
        
        # Test week starting January 22, 2024 (Monday)
        week2_monday = datetime(2024, 1, 22, 10, 0, 0)
        survey2 = WeeklySurvey(
            user_id=1,
            week_start_date=week2_monday
        )
        
        assert survey2.week_start == date(2024, 1, 22)
        assert survey2.week_end == date(2024, 1, 28)
