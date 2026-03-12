from typing import Optional, List, Sequence
from datetime import datetime, date, timezone, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from sqlalchemy.orm import selectinload

from server.user.models.user import DailySurvey, WeeklySurvey, User, StudentMentor
from server.user.enums.user_enums import UserTypeEnum


class DailySurveyService:
    """Service for DailySurvey operations"""
    
    @staticmethod
    async def get_multi(
        db: AsyncSession,
        user_id: Optional[int] = None,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None,
        skip: int = 0,
        limit: int = 100
    ) -> Sequence[DailySurvey]:
        """Get multiple daily surveys with optional filtering"""
        query = select(DailySurvey).options(selectinload(DailySurvey.user))
        
        conditions = []
        
        if user_id is not None:
            conditions.append(DailySurvey.user_id == user_id)
        
        if date_from is not None:
            conditions.append(DailySurvey.date >= date_from)
        
        if date_to is not None:
            conditions.append(DailySurvey.date <= date_to)
        
        if conditions:
            query = query.where(and_(*conditions))
        
        query = query.order_by(DailySurvey.date.desc()).offset(skip).limit(limit)
        
        result = await db.execute(query)
        surveys = result.scalars().all()
        
        # Load previous day surveys for all surveys
        for survey in surveys:
            await DailySurveyService._load_previous_day_survey(db, survey)
        
        return surveys
    
    @staticmethod
    async def get_by_id(db: AsyncSession, survey_id: int) -> Optional[DailySurvey]:
        """Get daily survey by ID with previous day survey loaded"""
        query = select(DailySurvey).options(selectinload(DailySurvey.user)).where(DailySurvey.id == survey_id)
        result = await db.execute(query)
        survey = result.scalar_one_or_none()
        
        if survey:
            # Load previous day survey
            await DailySurveyService._load_previous_day_survey(db, survey)
        
        return survey
    
    @staticmethod
    async def _load_previous_day_survey(db: AsyncSession, survey: DailySurvey) -> None:
        """Load previous day survey for the given survey"""
        import logging
        logger = logging.getLogger(__name__)
        
        previous_query = select(DailySurvey).where(
            and_(
                DailySurvey.user_id == survey.user_id,
                DailySurvey.date < survey.date
            )
        ).order_by(DailySurvey.date.desc()).limit(1)
        
        previous_result = await db.execute(previous_query)
        previous_survey = previous_result.scalar_one_or_none()
        
        logger.info(f"Loading previous day survey for survey {survey.id}: found {previous_survey.id if previous_survey else 'None'}")
        
        # Set the previous survey as an attribute
        survey._previous_day_survey = previous_survey
    
    @staticmethod
    async def get_by_user_and_date(db: AsyncSession, user_id: int, survey_date: date) -> Optional[DailySurvey]:
        """Get daily survey by user ID and date"""
        query = select(DailySurvey).where(
            and_(
                DailySurvey.user_id == user_id,
                DailySurvey.date == survey_date
            )
        )
        result = await db.execute(query)
        return result.scalar_one_or_none()
    
    @staticmethod
    async def create(db: AsyncSession, obj_in: dict) -> DailySurvey:
        """Create new daily survey"""
        db_obj = DailySurvey(**obj_in)
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj
    
    @staticmethod
    async def update(db: AsyncSession, db_obj: DailySurvey, obj_in: dict) -> DailySurvey:
        """Update daily survey"""
        for field, value in obj_in.items():
            setattr(db_obj, field, value)
        
        await db.commit()
        await db.refresh(db_obj)
        return db_obj
    
    @staticmethod
    async def delete(db: AsyncSession, survey_id: int) -> bool:
        """Delete daily survey"""
        query = select(DailySurvey).where(DailySurvey.id == survey_id)
        result = await db.execute(query)
        db_obj = result.scalar_one_or_none()
        
        if db_obj:
            await db.delete(db_obj)
            await db.commit()
            return True
        return False
    
    @staticmethod
    async def get_or_create_current_survey(db: AsyncSession, user_id: int) -> DailySurvey:
        """Get or create daily survey for current date"""
        today = datetime.now(timezone.utc).date()
        
        # Try to get existing survey for today
        existing_survey = await DailySurveyService.get_by_user_and_date(db, user_id, today)
        
        if existing_survey:
            # Load previous day survey for existing survey
            await DailySurveyService._load_previous_day_survey(db, existing_survey)
            return existing_survey
        
        # Create new survey for today
        survey_data = {
            "user_id": user_id,
            "date": datetime.combine(today, datetime.min.time().replace(tzinfo=timezone.utc))
        }
        
        new_survey = await DailySurveyService.create(db, survey_data)
        # Load previous day survey for new survey
        await DailySurveyService._load_previous_day_survey(db, new_survey)
        return new_survey
    
    @staticmethod
    async def get_statistics(
        db: AsyncSession, 
        user_id: int, 
        start_date: date, 
        end_date: date
    ) -> dict:
        """Get statistics for daily surveys in date range"""
        from sqlalchemy import func, and_
        
        # Build query for surveys in date range
        query = select(DailySurvey).where(
            and_(
                DailySurvey.user_id == user_id,
                DailySurvey.date >= start_date,
                DailySurvey.date <= end_date
            )
        )
        
        result = await db.execute(query)
        surveys = result.scalars().all()
        
        # Calculate statistics
        total_surveys = len(surveys)
        submitted_surveys = len([s for s in surveys if s.submitted_at is not None])
        
        # Calculate averages for each FAITH field
        faith_fields = ['faithful', 'available', 'intentional', 'trustworthy', 'helpful']
        averages = {}
        all_ratings = []
        
        for field in faith_fields:
            field_ratings = [getattr(s, field) for s in surveys if getattr(s, field) is not None]
            if field_ratings:
                avg_value = sum(field_ratings) / len(field_ratings)
                averages[f'avg_{field}'] = round(avg_value, 1)
                all_ratings.extend(field_ratings)
            else:
                averages[f'avg_{field}'] = None
        
        # Calculate overall average
        avg_overall = None
        if all_ratings:
            avg_overall = round(sum(all_ratings) / len(all_ratings), 1)
        
        return {
            'start_date': datetime.combine(start_date, datetime.min.time().replace(tzinfo=timezone.utc)),
            'end_date': datetime.combine(end_date, datetime.min.time().replace(tzinfo=timezone.utc)),
            'total_surveys': total_surveys,
            'submitted_surveys': submitted_surveys,
            'avg_faithful': averages.get('avg_faithful'),
            'avg_available': averages.get('avg_available'),
            'avg_intentional': averages.get('avg_intentional'),
            'avg_trustworthy': averages.get('avg_trustworthy'),
            'avg_helpful': averages.get('avg_helpful'),
            'avg_overall': avg_overall
        }
    
    @staticmethod
    async def validate_mentor_student_relationship(db: AsyncSession, mentor_id: int, student_id: int) -> bool:
        """Validate that mentor is actually mentoring the student"""
        from server.user.models.user import StudentMentor
        from sqlalchemy import select, and_
        
        query = select(StudentMentor).where(
            and_(
                StudentMentor.mentor_id == mentor_id,
                StudentMentor.student_id == student_id,
                StudentMentor.is_active == True
            )
        )
        
        result = await db.execute(query)
        relationship = result.scalar_one_or_none()
        
        return relationship is not None


