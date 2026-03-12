import logging
from typing import Dict, List, Union

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, join
from sqlalchemy.orm import selectinload
from fastapi_pagination import Page, add_pagination, paginate
from fastapi_pagination.utils import disable_installed_extensions_check

disable_installed_extensions_check()

from server.core.enums.token_enum import TokenEnum
from server.core.postgres.setup_db import get_session
from server.user.mixins.user import UserCRUD
from server.user.models.user import User, StudentMentor
from server.user.schemas.status_schema import StatusSchema
from server.user.services.user_session_service import UserSessionService
from server.user.schemas.user_schema import (
    ChangePasswordSchema,
    EmailChangeConfirm,
    EmailChangeConfirmResponse,
    EmailChangeRequest,
    EmailChangeResponse,
    LoginTokens,
    MentorParticipationSchema,
    MentoringParticipationSchema,
    NotificationToken,
    OPTCodeScheme,
    RefreshTokenScheme,
    UserCheckRecoveryCodeSchema,
    UserLoginSchema,
    UserPasswordScheme,
    UserProfileSchema,
    UserProfileUpdateSchema,
    UserProfileWithRequestDateSchema,
    UserRecoveryPasswordSchema,
    UserRegistrationSchema,
    UserResetPasswordSchema,
    UserUpdateScheme,
)
from server.user.services.jwt_auth_service import jwt_auth
from server.user.services.user_service import UserService
from server.user.enums.user_enums import UserTypeEnum
from fastapi import HTTPException

logger = logging.getLogger()


router = APIRouter()


@router.get("/{user_id}", response_model=UserProfileSchema)
async def get_user_details(
    user_id: int,
    db: AsyncSession = Depends(get_session),
    user_permissions=Depends(jwt_auth)
):
    """Get user details by ID - mentors and admins can access any user, students can access their mentor"""
    current_user = user_permissions.get("user")
    
    # Load user with relationships for is_student property
    user = await UserCRUD.get_user_by_pk_with_relationships(user_id, db)
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Check access permissions
    # Mentors and admins can access any user
    # Students can only access their own profile or their mentor's profile
    if current_user.type_.value == UserTypeEnum.user.value:
        # Student can access their own profile
        if user.id == current_user.id:
            return user
        
        # Student can access their mentor's profile
        # Load current user's relationships to check mentor access
        current_user_with_relationships = await UserCRUD.get_user_by_pk_with_relationships(current_user.id, db)
        mentor_ids = [m.id for m in current_user_with_relationships.active_mentors]
        
        if user.id not in mentor_ids:
            raise HTTPException(status_code=403, detail="Access denied")
    
    return user


@router.post("/sign-up/", response_model=LoginTokens)
async def sign_up(
    sing_up_data: UserRegistrationSchema, session: AsyncSession = Depends(get_session)
):
    # Ensure that only user type can be set during registration
    if sing_up_data.type_ and sing_up_data.type_.value != UserTypeEnum.user.value:
        raise HTTPException(
            status_code=400,
            detail="Only 'user' type is allowed during registration"
        )
    
    return await UserService().sing_up(sing_up_data, session)


@router.post("/login/", response_model=LoginTokens)
async def login(
    login_form: UserLoginSchema, session: AsyncSession = Depends(get_session)
):
    return await UserService().user_login(
        login_form.email, login_form.password, session
    )


@router.post("/refresh/", response_model=LoginTokens)
async def refresh(
    refresh_form: RefreshTokenScheme, session: AsyncSession = Depends(get_session)
):
    return await UserService.refresh_user_token(refresh_form.token, session)


@router.get("/profile/", response_model=UserProfileSchema)
async def user_profile(
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth),
    session: AsyncSession = Depends(get_session),
):
    """Get current user profile with computed fields like is_student"""
    current_user = user_permissions.get("user")
    
    # Update user session activity (keep-alive)
    await UserSessionService.keep_alive(
        db=session,
        user_id=current_user.id
    )
    
    # Load user with mentor relationships to compute is_student
    user_with_relationships = await UserCRUD.get_user_by_pk_with_relationships(
        current_user.id, session
    )
    
    return user_with_relationships


