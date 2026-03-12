import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from server.user.api.v1.endpoints.weekly_surveys import get_weekly_survey
from server.user.enums.user_enums import UserTypeEnum
from server.user.models.user import User, WeeklySurvey


class TestWeeklySurveyMentorAccess:
    """Test cases for mentor access to weekly surveys"""

    @pytest.fixture
    def mock_db(self):
        """Mock database session"""
        return AsyncMock(spec=AsyncSession)

    @pytest.fixture
    def mock_mentor_user(self):
        """Mock mentor user"""
        user = MagicMock(spec=User)
        user.id = 2
        user.type_ = UserTypeEnum.mentor
        user.is_student = False
        return user

    @pytest.fixture
    def mock_weekly_survey(self):
        """Mock weekly survey"""
        survey = MagicMock(spec=WeeklySurvey)
        survey.id = 1
        survey.user_id = 1  # Student's ID
        return survey

    @pytest.mark.asyncio
    async def test_mentor_can_access_student_survey(self, mock_db, mock_mentor_user, mock_weekly_survey):
        """Test that mentor can access their student's weekly survey"""
        user_permissions = {"user": mock_mentor_user}
        survey_id = 1
        student_id = 1  # Student's ID
        
        # Mock the check_weekly_survey_access_and_get_user_id function
        with patch('server.user.api.v1.endpoints.weekly_surveys.check_weekly_survey_access_and_get_user_id') as mock_check_access:
            mock_check_access.return_value = student_id  # Returns student_id for mentor
            
            # Mock the WeeklySurveyService.get_by_id
            with patch('server.user.api.v1.endpoints.weekly_surveys.WeeklySurveyService.get_by_id') as mock_get_by_id:
                mock_get_by_id.return_value = mock_weekly_survey
                
                # Call the endpoint
                result = await get_weekly_survey(
                    survey_id=survey_id,
                    student_id=student_id,
                    db=mock_db,
                    user_permissions=user_permissions
                )
                
                # Verify the result
                assert result == mock_weekly_survey
                
                # Verify that check_weekly_survey_access was called with correct parameters
                mock_check_access.assert_called_once_with(mock_db, user_permissions, student_id)
                
                # Verify that get_by_id was called with correct survey_id
                mock_get_by_id.assert_called_once_with(mock_db, survey_id)

    @pytest.mark.asyncio
    async def test_mentor_cannot_access_other_student_survey(self, mock_db, mock_mentor_user, mock_weekly_survey):
        """Test that mentor cannot access another student's weekly survey"""
        user_permissions = {"user": mock_mentor_user}
        survey_id = 1
        student_id = 1  # Student's ID that mentor is mentoring
        other_student_id = 999  # Another student's ID
        
        # Mock the check_weekly_survey_access_and_get_user_id function to return the student_id that mentor is mentoring
        with patch('server.user.api.v1.endpoints.weekly_surveys.check_weekly_survey_access_and_get_user_id') as mock_check_access:
            mock_check_access.return_value = student_id  # Returns student_id for mentor
            
            # Mock the WeeklySurveyService.get_by_id to return a survey from another student
            with patch('server.user.api.v1.endpoints.weekly_surveys.WeeklySurveyService.get_by_id') as mock_get_by_id:
                mock_weekly_survey.user_id = other_student_id  # Survey belongs to another student
                mock_get_by_id.return_value = mock_weekly_survey
                
                # Call the endpoint - should raise HTTPException
                with pytest.raises(HTTPException) as exc_info:
                    await get_weekly_survey(
                        survey_id=survey_id,
                        student_id=student_id,
                        db=mock_db,
                        user_permissions=user_permissions
                    )
                
                # Verify the exception
                assert exc_info.value.status_code == 403
                assert "Access denied. You don't have access to this survey" in str(exc_info.value.detail)

    @pytest.mark.asyncio
    async def test_mentor_can_access_own_survey_without_student_id(self, mock_db, mock_mentor_user, mock_weekly_survey):
        """Test that mentor can access their own survey without providing student_id"""
        user_permissions = {"user": mock_mentor_user}
        survey_id = 1
        mentor_id = 2  # Mentor's own ID
        
        # Mock the check_weekly_survey_access_and_get_user_id function to return mentor's own ID
        with patch('server.user.api.v1.endpoints.weekly_surveys.check_weekly_survey_access_and_get_user_id') as mock_check_access:
            mock_check_access.return_value = mentor_id  # Returns mentor's own ID
            
            # Mock the WeeklySurveyService.get_by_id to return mentor's own survey
            with patch('server.user.api.v1.endpoints.weekly_surveys.WeeklySurveyService.get_by_id') as mock_get_by_id:
                mock_weekly_survey.user_id = mentor_id  # Survey belongs to mentor
                mock_get_by_id.return_value = mock_weekly_survey
                
                # Call the endpoint - should succeed
                result = await get_weekly_survey(
                    survey_id=survey_id,
                    student_id=None,  # No student_id provided
                    db=mock_db,
                    user_permissions=user_permissions
                )
                
                # Verify the result
                assert result == mock_weekly_survey
                
                # Verify that check_weekly_survey_access_and_get_user_id was called with correct parameters
                mock_check_access.assert_called_once_with(mock_db, user_permissions, None)

    @pytest.mark.asyncio
    async def test_mentor_cannot_access_survey_of_non_mentored_student(self, mock_db, mock_mentor_user):
        """Test that mentor cannot access survey of student they don't mentor"""
        user_permissions = {"user": mock_mentor_user}
        survey_id = 1
        student_id = 999  # Student that mentor doesn't mentor
        
        # Mock the check_weekly_survey_access_and_get_user_id function to raise exception
        with patch('server.user.api.v1.endpoints.weekly_surveys.check_weekly_survey_access_and_get_user_id') as mock_check_access:
            mock_check_access.side_effect = HTTPException(
                status_code=403,
                detail="Access denied. You are not mentoring this student."
            )
            
            # Call the endpoint - should raise HTTPException
            with pytest.raises(HTTPException) as exc_info:
                await get_weekly_survey(
                    survey_id=survey_id,
                    student_id=student_id,
                    db=mock_db,
                    user_permissions=user_permissions
                )
            
            # Verify the exception
            assert exc_info.value.status_code == 403
            assert "Access denied. You are not mentoring this student" in str(exc_info.value.detail)
