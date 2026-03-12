import datetime
import logging
import random
from typing import Dict, Union

from fastapi import HTTPException
from passlib.hash import django_pbkdf2_sha256 as handler
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import select, delete, update, and_

from server.config import settings
from server.core.email.email_service import EmailService
from server.core.enums.token_enum import TokenEnum
from server.user.enums.status_enum import StatusEnum
from server.user.enums.user_enums import UserTypeEnum, MentorRequestStatusEnum
from server.user.mixins.user import UserCRUD
from server.user.models.user import User, StudentMentor, MentorRequest, MentoringRequest
from server.user.services.user_session_service import UserSessionService
from server.user.services.user_activity_service import UserActivityService
from server.book.models.book import Question
from server.book.models.homework import Homework
from server.user.schemas.user_schema import (
    LoginTokens,
    NotificationToken,
    OPTCodeScheme,
    UserCheckRecoveryCodeSchema,
    UserCreateSchema,
    UserPasswordScheme,
    UserProfileUpdateSchema,
    UserRecoveryPasswordSchema,
    UserRegistrationSchema,
    UserResetPasswordSchema,
    UserUpdateScheme,
)
from server.user.services.token_service import TokenService

logger = logging.getLogger(__name__)


def log_user_field_change(user_id: int, field_name: str, old_value, new_value):
    """Log user field changes"""
    logger.info(f"USER_FIELD_CHANGE: user_id={user_id}, field={field_name}, old_value={old_value}, new_value={new_value}")

# TODO if not use email, please remove all lines of code related to this service here.
# TODO if not use stripe/other payment system, remove line №73 from here and lines (№38-39) from "User" model.