class WeeklySurveyService:
    """Service for WeeklySurvey operations"""
    
    @staticmethod
    async def get_multi(
        db: AsyncSession,
        user_id: Optional[int] = None,
        date_from: Optional[date] = None,
        date_to: Optional[date] = None,
        skip: int = 0,
        limit: int = 100
    ) -> Sequence[WeeklySurvey]:
        """Get multiple weekly surveys with optional filtering"""
        query = select(WeeklySurvey).options(selectinload(WeeklySurvey.user))
        
        conditions = []
        
        if user_id is not None:
            conditions.append(WeeklySurvey.user_id == user_id)
        
        if date_from is not None:
            conditions.append(WeeklySurvey.week_start_date >= date_from)
        
        if date_to is not None:
            conditions.append(WeeklySurvey.week_start_date <= date_to)
        
        if conditions:
            query = query.where(and_(*conditions))
        
        query = query.order_by(WeeklySurvey.week_start_date.desc()).offset(skip).limit(limit)
        
        result = await db.execute(query)
        return result.scalars().all()
    
    @staticmethod
    async def get_by_id(db: AsyncSession, survey_id: int) -> Optional[WeeklySurvey]:
        """Get weekly survey by ID"""
        query = select(WeeklySurvey).options(selectinload(WeeklySurvey.user)).where(WeeklySurvey.id == survey_id)
        result = await db.execute(query)
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_by_user_and_week(db: AsyncSession, user_id: int, week_start_date: date) -> Optional[WeeklySurvey]:
        """Get weekly survey by user ID and week start date"""
        query = select(WeeklySurvey).where(
            and_(
                WeeklySurvey.user_id == user_id,
                WeeklySurvey.week_start_date == week_start_date
            )
        )
        result = await db.execute(query)
        return result.scalar_one_or_none()
    
    @staticmethod
    async def create(db: AsyncSession, obj_in: dict) -> WeeklySurvey:
        """Create new weekly survey"""
        db_obj = WeeklySurvey(**obj_in)
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj
    
    @staticmethod
    async def update(db: AsyncSession, db_obj: WeeklySurvey, obj_in: dict) -> WeeklySurvey:
        """Update weekly survey"""
        for field, value in obj_in.items():
            setattr(db_obj, field, value)
        
        await db.commit()
        await db.refresh(db_obj)
        return db_obj
    
    @staticmethod
    async def delete(db: AsyncSession, survey_id: int) -> bool:
        """Delete weekly survey"""
        query = select(WeeklySurvey).where(WeeklySurvey.id == survey_id)
        result = await db.execute(query)
        db_obj = result.scalar_one_or_none()
        
        if db_obj:
            await db.delete(db_obj)
            await db.commit()
            return True
        return False


