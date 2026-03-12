import pytest
from pydantic import ValidationError

from server.user.schemas.user_schema import EmailChangeRequest, EmailChangeConfirm


def test_email_change_request_valid():
    """Test valid email change request"""
    request = EmailChangeRequest(
        new_email="new@example.com",
        password="TestPassword123!"
    )
    
    assert request.new_email == "new@example.com"
    assert request.password == "TestPassword123!"


def test_email_change_request_invalid_email():
    """Test invalid email in request"""
    with pytest.raises(ValidationError) as exc_info:
        EmailChangeRequest(
            new_email="invalid-email",
            password="TestPassword123!"
        )
    
    assert "Email does not satisfy requirements" in str(exc_info.value)


def test_email_change_request_email_too_long():
    """Test email too long"""
    long_email = "a" * 250 + "@example.com"  # Over 256 characters
    
    with pytest.raises(ValidationError) as exc_info:
        EmailChangeRequest(
            new_email=long_email,
            password="TestPassword123!"
        )
    
    assert "Max length of email is 256" in str(exc_info.value)


def test_email_change_request_email_too_short():
    """Test email too short"""
    with pytest.raises(ValidationError) as exc_info:
        EmailChangeRequest(
            new_email="a@b",
            password="TestPassword123!"
        )
    
    # The regex validation happens first, so we get the regex error
    assert "Email does not satisfy requirements" in str(exc_info.value)


def test_email_change_confirm_valid():
    """Test valid email change confirmation"""
    confirm = EmailChangeConfirm(
        otp_code="1234567890"  # 10 characters
    )
    
    assert confirm.otp_code == "1234567890"


def test_email_change_confirm_otp_too_short():
    """Test OTP code too short"""
    with pytest.raises(ValidationError) as exc_info:
        EmailChangeConfirm(
            otp_code="123"  # Less than 4 characters
        )
    
    assert "OTP code must be at least 4 characters long" in str(exc_info.value)


def test_email_change_confirm_otp_empty():
    """Test empty OTP code"""
    with pytest.raises(ValidationError) as exc_info:
        EmailChangeConfirm(
            otp_code=""
        )
    
    assert "OTP code must be at least 4 characters long" in str(exc_info.value)


def test_email_change_confirm_otp_none():
    """Test None OTP code"""
    with pytest.raises(ValidationError) as exc_info:
        EmailChangeConfirm(
            otp_code=None
        )
    
    assert "Input should be a valid string" in str(exc_info.value)