class UserService:
    @staticmethod
    async def _send_otp_code_to_email(user: User):
        """Send email notification"""
        await EmailService().send_opt_code(user)

    async def _add_opt_code(
        self, user: User, session: AsyncSession, commit: bool = False
    ):
        user.otp_code_created = datetime.datetime.now()
        user.otp_code = self.generate_4_digits_code()
        if commit:
            await session.commit()

    @staticmethod
    async def _check_member_for_update(
        sing_up_data: UserRegistrationSchema, session: AsyncSession
    ) -> User:
        user = await UserCRUD.get_first_by_filter(
            session=session,
            filters={"phone": sing_up_data.phone, "email": None, "password": None},
        )
        if user and not user.active:
            raise HTTPException(
                detail="Such a user already exists. Please sign in to receive a unique code to activate your account.",
                status_code=400,
            )
        return user

    async def sing_up(
        self, sing_up_data: UserRegistrationSchema, session: AsyncSession
    ) -> Dict[str, str]:
        """Create user and send email notification"""
        user = await self._check_member_for_update(
            sing_up_data=sing_up_data, session=session
        )
        user = await UserCRUD.update_or_create_by_phone(
            input_data=UserCreateSchema(**sing_up_data.model_dump()),
            session=session,
            user=user,
        )
        # await StripeCustomerApi.create_stripe_account(user, session)    # TODO uncomment this if use stripe
        # If you want to send otp code, uncomment the following lines
        # await self._add_opt_code(user, session)
        await session.commit()
        # await self._send_otp_code_to_email(user)

        # Add user activity for registration
        await UserActivityService.add_activity(
            db=session,
            user_id=user.id,
            is_active=True
        )

        # Create user session for registration
        await UserSessionService.keep_alive(
            db=session,
            user_id=user.id
        )

        return await self._login_by_user_object(
            user=user, session=session, is_otp_code_sent=True
        )

    @staticmethod
    async def _validate_user_with_email_exists(
        email_or_phone: str, session: AsyncSession
    ) -> User:
        """Get user by email or phone"""
        try:
            user = await UserCRUD.get_user_by_email_or_phone(email_or_phone, session)
        except HTTPException:
            raise HTTPException(
                status_code=404, detail="That was an invalid email or password. Try again."
            )
        return user

    @staticmethod
    async def _verify_password(user: User, password: str) -> User:
        """Check password"""
        if not handler.verify(password, user.password):
            raise HTTPException(status_code=403, detail="Invalid credentials")
        return user

    async def _create_and_send_otp_code_for_login(
        self, user: User, session: AsyncSession
    ):
        """If user login with active is False generates and sends otp code to an email"""
        if not user.active:
            await self._add_opt_code(user=user, session=session, commit=True)
            await self._send_otp_code_to_email(user)
            return True
        return False

    async def user_login(
        self,
        email: str,
        password: str,
        session: AsyncSession,
    ):
        """Login"""
        user = await self._validate_user_with_email_exists(email, session)
        try:
            await self._verify_password(
                user,
                password
            )
        except HTTPException:
            raise HTTPException(status_code=403, detail="That was an invalid email or password. Try again.")
        
        is_otp_code_sent = False
        # is_otp_code_sent = await self._create_and_send_otp_code_for_login(
        #     user=user, session=session
        # )
        
        # Add user activity for login
        await UserActivityService.add_activity(
            db=session,
            user_id=user.id,
            is_active=True
        )

        # Create or update user session for login
        await UserSessionService.keep_alive(
            db=session,
            user_id=user.id
        )
        
        return await self._login_by_user_object(
            user=user, session=session, is_otp_code_sent=is_otp_code_sent
        )

    @staticmethod
    async def _login_by_user_object(
        user: User, session: AsyncSession, is_otp_code_sent: bool = False
    ):
        access_token = await TokenService.encode_user_jwt(user)
        refresh_token = await TokenService.encode_user_refresh_jwt(user)
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "send_otp_code": is_otp_code_sent,
        }

    @staticmethod
    async def refresh_user_token(
        refresh_token: str, session: AsyncSession
    ) -> LoginTokens:
        """Refresh tokens for user"""
        user = await TokenService.decode_user_refresh_jwt(refresh_token, session)
        access_token = await TokenService.encode_user_jwt(user)
        new_refresh_token = await TokenService.encode_user_refresh_jwt(user)
        return LoginTokens(access_token=access_token, refresh_token=new_refresh_token)

    @staticmethod
    def generate_4_digits_code():
        return "".join(map(str, random.sample(range(10), 4)))

    @staticmethod
    def _check_otp_code_expiration(user: User) -> Union[bool, HTTPException]:
        if datetime.datetime.now() < user.otp_code_created + datetime.timedelta(
            minutes=5
        ):
            return True
        raise HTTPException(detail="OTP code is expired", status_code=400)

    @staticmethod
    def _check_opt_code(
        user: User, otp_code: OPTCodeScheme
    ) -> Union[bool, HTTPException]:
        if user.otp_code != otp_code.otp_code:
            raise HTTPException(detail="OTP code is invalid", status_code=400)
        return True

    def otp_code_is_valid(
        self, user: User, otp_code: OPTCodeScheme
    ) -> Union[bool, HTTPException]:
        self._check_otp_code_expiration(user)
        self._check_opt_code(user, otp_code)
        return True

    async def verify_otp_code(
        self, user: User, otp_code: OPTCodeScheme, session: AsyncSession
    ) -> Union[User, HTTPException]:
        if self.otp_code_is_valid(user, otp_code):
            user.active = True
            user.is_email_verified = True
            await session.commit()
            return user

    async def send_new_otp_code(self, user: User, session: AsyncSession):
        await self._create_and_send_otp_code_for_login(user=user, session=session)
        return {"status": StatusEnum.success.value}

    async def send_recovery_message(
        self, recovery_data: UserRecoveryPasswordSchema, session: AsyncSession
    ):
        try:
            user = await UserCRUD.get_first_by_filter_or_exception(
                session=session, filters={"email": recovery_data.email}
            )
        except HTTPException:
            raise HTTPException(status_code=404, detail="Invalid email address")

        user.recovery_code = self.generate_4_digits_code()
        user.recovery_code_created = datetime.datetime.now()
        await session.commit()
        await EmailService().send_recovery_code(user)
        return {"status": StatusEnum.success.value}

    @staticmethod
    def _check_recovery_code_expiration(user: User) -> Union[bool, HTTPException]:
        """
        Check time expiration of recovery code
        """
        if datetime.datetime.now() < user.recovery_code_created + datetime.timedelta(
            minutes=5
        ):
            return True
        raise HTTPException(detail="Recovery code is expired", status_code=400)

    @staticmethod
    def _check_recovery_code(
        user: User, recovery_code: str
    ) -> Union[bool, HTTPException]:
        """
        Compare recovery code from user with recovery code in db
        """
        if user.recovery_code != recovery_code:
            raise HTTPException(detail="Recovery code is invalid", status_code=400)
        return True

    def _recovery_code_is_valid(
        self, user: User, recovery_code: str
    ) -> Union[bool, HTTPException]:
        """
        Validate recovery code
        """
        self._check_recovery_code_expiration(user)
        self._check_recovery_code(user, recovery_code)
        return True

    async def check_recovery_code(
        self,
        check_recovery_code_data: UserCheckRecoveryCodeSchema,
        session: AsyncSession,
    ):
        user = await UserCRUD.retrieve_by_email(
            session=session, email=check_recovery_code_data.email
        )
        self._recovery_code_is_valid(user, check_recovery_code_data.recovery_code)
        return {"status": StatusEnum.success.value}

    async def reset_password(
        self, reset_password_data: UserResetPasswordSchema, session: AsyncSession
    ):
        """
        Check recovery code. If recovery code is valid change password and return jwt tokens
        """
        user = await UserCRUD.retrieve_by_email(
            session=session, email=reset_password_data.email
        )
        if self._recovery_code_is_valid(user, reset_password_data.recovery_code):
            await UserCRUD.reset_password(
                session=session, password=reset_password_data.new_password, user=user
            )
        return await self._login_by_user_object(user=user, session=session)

    async def send_data_change_opt(
        self, session: AsyncSession, user: User, input_data: UserPasswordScheme
    ):
        await self._verify_password(user=user, password=input_data.password)
        user.change_data_opt_code = self.generate_4_digits_code()
        user.change_data_opt_code_created = datetime.datetime.now()
        await session.commit()
        await EmailService().send_change_data_opt_code(user)
        return {"status": StatusEnum.success.value}

    @staticmethod
    def _check_change_data_opt_code_expiration(
        user: User,
    ) -> Union[bool, HTTPException]:
        """
        Check time expiration of recovery code
        """
        if (
            datetime.datetime.now()
            < user.change_data_opt_code_created + datetime.timedelta(minutes=5)
        ):
            return True
        raise HTTPException(detail="Change data opt code is expired", status_code=400)

    @staticmethod
    def _check_change_data_opt_code(
        user: User, change_data_opt_code: str
    ) -> Union[bool, HTTPException]:
        """
        Compare recovery code from user with recovery code in db
        """
        if settings.ENVIRONMENT in  ["development", "test", "local", "staging"] and change_data_opt_code == "1234":
            return True

        if user.change_data_opt_code != change_data_opt_code:
            raise HTTPException(
                detail="Change data opt code is invalid", status_code=400
            )
        return True

    async def _validate_edit_account(self, user_data: UserUpdateScheme, user: User):
        await self._verify_password(user=user, password=user_data.password)
        self._check_change_data_opt_code_expiration(user=user)
        self._check_change_data_opt_code(
            user=user, change_data_opt_code=user_data.change_data_opt_code
        )

    async def edit_account(
        self, session: AsyncSession, user_data: UserUpdateScheme, user: User
    ):
        await self._validate_edit_account(user=user, user_data=user_data)
        
        # Log field changes before update
        user_data_dict = user_data.model_dump(exclude_unset=True, exclude={"new_password", "retype_password", "change_data_opt_code"})
        for field_name, new_value in user_data_dict.items():
            if hasattr(user, field_name):
                old_value = getattr(user, field_name)
                if old_value != new_value:
                    log_user_field_change(user.id, field_name, old_value, new_value)
        
        if user_data.new_password:
            user_data.password = user_data.new_password
        await UserCRUD.update(
            pk=user.id,
            session=session,
            partial=True,
            exclude={"new_password", "retype_password", "change_data_opt_code"},
            input_data=user_data,
        )
        return user

    async def edit_profile(
        self, session: AsyncSession, user_data: UserProfileUpdateSchema, user: User
    ):
        """
        Update user profile information (first_name, last_name, phone)
        
        This method allows updating only basic profile fields without requiring
        password verification or OTP codes.
        """
        # Convert to dict and exclude None values
        update_data = user_data.model_dump(exclude_unset=True, exclude_none=True)
        
        if not update_data:
            # No fields to update
            return user
        
        # Log field changes before update
        for field_name, new_value in update_data.items():
            if hasattr(user, field_name):
                old_value = getattr(user, field_name)
                if old_value != new_value:
                    log_user_field_change(user.id, field_name, old_value, new_value)
        
        # Update user fields directly
        for field_name, new_value in update_data.items():
            if hasattr(user, field_name):
                setattr(user, field_name, new_value)
        
        # Commit changes to database
        await session.commit()
        
        # Refresh user object to get updated data
        await session.refresh(user)
        return user

    async def register_notification_token(
        self,
        session: AsyncSession,
        input_data: NotificationToken,
        user: User,
        token_type: TokenEnum,
    ):
        setattr(user, token_type, input_data.token)
        await session.commit()
        return {"status": StatusEnum.success.value}

    @staticmethod
    async def check_user_is_student(user: User, session: AsyncSession) -> bool:
        """Check if user is a student by querying the database"""
        
        # Query for active mentor relationships
        query = select(StudentMentor).where(
            StudentMentor.student_id == user.id,
            StudentMentor.is_active == True
        )
        result = await session.execute(query)
        return result.scalar_one_or_none() is not None

    @staticmethod
    async def cancel_discipleship(user: User, session: AsyncSession) -> User:
        """Cancel user's discipleship by removing mentor relationships, archiving content, and updating status"""
        
        # Archive all questions where user is a student
        try:
            questions_result = await session.execute(
                select(Question).where(Question.student_id == user.id)
            )
            questions = questions_result.scalars().all()
            
            for question in questions:
                question.is_archived = True
                
        except Exception as e:
            # Log error but don't fail the operation
            logger.error(f"Failed to archive questions for student {user.id}: {e}")
        
        # Archive all homeworks where user is a student
        try:
            homeworks_result = await session.execute(
                select(Homework).where(Homework.student_id == user.id)
            )
            homeworks = homeworks_result.scalars().all()
            
            for homework in homeworks:
                homework.is_archived = True
                
        except Exception as e:
            # Log error but don't fail the operation
            logger.error(f"Failed to archive homeworks for student {user.id}: {e}")
        
        # Get all active mentor relationships where user is a student (for email notifications)
        mentors_result = await session.execute(
            select(StudentMentor).options(selectinload(StudentMentor.mentor))
            .where(
                StudentMentor.student_id == user.id,
                StudentMentor.is_active == True
            )
        )
        active_relationships = mentors_result.scalars().all()
        
        # Extract mentor IDs before commit to avoid greenlet_spawn issues
        mentor_ids = [rel.mentor.id for rel in active_relationships]
        
        # Remove all active mentor relationships where user is a student
        await session.execute(
            delete(StudentMentor).where(
                StudentMentor.student_id == user.id,
                StudentMentor.is_active == True
            )
        )
        
        # Remove all mentor requests created by the user (regardless of status)
        await session.execute(
            delete(MentorRequest).where(
                MentorRequest.student_id == user.id
            )
        )
        
        # Log field change
        old_value = user.is_open_to_mentorship
        new_value = False
        if old_value != new_value:
            log_user_field_change(user.id, "is_open_to_mentorship", old_value, new_value)
        
        # Set is_open_to_mentorship to False
        user.is_open_to_mentorship = False
        
        await session.commit()
        await session.refresh(user)
        
        # Send email notifications to all mentors of this student
        if mentor_ids:
            try:
                from server.core.email.email_service import EmailService
                email_service = EmailService()
                
                # Get mentor objects by IDs to avoid greenlet_spawn issues
                mentors_result = await session.execute(
                    select(User).where(User.id.in_(mentor_ids))
                )
                mentors = mentors_result.scalars().all()
                
                for mentor in mentors:
                    try:
                        await email_service.send_student_unavailable(mentor, user)
                    except Exception as e:
                        # Log error but don't fail the operation
                        logger.error(f"Failed to send student unavailable email to mentor {mentor.id}: {e}")
            except Exception as e:
                # Log error but don't fail the operation
                logger.error(f"Failed to send student unavailable emails: {e}")
        
        return user

    @staticmethod
    async def cancel_mentoring(user: User, session: AsyncSession) -> User:
        """Cancel user's mentoring by setting relationships inactive, archiving content, and changing type to user"""
        
        # Get all active student relationships where user is a mentor (for email notifications)
        students_result = await session.execute(
            select(StudentMentor).options(selectinload(StudentMentor.student))
            .where(
                StudentMentor.mentor_id == user.id,
                StudentMentor.is_active == True
            )
        )
        active_relationships = students_result.scalars().all()
        
        # Extract student IDs before commit to avoid greenlet_spawn issues
        student_ids = [rel.student.id for rel in active_relationships]
        
        # Set all active student relationships where user is a mentor to inactive
        await session.execute(
            update(StudentMentor).where(
                StudentMentor.mentor_id == user.id,
                StudentMentor.is_active == True
            ).values(is_active=False)
        )
        
        # Archive all questions where user is a mentor
        try:
            questions_result = await session.execute(
                select(Question).where(Question.mentor_id == user.id)
            )
            questions = questions_result.scalars().all()
            
            for question in questions:
                question.is_archived = True
                
        except Exception as e:
            # Log error but don't fail the operation
            logger.error(f"Failed to archive questions for mentor {user.id}: {e}")
        
        # Archive all homeworks where user is a mentor
        try:
            homeworks_result = await session.execute(
                select(Homework).where(Homework.mentor_id == user.id)
            )
            homeworks = homeworks_result.scalars().all()
            
            for homework in homeworks:
                homework.is_archived = True
                
        except Exception as e:
            # Log error but don't fail the operation
            logger.error(f"Failed to archive homeworks for mentor {user.id}: {e}")
        
        # Remove all mentoring requests created by the user
        await session.execute(
            delete(MentoringRequest).where(
                MentoringRequest.user_id == user.id
            )
        )
        
        # Log field change
        old_value = user.type_
        new_value = UserTypeEnum.user
        if old_value != new_value:
            log_user_field_change(user.id, "type_", old_value.value, new_value.value)
        
        # Change user type from mentor to user
        user.type_ = UserTypeEnum.user
        user.is_open_to_be_mentor = False

        await session.commit()
        await session.refresh(user)
        
        # Send email notifications to all students of this mentor
        if student_ids:
            try:
                from server.core.email.email_service import EmailService
                email_service = EmailService()
                
                # Get student objects by IDs to avoid greenlet_spawn issues
                students_result = await session.execute(
                    select(User).where(User.id.in_(student_ids))
                )
                students = students_result.scalars().all()
                
                for student in students:
                    try:
                        await email_service.send_mentor_unavailable(student, user)
                    except Exception as e:
                        # Log error but don't fail the operation
                        logger.error(f"Failed to send mentor unavailable email to student {student.id}: {e}")
            except Exception as e:
                # Log error but don't fail the operation
                logger.error(f"[cm] Failed to send mentor unavailable emails: {e}")
        
        # Remove mentor requests
        try:
            result = await session.execute(
                delete(MentorRequest).where(
                    MentorRequest.mentor_id == user.id
                )
            )
            deleted_count = result.rowcount
            await session.commit()
            logger.info(f"Removed {deleted_count} mentor requests for mentor {user.id}")
        except Exception as e:
            # Log error but don't fail the operation
            logger.error(f"Failed to remove mentor requests for mentor {user.id}: {e}")

        return user

    @staticmethod
    async def get_user_by_id(db: AsyncSession, user_id: int, current_user: User) -> User:
        """Get user details by ID - mentors and admins can access any user, students can access their mentor"""
        
        # Allow mentors and admins to access any user
        if current_user.type_.value in (UserTypeEnum.mentor.value, UserTypeEnum.admin.value):
            result = await db.execute(
                select(User).where(User.id == user_id)
            )
            user = result.scalar_one_or_none()
            
            if not user:
                raise ValueError("User not found")
            
            return user
        
        # For students, check if they have an active relationship with the requested user as their mentor
        if current_user.type_.value == UserTypeEnum.user.value:
            # Check if the requested user is the current user's mentor
            mentor_relationship = await db.execute(
                select(StudentMentor).where(
                    and_(
                        StudentMentor.student_id == current_user.id,
                        StudentMentor.mentor_id == user_id,
                        StudentMentor.is_active == True
                    )
                )
            )
            
            if mentor_relationship.scalar_one_or_none():
                # Student can access their mentor's details
                result = await db.execute(
                    select(User).where(User.id == user_id)
                )
                user = result.scalar_one_or_none()
                
                if not user:
                    raise ValueError("User not found")
                
                return user
        
        # If none of the above conditions are met, deny access
        raise ValueError("Access denied. Only mentors, admins, and students with active mentor relationships can access user details")

    @staticmethod
    async def delete_user(session: AsyncSession, user_id: int) -> None:
        """Delete a user and all related records with atomic archiving of homeworks and questions"""
        try:
            # Use UserCRUD.delete which handles atomic archiving
            result = await UserCRUD.delete(user_id, session)
            logger.info(f"Deleted user {user_id} with archiving: {result}")
        except HTTPException as e:
            # Re-raise HTTPException as is
            raise e
        except Exception as e:
            logger.error(f"Failed to delete user {user_id}: {e}")
            raise ValueError(f"Failed to delete user: {str(e)}")

    @staticmethod
    async def change_password(
        session: AsyncSession, 
        user: User, 
        current_password: str, 
        new_password: str
    ) -> User:
        """
        Change user password after verifying current password
        
        Args:
            session: Database session
            user: User object
            current_password: Current password for verification
            new_password: New password to set
            
        Returns:
            Updated user object
            
        Raises:
            HTTPException: If current password is incorrect or new password is same as current
        """
        # Verify current password
        await UserService._verify_password(user, current_password)
        
        # Check if new password is different from current password
        if handler.verify(new_password, user.password):
            raise HTTPException(
                status_code=400, 
                detail="New password must be different from current password"
            )
        
        # Update password
        await UserCRUD.reset_password(session=session, password=new_password, user=user)
        
        logger.info(f"Password changed successfully for user {user.id}")
        return user

    async def request_email_change(
        self, 
        user: User, 
        new_email: str, 
        password: str, 
        session: AsyncSession
    ) -> Dict[str, str]:
        """
        Request email change with password verification.
        Sends confirmation email to new email address.
        """
        # Verify current password
        await self._verify_password(user, password)
        
        existing_user = None
        try:
            # Check if new email is already in use
            existing_user = await UserCRUD.retrieve_by_email(session=session, email=new_email)
        except HTTPException:
            pass

        if existing_user:
            raise HTTPException(
                status_code=400,
                detail="Email already in use"
            )
        
        # Generate OTP code
        otp_code = self.generate_4_digits_code()
        
        # Store OTP in user fields
        user.email_change_otp = otp_code
        user.email_change_otp_created = datetime.datetime.now()
        user.new_email = new_email
        
        await session.commit()
        
        # Send confirmation email
        try:
            email_service = EmailService()
            await email_service.send_email_change_confirmation(
                user=user,
                new_email=new_email,
                otp_code=otp_code
            )
        except Exception as e:
            # Rollback the OTP storage if email fails
            user.email_change_otp = None
            user.email_change_otp_created = None
            user.new_email = None
            await session.commit()
            
            logger.error(f"Failed to send email change confirmation: {e}")
            raise HTTPException(
                status_code=500,
                detail="Failed to send confirmation email"
            )
        
        logger.info(f"Email change requested for user {user.id}, new email: {new_email}")
        return {
            "message": "Confirmation email sent to new email address",
            "new_email": new_email
        }

    async def confirm_email_change(
        self, 
        user: User, 
        otp_code: str, 
        session: AsyncSession
    ) -> Dict[str, str]:
        """
        Confirm email change with OTP code.
        Updates user's email to the new one.
        """
        # Check if email change request exists
        if not user.email_change_otp or not user.new_email:
            raise HTTPException(
                status_code=400,
                detail="No email change request found"
            )
        
        # Check if OTP has expired (24 hours)
        if datetime.datetime.now() > user.email_change_otp_created + datetime.timedelta(hours=24):
            # Clean up expired data
            user.email_change_otp = None
            user.email_change_otp_created = None
            user.new_email = None
            await session.commit()
            
            raise HTTPException(
                status_code=400,
                detail="Email change request has expired"
            )
        
        # Verify OTP code
        if user.email_change_otp != otp_code:
            raise HTTPException(
                status_code=400,
                detail="Invalid OTP code"
            )
        
        # Check if new email is still available
        existing_user = None
        try:
            existing_user = await UserCRUD.retrieve_by_email(session=session, email=user.new_email)
        except HTTPException:
            pass

        if existing_user:
            raise HTTPException(
                status_code=400,
                detail="Email is no longer available"
            )
        
        # Update user's email
        old_email = user.email
        user.email = user.new_email
        user.updated_on = datetime.datetime.now()
        
        # Clean up email change data
        user.email_change_otp = None
        user.email_change_otp_created = None
        user.new_email = None
        
        await session.commit()
        
        logger.info(f"Email changed successfully for user {user.id}: {old_email} -> {user.email}")
        return {
            "message": "Email successfully changed",
            "old_email": old_email,
            "new_email": user.email
        }

