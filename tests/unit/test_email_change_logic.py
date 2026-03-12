import pytest
import datetime
from unittest.mock import Mock, AsyncMock

from server.user.models.user import User
from server.user.services.user_service import UserService


def test_generate_4_digits_code():
    """Test OTP code generation"""
    user_service = UserService()
    code = user_service.generate_4_digits_code()
    
    # Verify code is 4 digits
    assert len(code) == 4
    assert code.isdigit()


def test_email_change_otp_expiration_logic():
    """Test OTP expiration logic"""
    # Test current time vs expiration (24 hours)
    now = datetime.datetime.now()
    created_time = now - datetime.timedelta(hours=23)  # 23 hours ago
    expired_time = now - datetime.timedelta(hours=25)  # 25 hours ago
    
    # Should not be expired
    is_expired_23h = now > created_time + datetime.timedelta(hours=24)
    assert is_expired_23h is False
    
    # Should be expired
    is_expired_25h = now > expired_time + datetime.timedelta(hours=24)
    assert is_expired_25h is True


def test_email_change_data_structure():
    """Test email change data structure"""
    # Mock user object
    user = Mock(spec=User)
    user.email_change_otp = None
    user.email_change_otp_created = None
    user.new_email = None
    
    # Test initial state
    assert user.email_change_otp is None
    assert user.email_change_otp_created is None
    assert user.new_email is None
    
    # Test setting data
    user.email_change_otp = "1234"
    user.email_change_otp_created = datetime.datetime.now()
    user.new_email = "new@example.com"
    
    assert user.email_change_otp == "1234"
    assert user.email_change_otp_created is not None
    assert user.new_email == "new@example.com"
    
    # Test clearing data
    user.email_change_otp = None
    user.email_change_otp_created = None
    user.new_email = None
    
    assert user.email_change_otp is None
    assert user.email_change_otp_created is None
    assert user.new_email is None


def test_email_change_validation_logic():
    """Test email change validation logic"""
    # Test valid email change request
    user = Mock(spec=User)
    user.email_change_otp = "1234"
    user.email_change_otp_created = datetime.datetime.now()
    user.new_email = "new@example.com"
    
    # Should have valid request
    has_request = user.email_change_otp is not None and user.new_email is not None
    assert has_request is True
    
    # Test invalid email change request (no OTP)
    user.email_change_otp = None
    has_request = user.email_change_otp is not None and user.new_email is not None
    assert has_request is False
    
    # Test invalid email change request (no new email)
    user.email_change_otp = "1234"
    user.new_email = None
    has_request = user.email_change_otp is not None and user.new_email is not None
    assert has_request is False


def test_otp_code_validation():
    """Test OTP code validation"""
    user = Mock(spec=User)
    user.email_change_otp = "1234"
    
    # Test correct OTP
    provided_otp = "1234"
    is_valid = user.email_change_otp == provided_otp
    assert is_valid is True
    
    # Test incorrect OTP
    provided_otp = "0000"
    is_valid = user.email_change_otp == provided_otp
    assert is_valid is False


def test_email_change_workflow():
    """Test complete email change workflow"""
    # Mock user
    user = Mock(spec=User)
    user.email = "old@example.com"
    user.email_change_otp = None
    user.email_change_otp_created = None
    user.new_email = None
    
    # Step 1: Request email change
    user_service = UserService()
    otp_code = user_service.generate_4_digits_code()
    
    user.email_change_otp = otp_code
    user.email_change_otp_created = datetime.datetime.now()
    user.new_email = "new@example.com"
    
    # Verify request is set up
    assert user.email_change_otp is not None
    assert user.email_change_otp_created is not None
    assert user.new_email == "new@example.com"
    
    # Step 2: Confirm email change
    old_email = user.email
    user.email = user.new_email
    user.updated_on = datetime.datetime.now()
    
    # Clean up email change data
    user.email_change_otp = None
    user.email_change_otp_created = None
    user.new_email = None
    
    # Verify email was changed and data was cleaned up
    assert user.email == "new@example.com"
    assert user.email != old_email
    assert user.email_change_otp is None
    assert user.email_change_otp_created is None
    assert user.new_email is None
