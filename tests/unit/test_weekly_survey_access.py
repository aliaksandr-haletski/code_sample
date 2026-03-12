import pytest
from unittest.mock import AsyncMock, MagicMock
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from server.user.api.v1.endpoints.weekly_surveys import check_weekly_survey_access_and_get_user_id
from server.user.enums.user_enums import UserTypeEnum
from server.user.models.user import User


class TestWeeklySurveyAccess:
    """Test cases for check_weekly_survey_access function"""

    @pytest.fixture
    def mock_db(self):
        """Mock database session"""
        return AsyncMock(spec=AsyncSession)

    @pytest.fixture
    def mock_student_user(self):
        """Mock student user"""
        user = MagicMock(spec=User)
        user.id = 1
        user.type_ = UserTypeEnum.user
        user.is_student = True
        return user

    @pytest.fixture
    def mock_mentor_user(self):
        """Mock mentor user"""
        user = MagicMock(spec=User)
        user.id = 2
        user.type_ = UserTypeEnum.mentor
        user.is_student = False
        return user

    @pytest.fixture
    def mock_admin_user(self):
        """Mock admin user"""
        user = MagicMock(spec=User)
        user.id = 3
        user.type_ = UserTypeEnum.admin
        user.is_student = False
        return user

    @pytest.fixture
    def mock_regular_user(self):
        """Mock regular user (not student, mentor, or admin)"""
        user = MagicMock(spec=User)
        user.id = 4
        user.type_ = UserTypeEnum.user
        user.is_student = False
        return user

    @pytest.mark.asyncio
    async def test_check_weekly_survey_access_no_user(self, mock_db):
        """Test access check when no user is provided"""
        user_permissions = {}
        
        with pytest.raises(HTTPException) as exc_info:
            await check_weekly_survey_access_and_get_user_id(mock_db, user_permissions)
        
        assert exc_info.value.status_code == 401
        assert "User not authenticated" in str(exc_info.value.detail)

    @pytest.mark.asyncio
    async def test_check_weekly_survey_access_student_own_data(self, mock_db, mock_student_user):
        """Test student accessing their own data"""
        user_permissions = {"user": mock_student_user}
        
        result = await check_weekly_survey_access_and_get_user_id(mock_db, user_permissions)
        
        assert result == 1  # student's own ID

    @pytest.mark.asyncio
    async def test_check_weekly_survey_access_student_own_data_with_student_id(self, mock_db, mock_student_user):
        """Test student accessing their own data with student_id parameter"""
        user_permissions = {"user": mock_student_user}
        
        result = await check_weekly_survey_access_and_get_user_id(mock_db, user_permissions, student_id=1)
        
        assert result == 1  # student's own ID

    @pytest.mark.asyncio
    async def test_check_weekly_survey_access_student_other_data(self, mock_db, mock_student_user):
        """Test student trying to access another student's data"""
        user_permissions = {"user": mock_student_user}
        
        with pytest.raises(HTTPException) as exc_info:
            await check_weekly_survey_access_and_get_user_id(mock_db, user_permissions, student_id=999)
        
        assert exc_info.value.status_code == 403
        assert "Access denied. You can only access your own weekly surveys" in str(exc_info.value.detail)

    @pytest.mark.asyncio
    async def test_check_weekly_survey_access_mentor_no_student_id(self, mock_db, mock_mentor_user):
        """Test mentor accessing without student_id parameter - should return mentor's own ID"""
        user_permissions = {"user": mock_mentor_user}
        
        result = await check_weekly_survey_access_and_get_user_id(mock_db, user_permissions)
        
        assert result == 2  # mentor's own ID

    @pytest.mark.asyncio
    async def test_check_weekly_survey_access_mentor_valid_student(self, mock_db, mock_mentor_user):
        """Test mentor accessing valid student's data"""
        user_permissions = {"user": mock_mentor_user}
        
        # Mock the validation function
        import server.user.api.v1.endpoints.weekly_surveys as weekly_surveys_module
        original_validate = weekly_surveys_module.WeeklySurveyService.validate_mentor_student_relationship
        weekly_surveys_module.WeeklySurveyService.validate_mentor_student_relationship = AsyncMock(return_value=True)
        
        try:
            result = await check_weekly_survey_access_and_get_user_id(mock_db, user_permissions, student_id=1)
            assert result == 1  # student's ID
        finally:
            # Restore original function
            weekly_surveys_module.WeeklySurveyService.validate_mentor_student_relationship = original_validate

    @pytest.mark.asyncio
    async def test_check_weekly_survey_access_mentor_invalid_student(self, mock_db, mock_mentor_user):
        """Test mentor trying to access invalid student's data"""
        user_permissions = {"user": mock_mentor_user}
        
        # Mock the validation function to return False
        import server.user.api.v1.endpoints.weekly_surveys as weekly_surveys_module
        original_validate = weekly_surveys_module.WeeklySurveyService.validate_mentor_student_relationship
        weekly_surveys_module.WeeklySurveyService.validate_mentor_student_relationship = AsyncMock(return_value=False)
        
        try:
            with pytest.raises(HTTPException) as exc_info:
                await check_weekly_survey_access_and_get_user_id(mock_db, user_permissions, student_id=999)
            
            assert exc_info.value.status_code == 403
            assert "Access denied. You are not mentoring this student" in str(exc_info.value.detail)
        finally:
            # Restore original function
            weekly_surveys_module.WeeklySurveyService.validate_mentor_student_relationship = original_validate

    @pytest.mark.asyncio
    async def test_check_weekly_survey_access_admin_with_student_id(self, mock_db, mock_admin_user):
        """Test admin accessing specific student's data"""
        user_permissions = {"user": mock_admin_user}
        
        result = await check_weekly_survey_access_and_get_user_id(mock_db, user_permissions, student_id=1)
        
        assert result == 1  # student's ID

    @pytest.mark.asyncio
    async def test_check_weekly_survey_access_admin_without_student_id(self, mock_db, mock_admin_user):
        """Test admin accessing without student_id parameter"""
        user_permissions = {"user": mock_admin_user}
        
        result = await check_weekly_survey_access_and_get_user_id(mock_db, user_permissions)
        
        assert result == 3  # admin's own ID

    @pytest.mark.asyncio
    async def test_check_weekly_survey_access_regular_user(self, mock_db, mock_regular_user):
        """Test regular user (not student, mentor, or admin) access - should return user's own ID"""
        user_permissions = {"user": mock_regular_user}
        
        result = await check_weekly_survey_access_and_get_user_id(mock_db, user_permissions)
        
        assert result == 4  # regular user's own ID

    @pytest.mark.asyncio
    async def test_check_weekly_survey_access_regular_user_with_student_id(self, mock_db, mock_regular_user):
        """Test regular user trying to access with student_id parameter - should return student_id if same as user"""
        user_permissions = {"user": mock_regular_user}
        
        # Test with same student_id as user's own ID
        result = await check_weekly_survey_access_and_get_user_id(mock_db, user_permissions, student_id=4)
        assert result == 4  # regular user's own ID
        
        # Test with different student_id - should raise error
        with pytest.raises(HTTPException) as exc_info:
            await check_weekly_survey_access_and_get_user_id(mock_db, user_permissions, student_id=1)
        
        assert exc_info.value.status_code == 403
        assert "Access denied. You can only access your own weekly surveys" in str(exc_info.value.detail)