@router.post("/request-email-change/", response_model=EmailChangeResponse)
async def request_email_change(
    request: EmailChangeRequest,
    session: AsyncSession = Depends(get_session),
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth)
):
    """
    Request email change with password verification.
    Sends confirmation email to new email address.
    """
    current_user = user_permissions.get("user")
    user_service = UserService()
    return await user_service.request_email_change(
        user=current_user,
        new_email=request.new_email,
        password=request.password,
        session=session
    )


@router.post("/confirm-email-change/", response_model=EmailChangeConfirmResponse)
async def confirm_email_change(
    request: EmailChangeConfirm,
    session: AsyncSession = Depends(get_session),
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth)
):
    """
    Confirm email change with OTP code.
    Updates user's email to the new one.
    """
    current_user = user_permissions.get("user")
    user_service = UserService()
    return await user_service.confirm_email_change(
        user=current_user,
        otp_code=request.otp_code,
        session=session
    )


@router.post("/verify/", response_model=UserProfileSchema)
async def user_verify(
    otp_code: OPTCodeScheme,
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth),
    session: AsyncSession = Depends(get_session),
):
    return await UserService().verify_otp_code(
        user=user_permissions.get("user"), session=session, otp_code=otp_code
    )


@router.get("/send-otp-code/", response_model=StatusSchema)
async def send_otp_code(
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth),
    session: AsyncSession = Depends(get_session),
):
    return await UserService().send_new_otp_code(
        user=user_permissions.get("user"),
        session=session,
    )


@router.post("/send-recovery-code/", response_model=StatusSchema)
async def send_recovery_code(
    recovery_data: UserRecoveryPasswordSchema,
    session: AsyncSession = Depends(get_session),
):
    return await UserService().send_recovery_message(
        recovery_data=recovery_data,
        session=session,
    )


@router.post("/check-recovery-code/", response_model=StatusSchema)
async def check_recovery_code(
    check_recovery_code_data: UserCheckRecoveryCodeSchema,
    session: AsyncSession = Depends(get_session),
):
    return await UserService().check_recovery_code(
        check_recovery_code_data=check_recovery_code_data,
        session=session,
    )


@router.post("/password-reset/", response_model=LoginTokens)
async def reset_password(
    reset_password_data: UserResetPasswordSchema,
    session: AsyncSession = Depends(get_session),
):
    return await UserService().reset_password(
        reset_password_data=reset_password_data,
        session=session,
    )


@router.post("/send-change-data-otp-code/", response_model=StatusSchema)
async def send_change_data_otp_code(
    input_data: UserPasswordScheme,
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth),
    session: AsyncSession = Depends(get_session),
):
    return await UserService().send_data_change_opt(
        user=user_permissions.get("user"),
        session=session,
        input_data=input_data,
    )


@router.patch("/edit-account/", response_model=UserProfileSchema)
async def edit_account_info(
    input_data: UserProfileUpdateSchema,
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth),
    session: AsyncSession = Depends(get_session),
):
    """
    Update user profile information
    
    Allows updating:
    - first_name (optional)
    - last_name (optional) 
    - phone (optional)
    
    All fields are optional. Only provided fields will be updated.
    """
    user = user_permissions.get("user")
    
    # Update user profile
    updated_user = await UserService().edit_profile(
        session=session, user_data=input_data, user=user
    )
    
    # Return user with loaded relationships for computed fields
    user_with_relationships = await UserCRUD.get_user_by_pk_with_relationships(
        updated_user.id, session
    )
    
    return user_with_relationships


@router.delete("/delete-account/", status_code=204)
async def delete_account(
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth),
    session: AsyncSession = Depends(get_session),
):
    return await UserCRUD.delete(
        pk=getattr(user_permissions.get("user"), "id", None), session=session
    )


@router.delete("/{user_id}", status_code=204)
async def delete_user(
    user_id: int,
    session: AsyncSession = Depends(get_session),
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth),
):
    """Delete a user (admin only)"""
    current_user = user_permissions.get("user")
    
    # Only admins can delete users
    if current_user.type_ != UserTypeEnum.admin:
        raise HTTPException(status_code=403, detail="Only administrators can delete users")
    
    # Delete user (cascade will handle related records)
    await UserService.delete_user(session, user_id)
    
    return None