class MentorSurveyService:
    """Service for mentor survey operations"""
    
    @staticmethod
    async def get_mentor_surveys(
        db: AsyncSession,
        mentor_id: int,
        skip: int = 0,
        limit: int = 100
    ) -> Sequence[WeeklySurvey]:
        """Get surveys for a specific mentor"""
        query = select(WeeklySurvey).where(
            WeeklySurvey.mentor_id == mentor_id
        ).order_by(WeeklySurvey.week_start_date.desc()).offset(skip).limit(limit)
        
        result = await db.execute(query)
        return result.scalars().all()
    
    @staticmethod
    async def get_student_surveys_for_mentor(
        db: AsyncSession,
        mentor_id: int,
        student_id: int,
        skip: int = 0,
        limit: int = 100
    ) -> Sequence[WeeklySurvey]:
        """Get surveys for a specific student that are assigned to a mentor"""
        query = select(WeeklySurvey).where(
            and_(
                WeeklySurvey.mentor_id == mentor_id,
                WeeklySurvey.student_id == student_id
            )
        ).order_by(WeeklySurvey.week_start_date.desc()).offset(skip).limit(limit)
        
        result = await db.execute(query)
        return result.scalars().all()


def is_survey_editable(survey_date: date, survey_type: str) -> bool:
    """
    Check if a survey can be edited based on its date and type
    
    Args:
        survey_date: The date the survey was created
        survey_type: Type of survey ('daily' or 'weekly')
    
    Returns:
        bool: True if survey can be edited, False otherwise
    """
    today = datetime.now(timezone.utc).date()
    
    if survey_type == 'daily':
        # Daily surveys can only be edited on the same day
        return survey_date == today
    elif survey_type == 'weekly':
        # Weekly surveys can be edited within 7 days of creation
        days_diff = (today - survey_date).days
        return 0 <= days_diff <= 7
    else:
        return False


def get_week_start_date(target_date: date) -> date:
    """Get week start date (Monday) from any date"""
    days_since_monday = target_date.weekday()
    return target_date - timedelta(days=days_since_monday)


def get_week_end_date(week_start_date: date) -> date:
    """Get week end date (Sunday) from week start date"""
    week_start = week_start_date.date()
    return week_start + timedelta(days=6)


def validate_weekly_survey_ratings(data: dict) -> None:
    """
    Validate weekly survey rating fields
    
    Args:
        data: Dictionary containing survey data
    
    Raises:
        ValueError: If any rating field is invalid
    """
    rating_fields = ["q1_faithful", "q2_serve_others", "q3_bible_study", "q4_trustworthy_friend", "q5_help_others_grow"]
    
    for field_name in rating_fields:
        value = data.get(field_name)
        if value is not None:
            if not isinstance(value, int):
                raise ValueError(f"{field_name}: Rating must be an integer")
            if value < 1 or value > 10:
                raise ValueError(f"{field_name}: Rating must be between 1 and 10")