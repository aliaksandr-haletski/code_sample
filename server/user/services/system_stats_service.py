from typing import Optional
from datetime import date, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, cast, Float, exists

from server.user.models.user import User, StudentMentor, UserSession, UserActivity
from server.user.enums.user_enums import UserTypeEnum
from server.user.schemas.system_stats_schema import SystemStatsResponse
from server.book.models.book import Book, Message
from server.book.models.homework import Homework


class SystemStatsService:
    """Service for calculating system-wide statistics"""
    
    @staticmethod
    async def get_system_stats(db: AsyncSession) -> SystemStatsResponse:
        """
        Get system-wide statistics for admin dashboard
        
        Args:
            db: Database session
            
        Returns:
            SystemStatsResponse with aggregated statistics
        """
        # Get total users count
        total_users_result = await db.execute(select(func.count(User.id)))
        total_users = total_users_result.scalar()
        
        # Get total mentors count
        mentors_result = await db.execute(
            select(func.count(User.id)).where(User.type_ == UserTypeEnum.mentor)
        )
        total_mentors = mentors_result.scalar()
        users_is_open_to_mentorship = await db.execute(select(func.count(User.id)).where(User.is_open_to_mentorship == True))
        total_students = users_is_open_to_mentorship.scalar()
        
        # Get students with mentors count (users with at least one active mentor relationship)
        students_with_mentors_result = await db.execute(
            select(func.count(func.distinct(StudentMentor.student_id)))
            .select_from(StudentMentor)
            .join(User, StudentMentor.student_id == User.id)
            .where(StudentMentor.is_active == True)
        )
        students_with_mentors = students_with_mentors_result.scalar()
        
        # Calculate students without mentors (ensure non-negative)
        students_without_mentors = max(0, total_students - students_with_mentors)
        
        # Get users who are both mentors and students (have active relationships as both student and mentor)
        # User must have at least one active relationship as student AND at least one as mentor
        mentor_students_result = await db.execute(
            select(func.count(User.id))
            .where(
                and_(
                    exists(
                        select(1)
                        .where(
                            and_(
                                StudentMentor.student_id == User.id,
                                StudentMentor.is_active == True
                            )
                        )
                    ),
                    exists(
                        select(1)
                        .where(
                            and_(
                                StudentMentor.mentor_id == User.id,
                                StudentMentor.is_active == True
                            )
                        )
                    )
                )
            )
        )
        total_mentor_students = mentor_students_result.scalar() or 0
        
        # Get average session duration (only for completed sessions)
        # Calculate duration using session_end - session_start
        avg_duration_result = await db.execute(
            select(func.avg(
                func.extract('epoch', UserSession.session_end - UserSession.session_start)
            ))
            .where(UserSession.session_end.isnot(None))
        )
        avg_duration_seconds = avg_duration_result.scalar()
        
        # Convert to minutes
        average_session_duration_minutes = round(avg_duration_seconds / 60, 1) if avg_duration_seconds else None
        
        # Get total books count
        total_books_result = await db.execute(select(func.count(Book.id)))
        total_books = total_books_result.scalar()
        
        # Get total homeworks count
        total_homeworks_result = await db.execute(select(func.count(Homework.id)))
        total_homeworks = total_homeworks_result.scalar()
        
        # Get total messages count
        total_messages_result = await db.execute(select(func.count(Message.id)))
        total_messages = total_messages_result.scalar()
        
        # Calculate DAU (Daily Active Users) - users active today
        today = date.today()
        dau_result = await db.execute(
            select(func.count(func.distinct(UserActivity.user_id)))
            .where(
                and_(
                    UserActivity.date == today,
                    UserActivity.is_active == True
                )
            )
        )
        daily_active_users = dau_result.scalar()
        
        # Calculate WAU (Weekly Active Users) - users active in last 7 days
        week_ago = today - timedelta(days=6)  # Include today, so 6 days ago
        wau_result = await db.execute(
            select(func.count(func.distinct(UserActivity.user_id)))
            .where(
                and_(
                    UserActivity.date >= week_ago,
                    UserActivity.date <= today,
                    UserActivity.is_active == True
                )
            )
        )
        weekly_active_users = wau_result.scalar()
        
        return SystemStatsResponse(
            total_users=total_users,
            total_mentors=total_mentors,
            total_students=total_students,
            students_with_mentors=students_with_mentors,
            students_without_mentors=students_without_mentors,
            total_mentor_students=total_mentor_students,
            average_session_duration_minutes=average_session_duration_minutes,
            daily_active_users=daily_active_users,
            weekly_active_users=weekly_active_users,
            total_books=total_books,
            total_homeworks=total_homeworks,
            total_messages=total_messages
        )