@router.post("/register-firebase-token", response_model=StatusSchema)
async def register_firebase_token(
    input_data: NotificationToken,
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth),
    session: AsyncSession = Depends(get_session),
):
    return await UserService().register_notification_token(
        session, input_data, user_permissions.get("user"), TokenEnum.firebase_token
    )


@router.post("register-apns-token", response_model=StatusSchema)
async def register_apns_token(
    input_data: NotificationToken,
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth),
    session: AsyncSession = Depends(get_session),
):
    return await UserService().register_notification_token(
        session, input_data, user_permissions.get("user"), TokenEnum.apns_token
    )


@router.patch("/{user_id}/assign-mentor/", response_model=UserProfileSchema)
async def assign_mentor(
    user_id: int,
    mentor_id: int,
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth),
    session: AsyncSession = Depends(get_session),
):
    """Assign mentor to user (admin only)"""
    current_user = user_permissions.get("user")
    
    # Only admins can assign mentors
    if current_user.type_ != UserTypeEnum.admin:
        raise HTTPException(
            status_code=403,
            detail="Only administrators can assign mentors"
        )
    
    # Get target user
    target_user = await UserCRUD.get_user_by_pk(user_id, session)
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Check if mentor exists
    mentor = await UserCRUD.get_user_by_pk(mentor_id, session)
    if not mentor:
        raise HTTPException(status_code=404, detail="Mentor not found")
    
    # Create or update StudentMentor relationship
    # Check if relationship already exists
    existing_relationship = await session.execute(
        select(StudentMentor)
        .where(StudentMentor.student_id == user_id)
        .where(StudentMentor.mentor_id == mentor_id)
    )
    relationship = existing_relationship.scalar_one_or_none()
    
    if relationship:
        # Update existing relationship
        relationship.is_active = True
    else:
        # Create new relationship
        relationship = StudentMentor(
            student_id=user_id,
            mentor_id=mentor_id,
            is_active=True
        )
        session.add(relationship)
    
    await session.commit()
    await session.refresh(target_user)
    
    return target_user


@router.patch("/mentor-participation/", response_model=UserProfileSchema)
async def update_mentor_participation(
    participation_data: MentorParticipationSchema,
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth),
    session: AsyncSession = Depends(get_session),
):
    """Update user's mentor program participation status"""
    current_user = user_permissions.get("user")
    
    # Log field change
    old_value = current_user.is_open_to_be_mentor
    new_value = participation_data.is_open_to_be_mentor
    if old_value != new_value:
        logger.info(f"USER_FIELD_CHANGE: user_id={current_user.id}, field=is_open_to_be_mentor, old_value={old_value}, new_value={new_value}")
    
    # Update the user's mentor participation status
    current_user.is_open_to_be_mentor = participation_data.is_open_to_be_mentor
    await session.commit()
    await session.refresh(current_user)
    
    return current_user


@router.patch("/mentoring-participation/", response_model=UserProfileSchema)
async def update_mentoring_participation(
    participation_data: MentoringParticipationSchema,
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth),
    session: AsyncSession = Depends(get_session),
):
    """Update user's mentoring participation status (wanting to be a student)"""
    current_user = user_permissions.get("user")
    
    # Log field change
    old_value = current_user.is_open_to_mentorship
    new_value = participation_data.is_open_to_mentorship
    if old_value != new_value:
        logger.info(f"USER_FIELD_CHANGE: user_id={current_user.id}, field=is_open_to_mentorship, old_value={old_value}, new_value={new_value}")
    
    # Update the user's mentoring participation status
    current_user.is_open_to_mentorship = participation_data.is_open_to_mentorship
    await session.commit()
    await session.refresh(current_user)
    
    return current_user


