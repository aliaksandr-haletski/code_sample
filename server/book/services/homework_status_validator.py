from typing import Dict, List
from server.book.enums.book_enums import HomeworkStatusEnum
from server.user.enums.user_enums import UserTypeEnum


class HomeworkStatusTransitionError(Exception):
    """Custom exception for homework status transition errors"""
    def __init__(self, error_info: dict):
        self.error_info = error_info
        super().__init__(error_info)


class HomeworkStatusValidator:
    """Validator for homework status transitions according to business rules"""
    
    # Define allowed status transitions
    ALLOWED_TRANSITIONS: Dict[HomeworkStatusEnum, List[HomeworkStatusEnum]] = {
        HomeworkStatusEnum.assigned: [HomeworkStatusEnum.submitted],
        HomeworkStatusEnum.submitted: [HomeworkStatusEnum.in_progress, HomeworkStatusEnum.completed],
        HomeworkStatusEnum.in_progress: [HomeworkStatusEnum.submitted, HomeworkStatusEnum.completed],
        HomeworkStatusEnum.reviewed: [HomeworkStatusEnum.completed, HomeworkStatusEnum.submitted],
        HomeworkStatusEnum.completed: []  # Final state, no further transitions
    }
    
    @classmethod
    def is_valid_transition(cls, current_status: HomeworkStatusEnum, new_status: HomeworkStatusEnum, user_type: UserTypeEnum = None) -> bool:
        """
        Check if the status transition is valid according to business rules and user role
        
        Args:
            current_status: Current homework status
            new_status: New homework status to transition to
            user_type: Type of user making the transition (admin, mentor, user/student)
            
        Returns:
            bool: True if transition is valid, False otherwise
        """
        if current_status not in cls.ALLOWED_TRANSITIONS:
            return False
        
        # For students (user type), only allow assigned -> submitted and in_progress -> submitted transitions
        if user_type == UserTypeEnum.user:
            return ((current_status == HomeworkStatusEnum.assigned and 
                    new_status == HomeworkStatusEnum.submitted) or
                   (current_status == HomeworkStatusEnum.in_progress and 
                    new_status == HomeworkStatusEnum.submitted))
        
        # For admins and mentors, allow all transitions defined in ALLOWED_TRANSITIONS
        return new_status in cls.ALLOWED_TRANSITIONS[current_status]
    
    @classmethod
    def get_allowed_transitions(cls, current_status: HomeworkStatusEnum, user_type: UserTypeEnum = None) -> List[HomeworkStatusEnum]:
        """
        Get list of allowed status transitions from current status based on user role
        
        Args:
            current_status: Current homework status
            user_type: Type of user making the transition (admin, mentor, user/student)
            
        Returns:
            List[HomeworkStatusEnum]: List of allowed status transitions
        """
        # For students (user type), only allow assigned -> submitted and in_progress -> submitted transitions
        if user_type == UserTypeEnum.user:
            if current_status == HomeworkStatusEnum.assigned:
                return [HomeworkStatusEnum.submitted]
            elif current_status == HomeworkStatusEnum.in_progress:
                return [HomeworkStatusEnum.submitted]
            return []
        
        # For admins and mentors, return all allowed transitions
        return cls.ALLOWED_TRANSITIONS.get(current_status, [])
    
    @classmethod
    def validate_transition(cls, current_status: HomeworkStatusEnum, new_status: HomeworkStatusEnum) -> None:
        """
        Validate status transition and raise ValueError if invalid
        
        Args:
            current_status: Current homework status
            new_status: New homework status to transition to
            
        Raises:
            ValueError: If transition is not allowed
        """
        if not cls.is_valid_transition(current_status, new_status):
            allowed_transitions = cls.get_allowed_transitions(current_status)
            allowed_names = [status.name for status in allowed_transitions]
            
            raise ValueError(
                f"Invalid status transition from '{current_status.name}' to '{new_status.name}'. "
                f"Allowed transitions from '{current_status.name}': {allowed_names}"
            )
    
    @classmethod
    def get_transition_error_info(cls, current_status: HomeworkStatusEnum, new_status: HomeworkStatusEnum, user_type: UserTypeEnum = None) -> dict:
        """
        Get detailed error information for invalid status transition
        
        Args:
            current_status: Current homework status
            new_status: New homework status to transition to
            user_type: Type of user making the transition (admin, mentor, user/student)
            
        Returns:
            dict: Error information with current status, attempted status, and allowed transitions
        """
        allowed_transitions = cls.get_allowed_transitions(current_status, user_type)
        allowed_names = [status.name for status in allowed_transitions]
        
        return {
            "error": "invalid_status_transition",
            "current_status": current_status.name,
            "attempted_status": new_status.name,
            "allowed_transitions": allowed_names,
            "message": f"Cannot transition from '{current_status.name}' to '{new_status.name}'. "
                      f"Allowed transitions from '{current_status.name}': {allowed_names}"
        }
