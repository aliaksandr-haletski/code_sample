"""
Test validation for bookmark text length in book_mark_service
"""
import pytest
from server.book.services.book_mark_service import validate_bookmark_text_length


class TestBookmarkTextValidation:
    """Test bookmark text length validation"""

    def test_valid_text_length(self):
        """Test valid text lengths pass validation"""
        # Test exactly 2000 characters (boundary case)
        valid_text_2000 = "a" * 2000
        valid_data = {"text": valid_text_2000}
        
        # Should not raise any exception
        validate_bookmark_text_length(valid_data)

    def test_valid_text_short(self):
        """Test short text passes validation"""
        valid_data = {"text": "Short note"}
        
        # Should not raise any exception
        validate_bookmark_text_length(valid_data)

    def test_valid_text_empty(self):
        """Test empty text passes validation"""
        valid_data = {"text": ""}
        
        # Should not raise any exception
        validate_bookmark_text_length(valid_data)

    def test_invalid_text_too_long(self):
        """Test validation fails for text longer than 2000 characters"""
        # Test 2001 characters (boundary case + 1)
        invalid_text_2001 = "a" * 2001
        invalid_data = {"text": invalid_text_2001}
        
        with pytest.raises(ValueError) as exc_info:
            validate_bookmark_text_length(invalid_data)
        
        assert "Text must not exceed 2000 characters" in str(exc_info.value)
        assert "Current length: 2001" in str(exc_info.value)

    def test_invalid_text_very_long(self):
        """Test validation fails for very long text"""
        # Test 5000 characters
        invalid_text_5000 = "a" * 5000
        invalid_data = {"text": invalid_text_5000}
        
        with pytest.raises(ValueError) as exc_info:
            validate_bookmark_text_length(invalid_data)
        
        assert "Text must not exceed 2000 characters" in str(exc_info.value)
        assert "Current length: 5000" in str(exc_info.value)

    def test_invalid_text_non_string(self):
        """Test validation fails for non-string text"""
        invalid_data = {"text": 123}
        
        with pytest.raises(ValueError) as exc_info:
            validate_bookmark_text_length(invalid_data)
        
        assert "Text must be a string" in str(exc_info.value)

    def test_invalid_text_list(self):
        """Test validation fails for list text"""
        invalid_data = {"text": ["note1", "note2"]}
        
        with pytest.raises(ValueError) as exc_info:
            validate_bookmark_text_length(invalid_data)
        
        assert "Text must be a string" in str(exc_info.value)

    def test_none_text_allowed(self):
        """Test None text is allowed (will be handled by other validation)"""
        data_with_none = {"text": None}
        
        # Should not raise any exception (None is allowed)
        validate_bookmark_text_length(data_with_none)

    def test_empty_data(self):
        """Test validation with empty data"""
        empty_data = {}
        
        # Should not raise any exception
        validate_bookmark_text_length(empty_data)

    def test_boundary_cases(self):
        """Test boundary cases around 2000 character limit"""
        # Test 1999 characters (just under limit)
        text_1999 = "a" * 1999
        valid_data_1999 = {"text": text_1999}
        validate_bookmark_text_length(valid_data_1999)  # Should pass
        
        # Test 2000 characters (exactly at limit)
        text_2000 = "a" * 2000
        valid_data_2000 = {"text": text_2000}
        validate_bookmark_text_length(valid_data_2000)  # Should pass
        
        # Test 2001 characters (just over limit)
        text_2001 = "a" * 2001
        invalid_data_2001 = {"text": text_2001}
        
        with pytest.raises(ValueError) as exc_info:
            validate_bookmark_text_length(invalid_data_2001)
        
        assert "Text must not exceed 2000 characters" in str(exc_info.value)
        assert "Current length: 2001" in str(exc_info.value)

    def test_unicode_characters(self):
        """Test validation with unicode characters"""
        # Test with unicode characters (each counts as 1 character)
        unicode_text = "Привет мир! " * 200  # Should be around 2400 characters
        invalid_data = {"text": unicode_text}
        
        with pytest.raises(ValueError) as exc_info:
            validate_bookmark_text_length(invalid_data)
        
        assert "Text must not exceed 2000 characters" in str(exc_info.value)

    def test_mixed_content(self):
        """Test validation with mixed content (letters, numbers, symbols)"""
        # Create text with mixed content that's exactly 2000 characters
        mixed_text = "a1b2c3d4e5f6g7h8i9j0" * 100  # 20 chars * 100 = 2000 chars
        valid_data = {"text": mixed_text}
        validate_bookmark_text_length(valid_data)  # Should pass
        
        # Test with mixed content that's 2001 characters
        mixed_text_long = mixed_text + "x"  # 2001 characters
        invalid_data = {"text": mixed_text_long}
        
        with pytest.raises(ValueError) as exc_info:
            validate_bookmark_text_length(invalid_data)
        
        assert "Text must not exceed 2000 characters" in str(exc_info.value)
        assert "Current length: 2001" in str(exc_info.value)
