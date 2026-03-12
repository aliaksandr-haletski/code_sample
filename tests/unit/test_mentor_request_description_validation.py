"""
Test validation for mentor request description field - only English letters allowed
"""
import pytest
from pydantic import ValidationError
from server.user.schemas.mentor_request_schema import MentorRequestCreate, MentorRequestUpdate
from server.user.schemas.mentoring_request_schema import MentoringRequestCreate, MentoringRequestUpdate


class TestMentorRequestDescriptionValidation:
    """Test mentor request description field validation - only English letters and allowed symbols"""

    def test_valid_description_english_only(self):
        """Test valid descriptions with English letters and allowed symbols pass validation"""
        valid_descriptions = [
            "I need help with my spiritual growth",
            "Looking for guidance in Bible study",
            "Need mentorship for prayer life",
            "Help with understanding God's word",
            "Seeking spiritual direction and wisdom",
            "I want to grow closer to God",
            "Need support in my faith journey",
            "Looking for a mentor to guide me",
            "Help with understanding the Bible",
            "Seeking spiritual growth and development"
        ]
        
        for description in valid_descriptions:
            data = {
                "student_id": 1,
                "title": "Test Request",
                "description": description
            }
            
            # Should not raise any exception
            MentorRequestCreate(**data)
            MentorRequestUpdate(**data)

    def test_valid_description_with_punctuation(self):
        """Test valid descriptions with punctuation marks pass validation"""
        valid_descriptions = [
            "I need help with my spiritual growth!",
            "Looking for guidance in Bible study?",
            "Need mentorship for prayer life...",
            "Help with understanding God's word.",
            "Seeking spiritual direction and wisdom;",
            "I want to grow closer to God:",
            "Need support in my faith journey,",
            "Looking for a mentor to guide me -",
            "Help with understanding the Bible (and more)",
            "Seeking spiritual growth and development [urgent]",
            "Need help with: prayer, Bible study, and worship",
            "Looking for a mentor who can help me grow in faith",
            "I'm seeking guidance in my spiritual journey",
            "Need support with: 1) Prayer, 2) Bible study, 3) Worship",
            "Looking for a mentor - preferably someone experienced"
        ]
        
        for description in valid_descriptions:
            data = {
                "student_id": 1,
                "title": "Test Request",
                "description": description
            }
            
            # Should not raise any exception
            MentorRequestCreate(**data)
            MentorRequestUpdate(**data)

    def test_valid_description_with_numbers(self):
        """Test valid descriptions with numbers pass validation"""
        valid_descriptions = [
            "I need help with my spiritual growth for 3 months",
            "Looking for guidance in Bible study 2 times per week",
            "Need mentorship for prayer life - 1 hour daily",
            "Help with understanding God's word in 2024",
            "Seeking spiritual direction for the next 6 months",
            "I want to grow closer to God in 30 days",
            "Need support in my faith journey for 1 year",
            "Looking for a mentor to guide me for 6 months",
            "Help with understanding the Bible - 2 hours per week",
            "Seeking spiritual growth and development in 2024"
        ]
        
        for description in valid_descriptions:
            data = {
                "student_id": 1,
                "title": "Test Request",
                "description": description
            }
            
            # Should not raise any exception
            MentorRequestCreate(**data)
            MentorRequestUpdate(**data)

    def test_invalid_description_with_non_english_letters(self):
        """Test descriptions with non-English letters are rejected"""
        invalid_descriptions = [
            "I need help with my spiritual growth (русский текст)",
            "Looking for guidance in Bible study (עברית)",
            "Need mentorship for prayer life (中文)",
            "Help with understanding God's word (日本語)",
            "Seeking spiritual direction and wisdom (العربية)",
            "I want to grow closer to God (हिन्दी)",
            "Need support in my faith journey (한국어)",
            "Looking for a mentor to guide me (ไทย)",
            "Help with understanding the Bible (ελληνικά)",
            "Seeking spiritual growth and development (русский)"
        ]
        
        for description in invalid_descriptions:
            data = {
                "student_id": 1,
                "title": "Test Request",
                "description": description
            }
            
            with pytest.raises(ValidationError) as exc_info:
                MentorRequestCreate(**data)
            
            errors = exc_info.value.errors()
            assert len(errors) > 0
            assert any("Description can only contain English letters, numbers, spaces, and common punctuation marks" in str(error) for error in errors)

    def test_invalid_description_with_special_unicode(self):
        """Test descriptions with special Unicode characters are rejected"""
        invalid_descriptions = [
            "I need help with my spiritual growth ★",
            "Looking for guidance in Bible study →",
            "Need mentorship for prayer life ♥",
            "Help with understanding God's word ✨",
            "Seeking spiritual direction and wisdom 🎯",
            "I want to grow closer to God 🌟",
            "Need support in my faith journey 💪",
            "Looking for a mentor to guide me 🚀",
            "Help with understanding the Bible 📖",
            "Seeking spiritual growth and development 🌱"
        ]
        
        for description in invalid_descriptions:
            data = {
                "student_id": 1,
                "title": "Test Request",
                "description": description
            }
            
            with pytest.raises(ValidationError) as exc_info:
                MentorRequestCreate(**data)
            
            errors = exc_info.value.errors()
            assert len(errors) > 0
            assert any("Description can only contain English letters, numbers, spaces, and common punctuation marks" in str(error) for error in errors)

    def test_none_description_allowed(self):
        """Test None description is allowed"""
        data = {
            "student_id": 1,
            "title": "Test Request",
            "description": None
        }
        
        # Should not raise any exception
        MentorRequestCreate(**data)
        MentorRequestUpdate(**data)

    def test_empty_description_allowed(self):
        """Test empty description is allowed"""
        data = {
            "student_id": 1,
            "title": "Test Request",
            "description": ""
        }
        
        # Should not raise any exception
        MentorRequestCreate(**data)
        MentorRequestUpdate(**data)

    def test_mentoring_request_validation(self):
        """Test MentoringRequestCreate and MentoringRequestUpdate validation"""
        # Test valid description
        valid_data = {
            "user_id": 1,
            "title": "Test Request",
            "description": "I want to become a mentor",
            "biography": "I have been a Christian for 10 years"
        }
        
        # Should not raise any exception
        MentoringRequestCreate(**valid_data)
        MentoringRequestUpdate(**valid_data)
        
        # Test invalid description
        invalid_data = {
            "user_id": 1,
            "title": "Test Request",
            "description": "I want to become a mentor (русский текст)",
            "biography": "I have been a Christian for 10 years"
        }
        
        with pytest.raises(ValidationError) as exc_info:
            MentoringRequestCreate(**invalid_data)
        
        errors = exc_info.value.errors()
        assert len(errors) > 0
        assert any("Description can only contain English letters, numbers, spaces, and common punctuation marks" in str(error) for error in errors)

    def test_boundary_cases(self):
        """Test boundary cases for description validation"""
        # Test very long description with only English characters
        long_description = "I need help with my spiritual growth " * 100  # Very long but valid
        data = {
            "student_id": 1,
            "title": "Test Request",
            "description": long_description
        }
        
        # Should not raise any exception
        MentorRequestCreate(**data)
        
        # Test description with mixed valid and invalid characters
        mixed_description = "I need help with my spiritual growth (русский текст)"
        data_mixed = {
            "student_id": 1,
            "title": "Test Request",
            "description": mixed_description
        }
        
        with pytest.raises(ValidationError) as exc_info:
            MentorRequestCreate(**data_mixed)
        
        errors = exc_info.value.errors()
        assert len(errors) > 0
        assert any("Description can only contain English letters, numbers, spaces, and common punctuation marks" in str(error) for error in errors)

    def test_allowed_punctuation_marks(self):
        """Test all allowed punctuation marks pass validation"""
        allowed_punctuation = [
            ".", ",", "!", "?", ";", ":", "'", "\"", "(", ")", "-", "_",
            "@", "#", "$", "%", "&", "*", "+", "=", "<", ">", "/", "\\",
            "[", "]", "{", "}", "|", "~", "`"
        ]
        
        for punctuation in allowed_punctuation:
            description = f"I need help with my spiritual growth{punctuation}"
            data = {
                "student_id": 1,
                "title": "Test Request",
                "description": description
            }
            
            # Should not raise any exception
            MentorRequestCreate(**data)
            MentorRequestUpdate(**data)

    def test_mixed_valid_invalid_content(self):
        """Test descriptions with mixed valid and invalid content"""
        mixed_descriptions = [
            "I need help with my spiritual growth (русский текст)",
            "Looking for guidance in Bible study (עברית)",
            "Need mentorship for prayer life (中文)",
            "Help with understanding God's word (العربية)",
            "Seeking spiritual direction and wisdom (हिन्दी)"
        ]
        
        for description in mixed_descriptions:
            data = {
                "student_id": 1,
                "title": "Test Request",
                "description": description
            }
            
            with pytest.raises(ValidationError) as exc_info:
                MentorRequestCreate(**data)
            
            errors = exc_info.value.errors()
            assert len(errors) > 0
            assert any("Description can only contain English letters, numbers, spaces, and common punctuation marks" in str(error) for error in errors)
