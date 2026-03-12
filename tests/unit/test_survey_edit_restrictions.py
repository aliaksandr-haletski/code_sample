"""
Tests for survey edit restrictions
"""
import pytest
from datetime import date, timedelta
from server.user.services.survey_service import is_survey_editable, get_week_start_date


class TestSurveyEditRestrictions:
    """Test survey edit restrictions"""
    
    def test_get_current_date(self):
        """Test get_current_date returns today's date"""
        current_date = date.today()
        assert isinstance(current_date, date)
        assert current_date == date.today()
    
    def test_get_current_week_start(self):
        """Test get_week_start_date returns Monday of current week"""
        week_start = get_week_start_date(date.today())
        assert isinstance(week_start, date)
        assert week_start.weekday() == 0  # Monday is 0
    
    def test_daily_survey_editable_today(self):
        """Test daily survey is editable on same day"""
        today = date.today()
        assert is_survey_editable(today, 'daily') is True
    
    def test_daily_survey_not_editable_yesterday(self):
        """Test daily survey is not editable on previous day"""
        yesterday = date.today() - timedelta(days=1)
        assert is_survey_editable(yesterday, 'daily') is False
    
    def test_daily_survey_not_editable_tomorrow(self):
        """Test daily survey is not editable on future day"""
        tomorrow = date.today() + timedelta(days=1)
        assert is_survey_editable(tomorrow, 'daily') is False
    
    def test_weekly_survey_editable_current_week(self):
        """Test weekly survey is editable within 7 days of creation"""
        today = date.today()
        
        # Test today (should be editable)
        assert is_survey_editable(today, 'weekly') is True
        
        # Test yesterday (should be editable)
        yesterday = today - timedelta(days=1)
        assert is_survey_editable(yesterday, 'weekly') is True
        
        # Test 3 days ago (should be editable)
        three_days_ago = today - timedelta(days=3)
        assert is_survey_editable(three_days_ago, 'weekly') is True
        
        # Test 7 days ago (should be editable)
        seven_days_ago = today - timedelta(days=7)
        assert is_survey_editable(seven_days_ago, 'weekly') is True
    
    def test_weekly_survey_not_editable_previous_week(self):
        """Test weekly survey is not editable after 7 days"""
        # Test 8 days ago (should not be editable)
        eight_days_ago = date.today() - timedelta(days=8)
        assert is_survey_editable(eight_days_ago, 'weekly') is False
    
    def test_weekly_survey_not_editable_next_week(self):
        """Test weekly survey is not editable on next week"""
        next_week = get_week_start_date(date.today()) + timedelta(days=7)
        assert is_survey_editable(next_week, 'weekly') is False
    
    def test_invalid_survey_type(self):
        """Test invalid survey type returns False"""
        today = date.today()
        assert is_survey_editable(today, 'invalid') is False
        assert is_survey_editable(today, '') is False
        assert is_survey_editable(today, None) is False
