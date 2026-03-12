import logging
from typing import Union

from fastapi import HTTPException
from passlib.hash import django_pbkdf2_sha256 as handler
from sqlalchemy import or_, select, delete, update
from sqlalchemy.ext.asyncio import AsyncSession

from server.core.postgres.mixins.crud import CRUDMixin
from server.book.models.homework import Homework
from server.book.models.book import Question
from server.user.models.user import User
from server.user.schemas.user_schema import UserCreateSchema, UserUpdateScheme

logger = logging.getLogger()


class UserCRUD(CRUDMixin):
    table = User
    create_scheme = UserCreateSchema
    update_scheme = UserUpdateScheme

    @classmethod
    async def create(
        cls,
        input_data: create_scheme,
        session: AsyncSession,
        http_exc_text: str = "Record with some unique data exists",
    ):
        input_data.password = handler.hash(
            input_data.password, rounds=260000, salt_size=22
        )
        return await super().create(input_data, session, http_exc_text)

    @classmethod
    async def get_user_by_email_or_phone(
        cls, user_email_or_phone: str, session: AsyncSession
    ) -> User:
        query = select(cls.table).filter(
            or_(
                cls.table.email == user_email_or_phone,
                cls.table.phone == user_email_or_phone,
            )
        )
        res = await session.execute(query)
        obj = res.scalars().first()
        cls._check_object(obj)
        return obj

    @classmethod
    async def get_user_by_pk(cls, pk: int, session: AsyncSession) -> User:
        query = select(cls.table).where(cls.get_pk_attr() == pk)

        res = await session.execute(query)
        return res.scalars().first()

    @classmethod
    async def get_user_by_pk_with_relationships(cls, pk: int, session: AsyncSession) -> User:
        """Get user by pk with mentor relationships and requests loaded"""
        from sqlalchemy.orm import selectinload
        
        query = select(cls.table).options(
            selectinload(cls.table.mentor_relationships),
            selectinload(cls.table.student_relationships),
            selectinload(cls.table.mentor_requests)
        ).where(cls.get_pk_attr() == pk)

        res = await session.execute(query)
        user = res.scalars().first()
        
        # Mark relationships as loaded for property calculations
        if user:
            user._mentor_relationships_loaded = True
            user._student_relationships_loaded = True
            user._mentor_requests_loaded = True
        
        return user

    @classmethod
    async def update(
        cls,
        pk: int,
        input_data: update_scheme,
        session: AsyncSession,
        partial: bool = False,
        http_exc_text: str = "Record with some unique data exists",
        exclude: set = {},
    ) -> Union[table, HTTPException]:
        if input_data.password:
            input_data.password = handler.hash(
                input_data.password, rounds=260000, salt_size=22
            )
        return await super().update(
            pk=pk,
            input_data=input_data,
            partial=partial,
            http_exc_text=http_exc_text,
            session=session,
            exclude=exclude,
        )

    @classmethod
    async def update_or_create_by_phone(
        cls, user: User, input_data: create_scheme, session: AsyncSession
    ):
        if user:
            user = await cls.update(session=session, input_data=input_data, pk=user.id)
        else:
            user = await cls.create(input_data=input_data, session=session)
        return user

    @classmethod
    async def retrieve_by_email(
        cls, email: str, session: AsyncSession
    ) -> Union[table, HTTPException]:
        """
        Get user by email
        """
        query = select(cls.table).where(cls.table.email == email)
        res = await session.execute(query)
        obj = res.scalars().first()
        cls._check_object(obj)
        await session.refresh(obj)
        return obj

    @classmethod
    async def reset_password(
        cls,
        password: str,
        user: table,
        session: AsyncSession,
    ):
        user.password = handler.hash(password, rounds=260000, salt_size=22)
        await session.commit()
        await session.refresh(user)
        return user

    @classmethod
    async def delete(cls, pk: int, session: AsyncSession) -> dict or HTTPException:
        """
        Delete user by primary key with atomic archiving of related homeworks and questions
        
        Before deleting the user, this method atomically archives all homeworks and questions
        associated with the user (as student or mentor) to preserve data integrity.
        """
        
        # First retrieve the user to check if exists
        user = await cls.retrieve(pk, session)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        try:
            # Get all active student relationships where user is a mentor (for email notifications)
            from server.user.models.user import StudentMentor
            from sqlalchemy.orm import selectinload
            
            students_result = await session.execute(
                select(StudentMentor).options(selectinload(StudentMentor.student))
                .where(
                    StudentMentor.mentor_id == pk,
                    StudentMentor.is_active == True
                )
            )
            active_relationships = students_result.scalars().all()
            
            # Atomically archive all homeworks where user is student or mentor
            homework_archive_query = update(Homework).where(
                (Homework.student_id == pk) | (Homework.mentor_id == pk)
            ).values(is_archived=True)
            homework_result = await session.execute(homework_archive_query)
            
            # Atomically archive all questions where user is student or mentor
            question_archive_query = update(Question).where(
                (Question.student_id == pk) | (Question.mentor_id == pk)
            ).values(is_archived=True)
            question_result = await session.execute(question_archive_query)
            
            # Get rowcount from result objects
            homework_count = homework_result.rowcount if hasattr(homework_result, 'rowcount') else 'unknown'
            question_count = question_result.rowcount if hasattr(question_result, 'rowcount') else 'unknown'
            
            # Send email notifications to all students of this mentor (if user was a mentor)
            if active_relationships:
                try:
                    from server.core.email.email_service import EmailService
                    email_service = EmailService()
                    
                    for relationship in active_relationships:
                        try:
                            await email_service.send_mentor_unavailable(relationship.student, user)
                        except Exception as e:
                            # Log error but don't fail the operation
                            logger.error(f"Failed to send mentor unavailable email to student {relationship.student.id}: {e}")
                except Exception as e:
                    # Log error but don't fail the operation
                    logger.error(f"Failed to send mentor unavailable emails: {e}")
            
            # Get all active mentor relationships where user is a student (for email notifications)
            mentors_result = await session.execute(
                select(StudentMentor).options(selectinload(StudentMentor.mentor))
                .where(
                    StudentMentor.student_id == pk,
                    StudentMentor.is_active == True
                )
            )
            student_relationships = mentors_result.scalars().all()
            
            # Send email notifications to all mentors of this student (if user was a student)
            if student_relationships:
                try:
                    from server.core.email.email_service import EmailService
                    email_service = EmailService()
                    
                    for relationship in student_relationships:
                        try:
                            await email_service.send_student_unavailable(relationship.mentor, user)
                        except Exception as e:
                            # Log error but don't fail the operation
                            logger.error(f"Failed to send student unavailable email to mentor {relationship.mentor.id}: {e}")
                except Exception as e:
                    # Log error but don't fail the operation
                    logger.error(f"Failed to send student unavailable emails: {e}")
            
            # Now delete the user (cascade will handle other related records)
            query = delete(cls.table).where(cls.get_pk_attr() == pk)
            await cls._execute_commit(query, session)
            
            logger.info(f"User {pk} deleted successfully. Archived {homework_count} homeworks and {question_count} questions.")
            
            return {"status": "success", "message": "User deleted successfully"}
            
        except Exception as e:
            await session.rollback()
            logger.error(f"Failed to delete user {pk}: {e}")
            raise HTTPException(status_code=500, detail=f"Failed to delete user: {str(e)}")