@router.get("/", response_model=Page[UserProfileSchema])
async def get_users(
    is_open_to_mentorship: bool = None,
    is_open_to_be_mentor: bool = None,
    ids: str = Query(None, description="Filter users by comma-separated list of IDs (e.g., '1,2,3,4')"),
    type_: UserTypeEnum = Query(None, description="Filter users by type (user, admin, mentor, student, manager)"),
    session: AsyncSession = Depends(get_session),
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth),
):
    """Get list of users with optional filters"""
    from sqlalchemy import select, and_
    from sqlalchemy.orm import selectinload
    
    # Parse ids string to list of integers
    ids_list = None
    if ids:
        try:
            ids_list = [int(id_str.strip()) for id_str in ids.split(',') if id_str.strip()]
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid IDs format. Use comma-separated integers (e.g., '1,2,3,4')")
    
    # Build query with relationships loaded
    query = select(User).options(
        selectinload(User.mentor_relationships),
        selectinload(User.mentor_requests)
    )
    
    # Apply filters
    conditions = []
    
    if is_open_to_mentorship is not None:
        conditions.append(User.is_open_to_mentorship == is_open_to_mentorship)
    
    if is_open_to_be_mentor is not None:
        conditions.append(User.is_open_to_be_mentor == is_open_to_be_mentor)
    
    if ids_list is not None:
        conditions.append(User.id.in_(ids_list))
    
    if type_ is not None:
        conditions.append(User.type_ == type_)
    
    if conditions:
        query = query.where(and_(*conditions))
    
    # Execute query
    result = await session.execute(query)
    users = result.scalars().all()
    
    # Mark relationships as loaded for show_mentor_request_message property
    for user in users:
        user._mentor_relationships_loaded = True
        user._mentor_requests_loaded = True
    
    return paginate(users)


@router.get("/potential-students/", response_model=Page[UserProfileWithRequestDateSchema])
async def get_potential_students(
    session: AsyncSession = Depends(get_session),
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth),
):
    """Get list of users who have pending mentor requests (mentors and admins only)"""
    current_user = user_permissions.get("user")
    
    if not current_user:
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )
    
    # Only mentors and admins can access this endpoint
    if current_user.type_ not in [UserTypeEnum.mentor, UserTypeEnum.admin]:
        raise HTTPException(
            status_code=403,
            detail="Only mentors and administrators can access potential students list"
        )
    
    from server.user.models.user import MentorRequest
    from server.user.enums.user_enums import MentorRequestStatusEnum
    from sqlalchemy import func
    
    # Build base query conditions
    base_conditions = [
        MentorRequest.status == MentorRequestStatusEnum.pending,
        MentorRequest.student_id != current_user.id
    ]
    
    # For mentors, only show unassigned requests (where mentor_id is None)
    if current_user.type_ == UserTypeEnum.mentor:
        base_conditions.append(MentorRequest.mentor_id.is_(None))
    
    # Get users with their earliest pending request date
    query = (
        select(
            User,
            func.min(MentorRequest.created_at).label('request_date')
        )
        .options(
            selectinload(User.mentor_relationships),
            selectinload(User.mentor_requests)
        )
        .join(MentorRequest, User.id == MentorRequest.student_id)
        .where(*base_conditions)
        .group_by(User.id)
    )
    
    result = await session.execute(query)
    rows = result.all()
    
    # Build response with request_date
    potential_students_with_date = []
    for user, request_date in rows:
        # Mark relationships as loaded for show_mentor_request_message property
        user._mentor_relationships_loaded = True
        user._mentor_requests_loaded = True
        
        # Create dict with user data and request_date
        user_dict = UserProfileSchema.model_validate(user).model_dump()
        user_dict["request_date"] = request_date
        potential_students_with_date.append(UserProfileWithRequestDateSchema(**user_dict))
    
    return paginate(potential_students_with_date)


