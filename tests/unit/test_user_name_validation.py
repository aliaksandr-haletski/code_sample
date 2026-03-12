"""
Test validation for user name fields - no dots allowed
"""
import pytest
from pydantic import ValidationError
from server.user.schemas.user_schema import BaseUserSchemaWithValidation, UserProfileUpdateSchema


class TestUserNameValidation:
    """Test user name field validation - dots are not allowed"""

    def test_valid_first_name_without_dots(self):
        """Test valid first names without dots pass validation"""
        valid_names = [
            "John",
            "Mary-Jane",
            "O'Connor",
            "Jean-Luc",
            "Anne Marie",
            "José",
            "François"
        ]
        
        for name in valid_names:
            # Ensure total name length doesn't exceed 40 characters
            last_name = "Doe" if len(name) <= 37 else "D"  # Adjust last name length
            data = {
                "email": "test@example.com",
                "first_name": name,
                "last_name": last_name,
                "password": "Password123!"
            }
            
            # Should not raise any exception
            BaseUserSchemaWithValidation(**data)

    def test_valid_last_name_without_dots(self):
        """Test valid last names without dots pass validation"""
        valid_names = [
            "Smith",
            "O'Connor",
            "Van Der Berg",
            "García-López",
            "De La Cruz"
        ]
        
        for name in valid_names:
            # Ensure total name length doesn't exceed 40 characters
            first_name = "John" if len(name) <= 36 else "J"  # Adjust first name length
            data = {
                "email": "test@example.com",
                "first_name": first_name,
                "last_name": name,
                "password": "Password123!"
            }
            
            # Should not raise any exception
            BaseUserSchemaWithValidation(**data)

    def test_invalid_first_name_with_dots(self):
        """Test first names with dots are rejected"""
        invalid_names = [
            "John.",
            "Mary.Jane",
            "Dr. Smith",
            "St. John",
            "Jr. Williams",
            "Sr. Garcia"
        ]
        
        for name in invalid_names:
            data = {
                "email": "test@example.com",
                "first_name": name,
                "last_name": "Doe",
                "password": "Password123!"
            }
            
            with pytest.raises(ValidationError) as exc_info:
                BaseUserSchemaWithValidation(**data)
            
            errors = exc_info.value.errors()
            assert len(errors) > 0
            assert any("Name can only contain letters, spaces, hyphens, and apostrophes" in str(error) for error in errors)

    def test_invalid_last_name_with_dots(self):
        """Test last names with dots are rejected"""
        invalid_names = [
            "Smith.",
            "O'Connor.",
            "Van Der Berg.",
            "Dr. Johnson",
            "St. James"
        ]
        
        for name in invalid_names:
            data = {
                "email": "test@example.com",
                "first_name": "John",
                "last_name": name,
                "password": "Password123!"
            }
            
            with pytest.raises(ValidationError) as exc_info:
                BaseUserSchemaWithValidation(**data)
            
            errors = exc_info.value.errors()
            assert len(errors) > 0
            assert any("Name can only contain letters, spaces, hyphens, and apostrophes" in str(error) for error in errors)

    def test_user_profile_update_validation(self):
        """Test UserProfileUpdateSchema validation for names with dots"""
        # Test first_name with dot
        with pytest.raises(ValidationError) as exc_info:
            UserProfileUpdateSchema(first_name="John.")
        
        errors = exc_info.value.errors()
        assert len(errors) > 0
        assert any("Name can only contain letters, spaces, hyphens, and apostrophes" in str(error) for error in errors)
        
        # Test last_name with dot
        with pytest.raises(ValidationError) as exc_info:
            UserProfileUpdateSchema(last_name="Smith.")
        
        errors = exc_info.value.errors()
        assert len(errors) > 0
        assert any("Name can only contain letters, spaces, hyphens, and apostrophes" in str(error) for error in errors)

    def test_user_profile_update_valid_names(self):
        """Test UserProfileUpdateSchema accepts valid names without dots"""
        valid_data = {
            "first_name": "John",
            "last_name": "O'Connor"
        }
        
        # Should not raise any exception
        UserProfileUpdateSchema(**valid_data)

    def test_boundary_cases(self):
        """Test boundary cases for name validation"""
        # Test names that are exactly at the limit (but within 40 char total limit)
        long_name = "A" * 20  # 20 characters (leaves room for last name)
        data = {
            "email": "test@example.com",
            "first_name": long_name,
            "last_name": "Doe",  # 3 chars, total = 23 chars
            "password": "Password123!"
        }
        
        # Should not raise any exception
        BaseUserSchemaWithValidation(**data)
        
        # Test names that are too long for individual field
        too_long_name = "A" * 51  # 51 characters
        data_long = {
            "email": "test@example.com",
            "first_name": too_long_name,
            "last_name": "Doe",
            "password": "Password123!"
        }
        
        with pytest.raises(ValidationError) as exc_info:
            BaseUserSchemaWithValidation(**data_long)
        
        errors = exc_info.value.errors()
        assert len(errors) > 0
        assert any("Name must not exceed 50 characters" in str(error) for error in errors)
        
        # Test total name length exceeding 40 characters
        data_total_long = {
            "email": "test@example.com",
            "first_name": "A" * 25,  # 25 chars
            "last_name": "B" * 20,   # 20 chars, total = 45 chars
            "password": "Password123!"
        }
        
        with pytest.raises(ValidationError) as exc_info:
            BaseUserSchemaWithValidation(**data_total_long)
        
        errors = exc_info.value.errors()
        assert len(errors) > 0
        assert any("FullName more than 40 sym" in str(error) for error in errors)

    def test_special_characters_allowed(self):
        """Test that special characters other than dots are still allowed"""
        valid_names_with_special_chars = [
            "O'Connor",      # Apostrophe
            "Mary-Jane",     # Hyphen
            "Jean Luc",      # Space
            "José",          # Accented character
            "François"       # Accented character
        ]
        
        for name in valid_names_with_special_chars:
            # Ensure total name length doesn't exceed 40 characters
            last_name = "Doe" if len(name) <= 37 else "D"  # Adjust last name length
            data = {
                "email": "test@example.com",
                "first_name": name,
                "last_name": last_name,
                "password": "Password123!"
            }
            
            # Should not raise any exception
            BaseUserSchemaWithValidation(**data)

    def test_multiple_dots_in_name(self):
        """Test names with multiple dots are rejected"""
        invalid_names = [
            "Dr. John. Smith",
            "St. Mary. Jane",
            "Jr. Williams. III"
        ]
        
        for name in invalid_names:
            data = {
                "email": "test@example.com",
                "first_name": name,
                "last_name": "Doe",
                "password": "Password123!"
            }
            
            with pytest.raises(ValidationError) as exc_info:
                BaseUserSchemaWithValidation(**data)
            
            errors = exc_info.value.errors()
            assert len(errors) > 0
            assert any("Name can only contain letters, spaces, hyphens, and apostrophes" in str(error) for error in errors)

    def test_dots_in_middle_of_name(self):
        """Test dots in the middle of names are rejected"""
        invalid_names = [
            "John.Middle",
            "Mary.Jane.Smith",
            "Jean.Luc.Picard"
        ]
        
        for name in invalid_names:
            data = {
                "email": "test@example.com",
                "first_name": name,
                "last_name": "Doe",
                "password": "Password123!"
            }
            
            with pytest.raises(ValidationError) as exc_info:
                BaseUserSchemaWithValidation(**data)
            
            errors = exc_info.value.errors()
            assert len(errors) > 0
            assert any("Name can only contain letters, spaces, hyphens, and apostrophes" in str(error) for error in errors)
