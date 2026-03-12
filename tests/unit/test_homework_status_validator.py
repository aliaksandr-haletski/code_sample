import pytest
from server.book.services.homework_status_validator import HomeworkStatusValidator, HomeworkStatusTransitionError
from server.book.enums.book_enums import HomeworkStatusEnum
from server.user.enums.user_enums import UserTypeEnum


class TestHomeworkStatusValidator:
    """Test cases for homework status transition validation"""
    
    def test_valid_transitions_from_assigned(self):
        """Test valid transitions from assigned status"""
        # assigned -> submitted (valid)
        assert HomeworkStatusValidator.is_valid_transition(
            HomeworkStatusEnum.assigned, 
            HomeworkStatusEnum.submitted
        ) is True
        
        # assigned -> in_progress (invalid)
        assert HomeworkStatusValidator.is_valid_transition(
            HomeworkStatusEnum.assigned, 
            HomeworkStatusEnum.in_progress
        ) is False
        
        # assigned -> completed (invalid)
        assert HomeworkStatusValidator.is_valid_transition(
            HomeworkStatusEnum.assigned, 
            HomeworkStatusEnum.completed
        ) is False
    
    def test_valid_transitions_from_submitted(self):
        """Test valid transitions from submitted status"""
        # submitted -> in_progress (valid)
        assert HomeworkStatusValidator.is_valid_transition(
            HomeworkStatusEnum.submitted, 
            HomeworkStatusEnum.in_progress
        ) is True
        
        # submitted -> completed (valid)
        assert HomeworkStatusValidator.is_valid_transition(
            HomeworkStatusEnum.submitted, 
            HomeworkStatusEnum.completed
        ) is True
        
        # submitted -> assigned (invalid)
        assert HomeworkStatusValidator.is_valid_transition(
            HomeworkStatusEnum.submitted, 
            HomeworkStatusEnum.assigned
        ) is False
    
    def test_valid_transitions_from_in_progress(self):
        """Test valid transitions from in_progress status"""
        # in_progress -> submitted (valid)
        assert HomeworkStatusValidator.is_valid_transition(
            HomeworkStatusEnum.in_progress, 
            HomeworkStatusEnum.submitted
        ) is True
        
        # in_progress -> completed (valid)
        assert HomeworkStatusValidator.is_valid_transition(
            HomeworkStatusEnum.in_progress, 
            HomeworkStatusEnum.completed
        ) is True
        
        # in_progress -> assigned (invalid)
        assert HomeworkStatusValidator.is_valid_transition(
            HomeworkStatusEnum.in_progress, 
            HomeworkStatusEnum.assigned
        ) is False
    
    def test_valid_transitions_from_reviewed(self):
        """Test valid transitions from reviewed status"""
        # reviewed -> completed (valid)
        assert HomeworkStatusValidator.is_valid_transition(
            HomeworkStatusEnum.reviewed, 
            HomeworkStatusEnum.completed
        ) is True
        
        # reviewed -> submitted (valid)
        assert HomeworkStatusValidator.is_valid_transition(
            HomeworkStatusEnum.reviewed, 
            HomeworkStatusEnum.submitted
        ) is True
        
        # reviewed -> assigned (invalid)
        assert HomeworkStatusValidator.is_valid_transition(
            HomeworkStatusEnum.reviewed, 
            HomeworkStatusEnum.assigned
        ) is False
    
    def test_no_transitions_from_completed(self):
        """Test that completed status is final and allows no transitions"""
        # completed -> any status (invalid)
        for status in HomeworkStatusEnum:
            if status != HomeworkStatusEnum.completed:
                assert HomeworkStatusValidator.is_valid_transition(
                    HomeworkStatusEnum.completed, 
                    status
                ) is False
    
    def test_get_allowed_transitions(self):
        """Test getting allowed transitions for each status"""
        # Test assigned status
        allowed_from_assigned = HomeworkStatusValidator.get_allowed_transitions(HomeworkStatusEnum.assigned)
        assert len(allowed_from_assigned) == 1
        assert HomeworkStatusEnum.submitted in allowed_from_assigned
        
        # Test submitted status
        allowed_from_submitted = HomeworkStatusValidator.get_allowed_transitions(HomeworkStatusEnum.submitted)
        assert len(allowed_from_submitted) == 2
        assert HomeworkStatusEnum.in_progress in allowed_from_submitted
        assert HomeworkStatusEnum.completed in allowed_from_submitted
        
        # Test in_progress status
        allowed_from_in_progress = HomeworkStatusValidator.get_allowed_transitions(HomeworkStatusEnum.in_progress)
        assert len(allowed_from_in_progress) == 2
        assert HomeworkStatusEnum.submitted in allowed_from_in_progress
        assert HomeworkStatusEnum.completed in allowed_from_in_progress
        
        # Test reviewed status
        allowed_from_reviewed = HomeworkStatusValidator.get_allowed_transitions(HomeworkStatusEnum.reviewed)
        assert len(allowed_from_reviewed) == 2
        assert HomeworkStatusEnum.completed in allowed_from_reviewed
        assert HomeworkStatusEnum.submitted in allowed_from_reviewed
        
        # Test completed status
        allowed_from_completed = HomeworkStatusValidator.get_allowed_transitions(HomeworkStatusEnum.completed)
        assert len(allowed_from_completed) == 0
    
    def test_validate_transition_success(self):
        """Test successful validation of valid transitions"""
        # These should not raise any exceptions
        HomeworkStatusValidator.validate_transition(
            HomeworkStatusEnum.assigned, 
            HomeworkStatusEnum.submitted
        )
        
        HomeworkStatusValidator.validate_transition(
            HomeworkStatusEnum.submitted, 
            HomeworkStatusEnum.completed
        )
        
        HomeworkStatusValidator.validate_transition(
            HomeworkStatusEnum.in_progress, 
            HomeworkStatusEnum.submitted
        )
    
    def test_validate_transition_failure(self):
        """Test validation failure for invalid transitions"""
        # Test invalid transition from assigned
        with pytest.raises(ValueError, match="Invalid status transition from 'assigned' to 'completed'"):
            HomeworkStatusValidator.validate_transition(
                HomeworkStatusEnum.assigned, 
                HomeworkStatusEnum.completed
            )
        
        # Test invalid transition from completed (final state)
        with pytest.raises(ValueError, match="Invalid status transition from 'completed' to 'submitted'"):
            HomeworkStatusValidator.validate_transition(
                HomeworkStatusEnum.completed, 
                HomeworkStatusEnum.submitted
            )
        
        # Test invalid transition from submitted
        with pytest.raises(ValueError, match="Invalid status transition from 'submitted' to 'assigned'"):
            HomeworkStatusValidator.validate_transition(
                HomeworkStatusEnum.submitted, 
                HomeworkStatusEnum.assigned
            )
    
    def test_homework_status_transition_error(self):
        """Test custom exception for status transitions"""
        # Test that our custom exception is raised with proper error info
        error_info = HomeworkStatusValidator.get_transition_error_info(
            HomeworkStatusEnum.assigned,
            HomeworkStatusEnum.completed
        )
        
        exception = HomeworkStatusTransitionError(error_info)
        assert exception.error_info == error_info
        assert exception.error_info["error"] == "invalid_status_transition"
        assert exception.error_info["current_status"] == "assigned"
        assert exception.error_info["attempted_status"] == "completed"
    
    def test_get_transition_error_info(self):
        """Test getting detailed error information for invalid transitions"""
        # Test error info for invalid transition from assigned to completed
        error_info = HomeworkStatusValidator.get_transition_error_info(
            HomeworkStatusEnum.assigned,
            HomeworkStatusEnum.completed
        )
        
        assert error_info["error"] == "invalid_status_transition"
        assert error_info["current_status"] == "assigned"
        assert error_info["attempted_status"] == "completed"
        assert error_info["allowed_transitions"] == ["submitted"]
        assert "Cannot transition from 'assigned' to 'completed'" in error_info["message"]
        
        # Test error info for invalid transition from completed to submitted
        error_info = HomeworkStatusValidator.get_transition_error_info(
            HomeworkStatusEnum.completed,
            HomeworkStatusEnum.submitted
        )
        
        assert error_info["error"] == "invalid_status_transition"
        assert error_info["current_status"] == "completed"
        assert error_info["attempted_status"] == "submitted"
        assert error_info["allowed_transitions"] == []
        assert "Cannot transition from 'completed' to 'submitted'" in error_info["message"]
        
        # Test error info for invalid transition from submitted to in_progress
        error_info = HomeworkStatusValidator.get_transition_error_info(
            HomeworkStatusEnum.submitted,
            HomeworkStatusEnum.in_progress
        )
        
        assert error_info["error"] == "invalid_status_transition"
        assert error_info["current_status"] == "submitted"
        assert error_info["attempted_status"] == "in_progress"
        assert "in_progress" in error_info["allowed_transitions"]
        assert "completed" in error_info["allowed_transitions"]
        assert len(error_info["allowed_transitions"]) == 2
    
    def test_student_transitions(self):
        """Test that students can only transition to submitted from assigned and in_progress"""
        # Student can transition from assigned to submitted
        assert HomeworkStatusValidator.is_valid_transition(
            HomeworkStatusEnum.assigned,
            HomeworkStatusEnum.submitted,
            UserTypeEnum.user
        ) is True
        
        # Student can transition from in_progress to submitted
        assert HomeworkStatusValidator.is_valid_transition(
            HomeworkStatusEnum.in_progress,
            HomeworkStatusEnum.submitted,
            UserTypeEnum.user
        ) is True
        
        # Student cannot transition from assigned to completed
        assert HomeworkStatusValidator.is_valid_transition(
            HomeworkStatusEnum.assigned,
            HomeworkStatusEnum.completed,
            UserTypeEnum.user
        ) is False
        
        # Student cannot transition from submitted to in_progress
        assert HomeworkStatusValidator.is_valid_transition(
            HomeworkStatusEnum.submitted,
            HomeworkStatusEnum.in_progress,
            UserTypeEnum.user
        ) is False
        
        # Student cannot transition from submitted to completed
        assert HomeworkStatusValidator.is_valid_transition(
            HomeworkStatusEnum.submitted,
            HomeworkStatusEnum.completed,
            UserTypeEnum.user
        ) is False
    
    def test_student_allowed_transitions(self):
        """Test allowed transitions for students"""
        # Student can transition from assigned to submitted
        allowed_from_assigned = HomeworkStatusValidator.get_allowed_transitions(
            HomeworkStatusEnum.assigned, 
            UserTypeEnum.user
        )
        assert len(allowed_from_assigned) == 1
        assert HomeworkStatusEnum.submitted in allowed_from_assigned
        
        # Student can transition from in_progress to submitted
        allowed_from_in_progress = HomeworkStatusValidator.get_allowed_transitions(
            HomeworkStatusEnum.in_progress, 
            UserTypeEnum.user
        )
        assert len(allowed_from_in_progress) == 1
        assert HomeworkStatusEnum.submitted in allowed_from_in_progress
        
        # Student cannot transition from submitted
        allowed_from_submitted = HomeworkStatusValidator.get_allowed_transitions(
            HomeworkStatusEnum.submitted, 
            UserTypeEnum.user
        )
        assert len(allowed_from_submitted) == 0
    
    def test_mentor_admin_transitions(self):
        """Test that mentors and admins can do all transitions"""
        # Mentor can transition from assigned to submitted
        assert HomeworkStatusValidator.is_valid_transition(
            HomeworkStatusEnum.assigned,
            HomeworkStatusEnum.submitted,
            UserTypeEnum.mentor
        ) is True
        
        # Mentor can transition from assigned to completed (if allowed by business rules)
        assert HomeworkStatusValidator.is_valid_transition(
            HomeworkStatusEnum.assigned,
            HomeworkStatusEnum.completed,
            UserTypeEnum.mentor
        ) is False  # This should still be false due to business rules
        
        # Mentor can transition from submitted to in_progress
        assert HomeworkStatusValidator.is_valid_transition(
            HomeworkStatusEnum.submitted,
            HomeworkStatusEnum.in_progress,
            UserTypeEnum.mentor
        ) is True
        
        # Admin can transition from submitted to completed
        assert HomeworkStatusValidator.is_valid_transition(
            HomeworkStatusEnum.submitted,
            HomeworkStatusEnum.completed,
            UserTypeEnum.admin
        ) is True
