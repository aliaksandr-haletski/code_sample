"""
Test validation functions in survey_service
"""
import pytest
from server.user.services.survey_service import validate_weekly_survey_ratings


class TestSurveyServiceValidation:
    """Test validation functions in survey_service"""

    def test_valid_ratings(self):
        """Test valid rating values pass validation"""
        valid_data = {
            "q1_faithful": 5,
            "q2_serve_others": 8,
            "q3_bible_study": 3,
            "q4_trustworthy_friend": 10,
            "q5_help_others_grow": 1,
        }
        
        # Should not raise any exception
        validate_weekly_survey_ratings(valid_data)

    def test_none_values_allowed(self):
        """Test None values are allowed for optional fields"""
        data_with_nones = {
            "q1_faithful": None,
            "q2_serve_others": 5,
            "q3_bible_study": None,
        }
        
        # Should not raise any exception
        validate_weekly_survey_ratings(data_with_nones)

    def test_invalid_rating_too_low(self):
        """Test validation fails for ratings below 1"""
        invalid_data = {"q1_faithful": 0}
        
        with pytest.raises(ValueError) as exc_info:
            validate_weekly_survey_ratings(invalid_data)
        
        assert "Rating must be between 1 and 10" in str(exc_info.value)
        assert "q1_faithful" in str(exc_info.value)

    def test_invalid_rating_too_high(self):
        """Test validation fails for ratings above 10"""
        invalid_data = {"q2_serve_others": 11}
        
        with pytest.raises(ValueError) as exc_info:
            validate_weekly_survey_ratings(invalid_data)
        
        assert "Rating must be between 1 and 10" in str(exc_info.value)
        assert "q2_serve_others" in str(exc_info.value)

    def test_invalid_rating_non_integer(self):
        """Test validation fails for non-integer values"""
        invalid_data = {"q3_bible_study": "5"}
        
        with pytest.raises(ValueError) as exc_info:
            validate_weekly_survey_ratings(invalid_data)
        
        assert "Rating must be an integer" in str(exc_info.value)
        assert "q3_bible_study" in str(exc_info.value)

    def test_mixed_valid_invalid_values(self):
        """Test validation with mix of valid and invalid values"""
        mixed_data = {
            "q1_faithful": 5,  # Valid
            "q2_serve_others": 0,  # Invalid - too low
            "q3_bible_study": 11,  # Invalid - too high
        }
        
        with pytest.raises(ValueError) as exc_info:
            validate_weekly_survey_ratings(mixed_data)
        
        # Should fail on first invalid field found
        assert "Rating must be between 1 and 10" in str(exc_info.value)

    def test_empty_data(self):
        """Test validation with empty data"""
        empty_data = {}
        
        # Should not raise any exception
        validate_weekly_survey_ratings(empty_data)

    def test_all_rating_fields_validation(self):
        """Test validation for all rating fields"""
        rating_fields = ["q1_faithful", "q2_serve_others", "q3_bible_study", "q4_trustworthy_friend", "q5_help_others_grow"]
        
        for field in rating_fields:
            # Test invalid value for each field
            invalid_data = {field: 0}
            
            with pytest.raises(ValueError) as exc_info:
                validate_weekly_survey_ratings(invalid_data)
            
            assert field in str(exc_info.value)
            assert "Rating must be between 1 and 10" in str(exc_info.value)