@router.get("/potential-mentors/", response_model=Page[UserProfileSchema])
async def get_potential_mentors(
    session: AsyncSession = Depends(get_session),
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth),
):
    """Get list of users who are open to becoming mentors (admins only)"""
    current_user = user_permissions.get("user")
    
    # Only admins can access this endpoint
    if current_user.type_ != UserTypeEnum.admin:
        raise HTTPException(
            status_code=403,
            detail="Only administrators can access potential mentors list"
        )
    
    from sqlalchemy import select, and_
    from sqlalchemy.orm import selectinload
    from server.user.models.user import MentoringRequest
    from server.user.enums.user_enums import MentoringRequestStatusEnum
    
    # Get users who are open to becoming mentors, are not already mentors, and have pending mentoring requests
    query = (
        select(User)
        .options(
            selectinload(User.mentor_relationships),
            selectinload(User.mentor_requests),
            selectinload(User.mentoring_requests)
        )
        .join(MentoringRequest, User.id == MentoringRequest.user_id)
        .where(
            and_(
                User.is_open_to_be_mentor == True,
                User.type_ == UserTypeEnum.user,
                MentoringRequest.status == MentoringRequestStatusEnum.pending
            )
        )
    )
    
    result = await session.execute(query)
    potential_mentors = result.scalars().all()
    
    # Mark relationships as loaded for show_mentor_request_message property
    for user in potential_mentors:
        user._mentor_relationships_loaded = True
        user._mentor_requests_loaded = True
    
    return paginate(potential_mentors)


@router.post("/cancel-discipleship/", response_model=UserProfileSchema)
async def cancel_discipleship(
    session: AsyncSession = Depends(get_session),
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth),
):
    """Cancel user's discipleship by removing mentor relationships and requests"""
    current_user = user_permissions.get("user")
    
    # Cancel discipleship for the current user
    updated_user = await UserService.cancel_discipleship(current_user, session)
    
    return updated_user


@router.post("/cancel-mentoring/", response_model=UserProfileSchema)
async def cancel_mentoring(
    session: AsyncSession = Depends(get_session),
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth),
):
    """Cancel user's mentoring by setting student relationships inactive and changing type to user"""
    current_user = user_permissions.get("user")
    
    # Cancel mentoring for the current user
    updated_user = await UserService.cancel_mentoring(current_user, session)
    
    return updated_user


@router.post("/change-password/", response_model=UserProfileSchema)
async def change_password(
    password_data: ChangePasswordSchema,
    session: AsyncSession = Depends(get_session),
    user_permissions: Dict[str, Union[User, int, bool]] = Depends(jwt_auth),
):
    """
    Change user password
    
    Requires:
    - Current password for verification
    - New password (must meet requirements)
    - Confirmation of new password
    
    Returns:
    - Updated user profile
    """
    current_user = user_permissions.get("user")
    
    try:
        # Change password
        updated_user = await UserService.change_password(
            session=session,
            user=current_user,
            current_password=password_data.current_password,
            new_password=password_data.new_password
        )
        
        return updated_user
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to change password for user {current_user.id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to change password")


@router.post("/keep-alive")
async def keep_alive(
    timeout_minutes: int = None,
    session: AsyncSession = Depends(get_session),
    user_permissions: dict = Depends(jwt_auth)
):
    """
    Keep-alive endpoint for user sessions
    
    Logic:
    1. Find active session (session_end is null)
    2. If no active session - create new one
    3. If active session exists:
       - If last_activity is within timeout - update last_activity
       - If last_activity is older than timeout - close current session and create new one
    
    Args:
        timeout_minutes: Custom timeout in minutes (default: 5 minutes)
    
    Returns:
        Session information and action taken
    """
    current_user = user_permissions.get("user")
    if not current_user:
        raise HTTPException(
            status_code=401,
            detail="User not authenticated"
        )
    
    try:
        result = await UserSessionService.keep_alive(
            db=session,
            user_id=current_user.id,
            timeout_minutes=timeout_minutes
        )
        
        return {
            "success": True,
            "user_id": current_user.id,
            "action": result["action"],
            "session_info": {
                "session_id": result.get("session_id") or result.get("new_session_id"),
                "session_start": result.get("session_start") or result.get("new_session_start"),
                "last_activity": result["last_activity"],
                "is_active": result["is_active"]
            },
            "closed_session_info": {
                "session_id": result.get("closed_session_id"),
                "session_end": result.get("closed_session_end")
            } if result.get("closed_session_id") else None
        }
        
    except Exception as e:
        logger.error(f"Keep-alive failed for user {current_user.id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Keep-alive failed: {str(e)}"
        )


add_pagination(router)
